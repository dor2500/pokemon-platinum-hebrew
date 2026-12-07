"""Create and apply BPS patches (byuu's format, works with Floating IPS / Rom Patcher JS).

  python tools/bps.py make  original.nds  hebrew.nds  out/patch.bps
  python tools/bps.py apply original.nds  patch.bps   hebrew.nds
"""
import sys, zlib, struct

BLOCK = 64      # source index granularity
STEP = 4        # target scan step (NDS files are at least 4-byte aligned)


def _num(n):
    out = bytearray()
    while True:
        x = n & 0x7F
        n >>= 7
        if n == 0:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        n -= 1


def _read_num(d, p):
    n, shift = 0, 1
    while True:
        x = d[p]; p += 1
        n += (x & 0x7F) * shift
        if x & 0x80:
            return n, p
        shift <<= 7
        n += shift


def _signed(v):
    return _num((abs(v) << 1) | (1 if v < 0 else 0))


def make(src, dst):
    index = {}
    for s in range(0, len(src) - BLOCK + 1, BLOCK):
        index.setdefault(src[s:s + BLOCK], s)
    out = bytearray(b'BPS1' + _num(len(src)) + _num(len(dst)) + _num(0))
    lit_start = 0
    src_rel = 0
    p = 0
    n = len(dst)

    def flush_literal(end):
        nonlocal lit_start
        if end > lit_start:
            out.extend(_num(((end - lit_start - 1) << 2) | 1))
            out.extend(dst[lit_start:end])
        lit_start = end

    while p + BLOCK <= n:
        s = index.get(dst[p:p + BLOCK])
        if s is None:
            p += STEP
            continue
        # extend backwards into the pending literal
        b = 0
        while p - b > lit_start and s - b > 0 and dst[p - b - 1] == src[s - b - 1]:
            b += 1
        start, s0 = p - b, s - b
        # extend forwards in chunks
        e, se = p + BLOCK, s + BLOCK
        while e < n and se < len(src):
            k = min(4096, n - e, len(src) - se)
            if dst[e:e + k] == src[se:se + k]:
                e += k; se += k
                continue
            while e < n and se < len(src) and dst[e] == src[se]:
                e += 1; se += 1
            break
        flush_literal(start)
        length = e - start
        if s0 == start:
            out.extend(_num(((length - 1) << 2) | 0))          # SourceRead
        else:
            out.extend(_num(((length - 1) << 2) | 2))          # SourceCopy
            out.extend(_signed(s0 - src_rel))
            src_rel = s0 + length
        lit_start = p = e
    flush_literal(n)
    out += struct.pack('<II', zlib.crc32(src), zlib.crc32(dst))
    out += struct.pack('<I', zlib.crc32(out))
    return bytes(out)


def apply(src, patch):
    if patch[:4] != b'BPS1':
        raise ValueError('not a BPS patch')
    if zlib.crc32(patch[:-4]) != struct.unpack('<I', patch[-4:])[0]:
        raise ValueError('patch is damaged')
    scrc, dcrc = struct.unpack('<II', patch[-12:-4])
    if zlib.crc32(src) != scrc:
        raise ValueError('this is not the expected original ROM (CRC32 %08X, expected %08X)'
                         % (zlib.crc32(src), scrc))
    p = 4
    ssize, p = _read_num(patch, p)
    tsize, p = _read_num(patch, p)
    msize, p = _read_num(patch, p)
    p += msize
    out = bytearray(tsize)
    o = srel = trel = 0
    end = len(patch) - 12
    while p < end:
        d, p = _read_num(patch, p)
        cmd, ln = d & 3, (d >> 2) + 1
        if cmd == 0:
            out[o:o + ln] = src[o:o + ln]
        elif cmd == 1:
            out[o:o + ln] = patch[p:p + ln]; p += ln
        else:
            v, p = _read_num(patch, p)
            v = -(v >> 1) if v & 1 else v >> 1
            if cmd == 2:
                srel += v
                out[o:o + ln] = src[srel:srel + ln]; srel += ln
            else:
                trel += v
                for i in range(ln):
                    out[o + i] = out[trel + i]
                trel += ln
        o += ln
    if zlib.crc32(out) != dcrc:
        raise ValueError('result CRC mismatch')
    return bytes(out)


if __name__ == '__main__':
    op, a, b, c = sys.argv[1:5]
    A = open(a, 'rb').read(); B = open(b, 'rb').read()
    res = make(A, B) if op == 'make' else apply(A, B)
    open(c, 'wb').write(res)
    print('%s -> %s (%d bytes)' % (op, c, len(res)))
