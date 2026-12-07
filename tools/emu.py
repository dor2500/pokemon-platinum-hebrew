import sys, os
from desmume.emulator import DeSmuME
from desmume.controls import Keys, keymask
rom = sys.argv[1]; script = sys.argv[2]
if script.startswith('@'):
    script = open(script[1:]).read()
elif '@' in script:
    script = ';'.join(open(x[1:]).read() if x.strip().startswith('@') else x.strip() for x in script.split(';'))
outdir = sys.argv[3]
os.makedirs(outdir, exist_ok=True)
emu = DeSmuME(); emu.open(rom); emu.volume_set(0)
def run(n):
    for _ in range(n): emu.cycle(with_joystick=False)
def press(k, hold=6, after=30):
    emu.input.keypad_add_key(keymask(getattr(Keys, 'KEY_' + k))); run(hold)
    emu.input.keypad_rm_key(keymask(getattr(Keys, 'KEY_' + k))); run(after)
shot = 0
import struct, random
POS = 0x227f3c0
def pos():
    m = emu.memory.unsigned
    return m[POS] | m[POS+1] << 8, m[POS+4] | m[POS+5] << 8
def step(d):
    k = keymask(getattr(Keys, 'KEY_' + d)); emu.input.keypad_add_key(k); run(9); emu.input.keypad_rm_key(k); run(10)
def goto(tx, tz, budget=400):
    rnd = random.Random(1)
    for _ in range(budget):
        x, z = pos()
        if (x, z) == (tx, tz): return True
        opts = []
        if tx != x: opts.append('RIGHT' if tx > x else 'LEFT')
        if tz != z: opts.append('DOWN' if tz > z else 'UP')
        rnd.shuffle(opts)
        moved = False
        for d in opts:
            step(d); step(d) if pos() == (x, z) else None
            if pos() != (x, z): moved = True; break
        if not moved:
            d = rnd.choice(['UP', 'DOWN', 'LEFT', 'RIGHT'])
            for _ in range(rnd.randint(1, 3)): step(d)
    print('goto failed at', pos(), 'target', (tx, tz)); return False
for cmd in script.split(';'):
    cmd = cmd.strip()
    if not cmd: continue
    op, *a = cmd.split()
    if op == 'wait': run(int(a[0]))
    elif op == 'press':
        for _ in range(int(a[1]) if len(a) > 1 else 1): press(a[0], after=int(a[2]) if len(a) > 2 else 30)
    elif op == 'touch':
        emu.input.touch_set_pos(int(a[0]), int(a[1])); run(20); emu.input.touch_release(); run(30)
    elif op == 'save':
        emu.savestate.save_file(os.path.abspath(a[0]))
    elif op == 'load':
        emu.savestate.load_file(os.path.abspath(a[0]))
    elif op == 'hold':
        k = keymask(getattr(Keys, 'KEY_' + a[0])); emu.input.keypad_add_key(k); run(int(a[1])); emu.input.keypad_rm_key(k); run(10)
    elif op == 'goto':
        goto(int(a[0]), int(a[1]))
    elif op == 'pos':
        print('pos', pos())
    elif op == 'face':
        step(a[0])
    elif op == 'shot':
        emu.screenshot().save(os.path.join(outdir, a[0] + '.png')); shot += 1
