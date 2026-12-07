package com.platinumhe.patcher;

import java.util.zip.CRC32;

public final class Bps {
    private static long crc32(byte[] d, int len) {
        CRC32 c = new CRC32();
        c.update(d, 0, len);
        return c.getValue();
    }

    private static long num(byte[] d, int[] pos) {
        long n = 0, shift = 1;
        while (true) {
            int x = d[pos[0]++] & 0xFF;
            n += (x & 0x7FL) * shift;
            if ((x & 0x80) != 0) return n;
            shift <<= 7;
            n += shift;
        }
    }

    private static long u32(byte[] d, int p) {
        return (d[p] & 0xFFL)
            | ((d[p + 1] & 0xFFL) << 8)
            | ((d[p + 2] & 0xFFL) << 16)
            | ((d[p + 3] & 0xFFL) << 24);
    }

    public static byte[] apply(byte[] src, byte[] patch) {
        if (patch.length < 16 || patch[0] != 'B' || patch[1] != 'P' || patch[2] != 'S' || patch[3] != '1') {
            throw new IllegalArgumentException("קובץ הטלאי פגום.");
        }
        if (crc32(patch, patch.length - 4) != u32(patch, patch.length - 4)) {
            throw new IllegalArgumentException("קובץ הטלאי פגום (CRC).");
        }
        if (crc32(src, src.length) != u32(patch, patch.length - 12)) {
            throw new IllegalArgumentException("זה לא קובץ ה-ROM הנכון.\nצריך Pokémon Platinum (USA, CPUE).");
        }
        int[] p = new int[] { 4 };
        num(patch, p); // source size
        int tsize = (int) num(patch, p);
        int msize = (int) num(patch, p);
        p[0] += msize;

        byte[] out = new byte[tsize];
        int op = 0, srel = 0, trel = 0, end = patch.length - 12;
        while (p[0] < end) {
            long d = num(patch, p);
            int cmd = (int) (d & 3);
            int len = (int) (d >> 2) + 1;
            if (cmd == 0) {
                System.arraycopy(src, op, out, op, len);
            } else if (cmd == 1) {
                System.arraycopy(patch, p[0], out, op, len);
                p[0] += len;
            } else {
                long v = num(patch, p);
                int off = (int) (v >> 1);
                if ((v & 1) != 0) off = -off;
                if (cmd == 2) {
                    srel += off;
                    System.arraycopy(src, srel, out, op, len);
                    srel += len;
                } else {
                    trel += off;
                    for (int i = 0; i < len; i++) out[op + i] = out[trel + i];
                    trel += len;
                }
            }
            op += len;
        }
        if (crc32(out, out.length) != u32(patch, patch.length - 8)) {
            throw new IllegalStateException("שגיאה ביצירת ה-ROM המתורגם.");
        }
        return out;
    }
}
