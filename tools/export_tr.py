"""Export the translation cache to translation/NNN.json, keyed by string index.

The repository ships only these Hebrew files (no English game text).
Each file maps "index" -> Hebrew text for message file NNN of msgdata/pl_msg.narc.
"""
import os, json, glob, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout import prepare

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
cache = json.load(open('work/tr/cache.json', encoding='utf-8'))
os.makedirs('translation', exist_ok=True)
n = 0
for f in sorted(glob.glob('work/en/*.json')):
    idx = os.path.basename(f)[:3]
    out = {}
    for k, en in enumerate(json.load(open(f, encoding='utf-8'))['strings']):
        he = cache.get(prepare(en)[1])
        if he is not None:
            out[str(k)] = he
    if out:
        with open('translation/%s.json' % idx, 'w', encoding='utf-8') as fp:
            json.dump(out, fp, ensure_ascii=False, indent=0)
        n += len(out)
print('exported %d strings' % n)
