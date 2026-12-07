import struct
from PIL import Image
PAL=[(255,255,255),(60,60,60),(170,170,170),(255,0,0)]
def parse(data):
    hs, wto, n, mw, mh, tw, th = struct.unpack_from('<IIIBBBB', data, 0)
    return hs, wto, n
def glyph_px(data, idx):
    hs, wto, n = parse(data)
    base = hs + idx*64
    px=[[0]*16 for _ in range(16)]
    for t in range(4):
        for row in range(8):
            o=base+t*16+row*2
            v=(data[o]<<8)|data[o+1]   # src[1]->dest[0] swap: dest[0]=src[1]
            # src (png 2bpp) leftmost pixel in high bits of src[0]; src[0]=dest[1]
            v=(data[o+1]<<8)|data[o]
            for x in range(8):
                p=(v>>(14-2*x))&3
                px[(t>>1)*8+row][(t&1)*8+x]=p
    return px
def set_glyph(data, idx, px, width):
    hs, wto, n = parse(data)
    base = hs + idx*64
    for t in range(4):
        for row in range(8):
            v=0
            for x in range(8):
                v|=(px[(t>>1)*8+row][(t&1)*8+x]&3)<<(14-2*x)
            o=base+t*16+row*2
            data[o]=v&0xFF; data[o+1]=v>>8
    data[wto+idx]=width
def widths(data):
    hs,wto,n=parse(data); return list(data[wto:wto+n])
def dump(data, path, scale=3):
    hs,wto,n=parse(data)
    rows=(n+15)//16
    im=Image.new('RGB',(16*17,rows*17),(0,0,255))
    for i in range(n):
        px=glyph_px(data,i)
        for y in range(16):
            for x in range(16):
                im.putpixel(((i%16)*17+x,(i//16)*17+y),PAL[px[y][x]])
    im.resize((im.width*scale,im.height*scale),Image.NEAREST).save(path)
