"""Find Hebrew translations that do not fit the space of the original, and ask for shorter ones.

Usage: python tools/fit.py [--check] [--workers 6]
"""
import sys, os, json, glob, re, argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ndspy.rom, ndspy.narc
import font, hebfont
from layout import prepare, wrap, width, lines_of, visual
import build
from translate import call_claude, load_cache, save_cache, tokset, LOCK

EXTRA = dict(hebfont.HEB_MAP)


def setup():
    rom = ndspy.rom.NintendoDSRom.fromFile('work/orig.nds')
    d = bytearray(ndspy.narc.NARC(rom.getFileByName('graphic/pl_font.narc')).files[1])
    hebfont.patch_font(d)
    widths = font.widths(d)
    boxw = {}
    for f in glob.glob('work/en/*.json'):
        ws = [width(l, widths, EXTRA) for s in json.load(open(f, encoding='utf-8'))['strings']
              if prepare(s)[0] == 'dialog' for l in lines_of(s) if '{01' not in l]
        if ws:
            m = max(ws)
            boxw[int(os.path.basename(f)[:3])] = 216 if m >= 196 else -(-m // 8) * 8
    boxw[0] = 192   # move-use battle messages
    return widths, boxw


def pages_en(en):
    body = re.sub(r'(\\r)+$', '', en)
    return [p.count('\\n') + p.count('\\f') + 1 for p in body.split('\\r')]


def check(idx, en, he, widths, boxw):
    """return None if it fits, else a dict describing the budget."""
    mode, t, trail = prepare(en)
    he = build.normalize(he)
    if mode == 'flow' and boxw.get(idx, 0) >= 196 and en.count('\\n') <= 1 and '<p>' not in t:
        mode = 'dialog'
    if mode == 'dialog':
        bw = boxw.get(idx) or max(build.orig_max_width(en, widths, EXTRA), 40) if hasattr(build, 'orig_max_width') else boxw.get(idx, 216)
        bw = boxw.get(idx, 216) - (24 if '{0200' in en else 0)
        pe = pages_en(en)
        ph = [p.strip() for p in he.split('<p>')]
        if len(ph) != len(pe):
            return None
        for a, b in zip(pe, ph):
            n = len(wrap(b, bw, widths, EXTRA)) if b else 1
            if n > max(2, a):
                return {'lines': [max(2, x) for x in pe], 'width': bw}
        return None
    om = max(width(l, widths, EXTRA) for l in lines_of(en))
    if idx in boxw:
        om = max(om, boxw[idx])
    if mode == 'flow':
        bw = max(om, 40)
        nl_en = len(lines_of(en))
        nl = sum(len(wrap(p.strip(), bw, widths, EXTRA)) for p in he.split('<p>')) + he.count('<p>')
        if nl > nl_en:
            return {'lines': [nl_en], 'width': bw}
        return None
    if mode == 'hard':
        for l in he.split('<br>'):
            if width(l.strip(), widths, EXTRA) > max(om, 24) + 6:
                return {'width': om}
        return None
    if width(he, widths, EXTRA) > max(om * 1.1, om + 8):
        return {'width': om}
    return None


def chars_for(px):
    return max(3, int(px / 6.3))


RULES = """You are shortening Hebrew text of a fan translation of the Nintendo DS game Pokémon Platinum. The Hebrew must fit the small screen.
For each id you get the English original, the current Hebrew and a limit. Rewrite the Hebrew so it is shorter but keeps the meaning and natural style.
- Keep every {...} token exactly (same count) and the same number of <p> and <br> markers.
- "lines" means: each <p>-separated page must fit in that many lines of about N characters (N = chars per line).
- "max chars" means the whole text (or each <br> line) must be at most that many characters.
- Use short words, drop filler, abbreviate if needed. No niqqud.
Output ONLY lines of the form: id<TAB>shortened Hebrew. Same ids, nothing else."""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--model', default='sonnet')
    a = ap.parse_args()
    widths, boxw = setup()
    cache = load_cache()
    bad = {}
    for f in sorted(glob.glob('work/en/*.json')):
        idx = int(os.path.basename(f)[:3])
        for en in json.load(open(f, encoding='utf-8'))['strings']:
            mode, t, trail = prepare(en)
            he = cache.get(t)
            if not he or t in bad:
                continue
            try:
                r = check(idx, en, he, widths, boxw)
            except Exception:
                continue
            if r:
                bad[t] = (idx, en, he, r)
    print('strings that do not fit:', len(bad), flush=True)
    if a.check:
        for t, (idx, en, he, r) in list(bad.items())[:15]:
            print(idx, r, '|', t[:70], '|', he[:70])
        return
    items = list(bad.items())
    batches = [items[i:i + 60] for i in range(0, len(items), 60)]

    def run(batch):
        lines = []
        ids = {}
        for k, (t, (idx, en, he, r)) in enumerate(batch, 1):
            if 'lines' in r:
                lim = 'lines per page: %s, chars per line: %d' % (r['lines'], chars_for(r['width']))
            else:
                lim = 'max chars: %d' % chars_for(r['width'])
            lines.append('%d\tEN: %s\tHE: %s\tLIMIT: %s' % (k, t, he, lim))
            ids[str(k)] = (t, idx, en)
        res = call_claude(RULES + '\n\n' + '\n'.join(lines), a.model)
        good = {}
        for k, (t, idx, en) in ids.items():
            h = res.get(k)
            if h and tokset(t) == tokset(h) and not check(idx, en, h, widths, boxw):
                good[t] = h.strip()
        return good, len(ids)

    fixed = 0
    with ThreadPoolExecutor(a.workers) as ex:
        for fu in as_completed([ex.submit(run, b) for b in batches]):
            try:
                good, n = fu.result()
            except Exception as e:
                print('batch failed:', str(e)[:200], flush=True)
                continue
            with LOCK:
                cache.update(good); save_cache(cache)
            fixed += len(good)
            print('fixed %d (batch %d/%d)' % (fixed, len(good), n), flush=True)


if __name__ == '__main__':
    main()
