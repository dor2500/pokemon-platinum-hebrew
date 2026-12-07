"""Build the Hebrew ROM from your own Pokémon Platinum (US) ROM and translation/*.json.

  python tools/build.py [out.nds] [original.nds]     (defaults: out/pokemon_platinum_he.nds, work/orig.nds)
"""
import sys, os, json, glob, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ndspy.rom, ndspy.narc
import font, hebfont, encounters, content
from msg import decrypt_file, encrypt_file, encode, decode, S2C
from layout import prepare, layout, lines_of, width

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
EXTRA = dict(hebfont.HEB_MAP)
NORM = {'"': '”', "'": '’', '׳': '’', '״': '”', '–': '-', '—': '-', '‏': '', '‎': '',
        '־': '-', '`': '’', '„': '“'}


def normalize(s):
    s = ''.join(NORM.get(c, c) for c in s)
    # strip niqqud / cantillation
    s = re.sub('[֑-ׇ]', '', s)
    out = []
    for m in re.finditer(r'\{[^}]*\}|<p>|<br>|.', s, re.S):
        t = m.group(0)
        if len(t) > 1 or t in EXTRA or t in S2C or t == '\\':
            out.append(t)
        else:
            out.append('?')
    return ''.join(out)


def main(out_path='out/pokemon_platinum_he.nds', orig='work/orig.nds'):
    rom = ndspy.rom.NintendoDSRom.fromFile(orig)
    # fonts
    for name in ('graphic/pl_font.narc', 'graphic/font.narc'):
        narc = ndspy.narc.NARC(rom.getFileByName(name))
        for i in range(3):
            d = bytearray(narc.files[i])
            hebfont.patch_font(d)
            narc.files[i] = bytes(d)
        rom.setFileByName(name, narc.save())
    cov, na, nw = encounters.patch(rom)
    print('wild encounters: %d/493 species in %d land areas, %d water tables' % (cov, na, nw))
    msgfont = bytearray(ndspy.narc.NARC(rom.getFileByName('graphic/pl_font.narc')).files[1])
    widths = font.widths(msgfont)

    # Hebrew text: translation/NNN.json ("index" -> text), exported from the cache by export_tr.py
    tr = {}
    for f in glob.glob('translation/*.json'):
        tr[int(os.path.basename(f)[:3])] = json.load(open(f, encoding='utf-8'))
    narc = ndspy.narc.NARC(rom.getFileByName('msgdata/pl_msg.narc'))
    english = {}
    for idx, data in enumerate(narc.files):
        seed, codes = decrypt_file(data)
        english[idx] = (seed, codes, [decode(c) for c in codes])
    boxw = {}
    for idx, (_, _, strings) in english.items():
        ws = [width(l, widths, EXTRA) for s in strings
              if prepare(s)[0] == 'dialog' for l in lines_of(s) if '{01' not in l]
        if ws:
            m = max(ws)
            boxw[idx] = 216 if m >= 196 else -(-m // 8) * 8
    boxw[0] = 192   # move-use battle messages
    done = total = errs = 0
    for idx, (seed, orig_codes, strings) in sorted(english.items()):
        new = []
        changed = False
        for k, en in enumerate(strings):
            total += 1
            mode, t, trail = prepare(en)
            he = tr.get(idx, {}).get(str(k))
            if mode == 'flow' and boxw.get(idx, 0) >= 150 and en.count('\\n') <= 1 and '<p>' not in t:
                mode = 'dialog'
            if he is None or not t.strip():
                new.append(orig_codes[k]); continue
            try:
                bw = boxw.get(idx)
                if bw and '{0200' in en:
                    bw -= 24
                s = layout(en, mode, trail, normalize(he), widths, EXTRA, bw)
                new.append(encode(s, EXTRA))
                done += 1; changed = True
            except Exception as e:
                errs += 1
                new.append(orig_codes[k])
        if idx in content.TOWN_TEXTS:
            order, texts = content.TOWN_TEXTS[idx]
            for key in order:
                s = layout('x\r', 'dialog', '', normalize(texts[key]), widths, EXTRA, 216)
                new.append(encode(s, EXTRA)); changed = True
        if idx == content.TRAINER_NAMES:
            for k, name in content.NAMES.items():
                new[k] = encode(layout(name, 'line', '', name, widths, EXTRA), EXTRA); changed = True
        if changed:
            narc.files[idx] = encrypt_file(seed, new)
    rom.setFileByName('msgdata/pl_msg.narc', narc.save())
    first, n = content.patch(rom)
    print('new characters: %d scripts from id %d in Twinleaf Town' % (n, first))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    rom.saveToFile(out_path)
    import shutil
    os.makedirs('out/PokemonPlatinumHebrew/game', exist_ok=True)
    shutil.copy(out_path, 'out/PokemonPlatinumHebrew/game/pokemon_platinum_he.nds')
    print('translated %d / %d strings, %d layout errors -> %s' % (done, total, errs, out_path))


if __name__ == '__main__':
    main(*sys.argv[1:])
