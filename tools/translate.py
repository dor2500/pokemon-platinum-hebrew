"""Batch-translate all game text to Hebrew with headless `claude -p`.

Usage: python tools/translate.py [--workers 6] [--model sonnet] [--files 412,647]
Results accumulate in work/tr/cache.json (prepared English -> Hebrew). Safe to re-run.
"""
import sys, os, json, glob, re, subprocess, threading, argparse, time
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout import prepare

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
CACHE = 'work/tr/cache.json'
LOCK = threading.Lock()
STOP = threading.Event()

# name lists first, so later batches get a consistent glossary
GLOSSARY_FILES = {
    412: 'Pokémon species names (max 10 letters)',
    647: 'move names', 392: 'item names', 610: 'ability names',
    624: 'type names', 202: 'nature names', 433: 'place names',
    619: 'trainer classes', 435: 'character names',
}
LIMIT_FILES = {412: 10}

RULES = """You are translating the Nintendo DS game "Pokémon Platinum" from English into natural, fluent Modern Hebrew for a fan translation played by Israeli kids and adults.
Rules:
- Output ONLY one line per string, in the form: id<TAB>Hebrew translation. Same ids, same order, nothing else (no code fences, no commentary). Never put a line break inside a translation.
- Keep every token in braces like {0101,0,0} or {FF00,1} EXACTLY as written (same count), placed where it belongs grammatically in the Hebrew sentence. They are names, numbers or colours inserted by the game.
- Keep the markers <p> (new text page) and <br> (hard line break) exactly; the output must contain the same number of each.
- Do not add niqqud. Use plain Hebrew letters, digits and basic punctuation (. , ! ? … : - ( ) ’ “ ” %). Use ’ for geresh (e.g. צ’רמנדר).
- Address the player in masculine singular unless the text is clearly gendered otherwise.
- Pokémon = פוקימון (plural פוקימונים). Poké Ball = פוקדור. Pokédex = פוקידקס. Pokémon Center = מרכז פוקימונים. Poké Mart = פוקימרקט. Gym = מכון. Trainer = מאמן. HP = נ״ח but write it as נ”ח.
- Transliterate personal and Pokémon names into Hebrew letters (e.g. Rowan = רואן, Barry = בארי, Pikachu = פיקאצ’ו, Piplup = פיפלאפ).
- Short labels and menu items (single words, ALL CAPS) must stay short: never longer than the English in characters, abbreviate if needed. ALL-CAPS English becomes normal Hebrew.
- Keep translations about as long as the English or shorter; the screen space is small.
- Keep technical strings that are only symbols, numbers or spaces unchanged.
"""


def load_cache():
    if os.path.exists(CACHE):
        return json.load(open(CACHE, encoding='utf-8'))
    return {}


def save_cache(cache):
    tmp = CACHE + '.tmp'
    json.dump(cache, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    os.replace(tmp, CACHE)


def needs_translation(t):
    t2 = re.sub(r'\{[^}]*\}|<p>|<br>', '', t)
    return bool(re.search('[A-Za-z]{2,}', t2))


def collect():
    """[(file, prepared_text)] unique, in file order with glossary files first."""
    seen, items = set(), []
    files = sorted(glob.glob('work/en/*.json'))
    order = sorted(files, key=lambda f: (int(f[-8:-5]) not in GLOSSARY_FILES, int(f[-8:-5])))
    for f in order:
        idx = int(f[-8:-5])
        for s in json.load(open(f, encoding='utf-8'))['strings']:
            mode, t, trail = prepare(s)
            if t in seen or not needs_translation(t):
                continue
            seen.add(t); items.append((idx, t))
    return items


def batches(items, max_chars=10000, max_n=120):
    cur, n, curfile = [], 0, None
    for idx, t in items:
        if cur and (n + len(t) > max_chars or len(cur) >= max_n or idx != curfile and n > max_chars // 2
                    or (idx in GLOSSARY_FILES) != (curfile in GLOSSARY_FILES)):
            yield cur; cur, n = [], 0
        cur.append((idx, t)); n += len(t); curfile = idx
    if cur:
        yield cur


def glossary_for(batch, cache, gl):
    text = ' '.join(t for _, t in batch).lower()
    out = {}
    for en, he in gl.items():
        if len(en) >= 3 and en.lower() in text:
            if re.search(r'(?<![a-z])' + re.escape(en.lower()) + r'(?![a-z])', text):
                out[en] = he
    return out


def tokset(t):
    return sorted(re.findall(r'\{[^}]*\}', t)), t.count('<p>'), t.count('<br>')


def valid(en, he, idx):
    if not isinstance(he, str) or not he.strip():
        return False
    if tokset(en) != tokset(he):
        return False
    if idx in LIMIT_FILES and len(he) > LIMIT_FILES[idx]:
        return False
    if he.strip() == en.strip() and len(en) <= 12:
        return True    # codes like TM01 stay as is
    if re.search('[A-Za-z]{2,}', he) and not re.search('[א-ת]', he):
        return False   # untranslated
    return True


def call_claude(prompt, model):
    env = {k: v for k, v in os.environ.items()
           if not (k.startswith('CLAUDE_CODE') or k in ('CLAUDECODE', 'ANTHROPIC_BASE_URL'))}
    cmd = ['claude', '-p', '--model', model, '--output-format', 'text',
           '--system-prompt', 'You are a professional game localizer (English to Hebrew).',
           '--tools', '', '--disable-slash-commands', '--strict-mcp-config', '--setting-sources', 'project']
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding='utf-8', env=env,
                       timeout=900, cwd=os.environ.get('TEMP', '.'))
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout)[:300])
    res = {}
    for line in r.stdout.splitlines():
        m = re.match(r'\s*(\d+)	(.*)$', line) or re.match(r'\s*(\d+)\s*[:|]\s+(.*)$', line)
        if m:
            res[m.group(1)] = m.group(2)
    if not res:
        raise RuntimeError('no output lines: ' + r.stdout[:200])
    return res


def run_batch(batch, cache, gl, model):
    if STOP.is_set():
        raise RuntimeError('stopped: usage limit')
    ids = {str(i + 1): (idx, t) for i, (idx, t) in enumerate(batch)}
    kinds = {GLOSSARY_FILES.get(idx) for idx, _ in batch if idx in GLOSSARY_FILES}
    g = glossary_for(batch, cache, gl)
    prompt = RULES
    if kinds:
        prompt += '\nThese strings are ' + ', '.join(sorted(kinds)) + '.'
        if 412 in {idx for idx, _ in batch}:
            prompt += ' Use the established Hebrew (Israeli dub) names where they exist. Max 10 letters each.'
    if g:
        prompt += '\nUse this established terminology exactly:\n' + json.dumps(g, ensure_ascii=False)
    prompt += '\n\nStrings to translate (id<TAB>English):\n' + '\n'.join('%s\t%s' % (k, t) for k, (idx, t) in ids.items())
    res = call_claude(prompt, model)
    good = {}
    for k, (idx, t) in ids.items():
        he = res.get(k)
        if valid(t, he, idx):
            good[t] = he.strip()
        else:
            with LOCK:
                open('work/tr/rejected.txt', 'a', encoding='utf-8').write('%s\t%s\t%s\n' % (idx, t, he))
    return good


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--model', default='sonnet')
    ap.add_argument('--files', default='')
    ap.add_argument('--limit', type=int, default=0, help='max batches this run')
    a = ap.parse_args()
    cache = load_cache()
    items = [(i, t) for i, t in collect() if t not in cache]
    if a.files:
        want = {int(x) for x in a.files.split(',')}
        items = [x for x in items if x[0] in want]
    # glossary: english name -> hebrew, from glossary files already translated
    def build_gl():
        gl = {}
        for idx in GLOSSARY_FILES:
            for s in json.load(open('work/en/%03d.json' % idx, encoding='utf-8'))['strings']:
                if s in cache and 2 < len(s) < 30:
                    gl[s] = cache[s]
        return gl
    gloss_items = [x for x in items if x[0] in GLOSSARY_FILES]
    rest = [x for x in items if x[0] not in GLOSSARY_FILES]
    total = len(items)
    print('to translate: %d strings (%d glossary)' % (total, len(gloss_items)), flush=True)
    done = [0]
    nb = [0]
    for phase in (gloss_items, rest):
        gl = build_gl()
        bs = list(batches(phase))
        if a.limit:
            bs = bs[:max(0, a.limit - nb[0])]
        nb[0] += len(bs)
        with ThreadPoolExecutor(a.workers) as ex:
            futs = {ex.submit(run_batch, b, cache, gl, a.model): b for b in bs}
            for fu in as_completed(futs):
                b = futs[fu]
                try:
                    good = fu.result()
                except Exception as e:
                    print('batch failed (%d strings): %s' % (len(b), e), flush=True)
                    if 'limit' in str(e):
                        STOP.set()
                    continue
                with LOCK:
                    cache.update(good)
                    save_cache(cache)
                    done[0] += len(good)
                print('%d/%d translated (%d rejected in batch)' % (done[0], total, len(b) - len(good)), flush=True)


if __name__ == '__main__':
    main()
