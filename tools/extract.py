import sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ndspy.rom, ndspy.narc
from msg import decrypt_file, decode, encode, encrypt_file
r = ndspy.rom.NintendoDSRom.fromFile('work/orig.nds')
n = ndspy.narc.NARC(r.getFileByName('msgdata/pl_msg.narc'))
os.makedirs('work/en', exist_ok=True)
tot = words = bad = 0
for i, data in enumerate(n.files):
    seed, strs = decrypt_file(data)
    dec = [decode(s) for s in strs]
    # roundtrip check
    for s, d in zip(strs, dec):
        if s and s[0] != 0xF100 and encode(d) != (s if s[-1:] == [0xFFFF] else s + [0xFFFF]):
            bad += 1
    json.dump({'seed': seed, 'strings': dec}, open('work/en/%03d.json' % i, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    tot += sum(len(d) for d in dec); words += sum(len(d.split()) for d in dec)
print('chars', tot, 'words', words, 'roundtrip mismatches', bad)
