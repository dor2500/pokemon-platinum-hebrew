"""Gen 4 (Platinum) message file codec."""
import struct, re, os

HERE = os.path.dirname(os.path.abspath(__file__))

def load_charmap():
    c2s, s2c = {}, {}
    for line in open(os.path.join(HERE, 'charmap.txt'), encoding='utf-8'):
        line = line.split('//')[0].rstrip('\r\n')
        if '=' not in line:
            continue
        line = line.lstrip(' \t')
        k, v = line.split('=', 1)
        try:
            code = int(k, 16)
        except ValueError:
            continue
        if code not in c2s:
            c2s[code] = v
        if v not in s2c:
            s2c[v] = code
    return c2s, s2c

C2S, S2C = load_charmap()


def decrypt_file(data):
    num, seed = struct.unpack_from('<HH', data, 0)
    entries = []
    for i in range(num):
        key = (765 * (i + 1) * seed) & 0xFFFF
        key2 = key | (key << 16)
        off, ln = struct.unpack_from('<II', data, 4 + i * 8)
        entries.append((off ^ key2, ln ^ key2))
    out = []
    for i, (off, ln) in enumerate(entries):
        key = (0x91BD3 * (i + 1)) & 0xFFFF
        chars = []
        for j in range(ln):
            c = struct.unpack_from('<H', data, off + j * 2)[0] ^ key
            key = (key + 0x493D) & 0xFFFF
            chars.append(c)
        out.append(chars)
    return seed, out


def encrypt_file(seed, strings):
    num = len(strings)
    hdr = bytearray(struct.pack('<HH', num, seed))
    body = bytearray()
    off = 4 + num * 8
    for i, chars in enumerate(strings):
        key = (765 * (i + 1) * seed) & 0xFFFF
        key2 = key | (key << 16)
        hdr += struct.pack('<II', (off + len(body)) ^ key2, len(chars) ^ key2)
        key = (0x91BD3 * (i + 1)) & 0xFFFF
        for c in chars:
            body += struct.pack('<H', c ^ key)
            key = (key + 0x493D) & 0xFFFF
    return bytes(hdr + body)


def decompress(chars):
    # 0xF100 = 9-bit compressed
    if chars and chars[0] == 0xF100:
        out, bits, n = [], 0, 0
        for c in chars[1:]:
            bits |= (c & 0x7FFF) << n
            n += 15
            while n >= 9:
                v = bits & 0x1FF
                bits >>= 9
                n -= 9
                if v == 0x1FF:
                    return out + [0xFFFF]
                out.append(v)
        return out + [0xFFFF]
    return chars


def decode(chars):
    """codes -> readable string with {CMD xxxx a,b} tokens."""
    chars = decompress(chars)
    s, i = [], 0
    while i < len(chars):
        c = chars[i]
        if c == 0xFFFF:
            break
        if c == 0xFFFE:
            cmd = chars[i + 1]
            n = chars[i + 2]
            args = chars[i + 3:i + 3 + n]
            s.append('{%04X%s}' % (cmd, ''.join(',%d' % a for a in args)))
            i += 3 + n
            continue
        if c == 0xE000:
            s.append('\\n')
        elif c == 0x25BC:
            s.append('\\r')
        elif c == 0x25BD:
            s.append('\\f')
        elif c in C2S and not C2S[c].startswith('{'):
            ch = C2S[c]
            s.append({'\\': '\\\\', '{': '\\{', '[': '['}.get(ch, ch))
        else:
            s.append('{X%04X}' % c)
        i += 1
    return ''.join(s)


TOKEN = re.compile(r'\\n|\\r|\\f|\\\\|\\\{|\{X([0-9A-F]{4})\}|\{([0-9A-F]{4})((?:,\d+)*)\}|.', re.S)

def encode(s, extra=None):
    """readable string -> codes (with 0xFFFF terminator). extra: dict char->code."""
    out = []
    for m in TOKEN.finditer(s):
        t = m.group(0)
        if t == '\\n':
            out.append(0xE000)
        elif t == '\\r':
            out.append(0x25BC)
        elif t == '\\f':
            out.append(0x25BD)
        elif t == '\\\\':
            out.append(S2C['\\'])
        elif t == '\\{':
            out.append(S2C['{'])
        elif m.group(1):
            out.append(int(m.group(1), 16))
        elif m.group(2):
            args = [int(a) for a in m.group(3).split(',')[1:]] if m.group(3) else []
            out += [0xFFFE, int(m.group(2), 16), len(args)] + args
        else:
            if extra and t in extra:
                out.append(extra[t])
            elif t in S2C:
                out.append(S2C[t])
            else:
                raise ValueError('unmappable char %r in %r' % (t, s))
    out.append(0xFFFF)
    return out
