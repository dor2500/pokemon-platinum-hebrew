import struct
def parse(d):
    o=0; out={}
    n=struct.unpack_from('<I',d,o)[0]; o+=4; out['bg']=[d[o+20*i:o+20*i+20] for i in range(n)]; o+=20*n
    n=struct.unpack_from('<I',d,o)[0]; o+=4; out['obj']=[d[o+32*i:o+32*i+32] for i in range(n)]; o+=32*n
    n=struct.unpack_from('<I',d,o)[0]; o+=4; out['warp']=[d[o+12*i:o+12*i+12] for i in range(n)]; o+=12*n
    n=struct.unpack_from('<I',d,o)[0]; o+=4; out['coord']=[d[o+16*i:o+16*i+16] for i in range(n)]; o+=16*n
    out['rest']=d[o:]
    return out
def build(e):
    b=b''
    for k,sz in (('bg',20),('obj',32),('warp',12),('coord',16)):
        b+=struct.pack('<I',len(e[k]))+b''.join(bytes(x) for x in e[k])
    return b+bytes(e['rest'])
OBJ='<HHHHHHhHHHhhHHi'
def obj(t): return dict(zip(['lid','gfx','move','ttype','flag','script','dir','d0','d1','d2','rx','rz','x','z','y'],struct.unpack(OBJ,bytes(t))))
def objbytes(o): return struct.pack(OBJ,*[o[k] for k in ['lid','gfx','move','ttype','flag','script','dir','d0','d1','d2','rx','rz','x','z','y']])
