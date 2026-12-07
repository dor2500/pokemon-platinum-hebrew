"""Rewrite wild encounters so all 493 Pokémon can be caught.

Areas are ranked by their wild levels and species by base stat total, so weak
Pokémon show up early and strong ones (legendaries included) late, in the rare slots.
Every species 1-493 appears in grass at least once; water slots use Water-type Pokémon.
"""
import struct, random
import ndspy.narc

ENC = 'fielddata/encountdata/pl_enc_data.narc'
PERSONAL = 'poketool/personal/pl_personal.narc'
N_SPECIES = 493
WATER = 11
OFF_SWARM, OFF_DAY, OFF_NIGHT, OFF_RADAR = 100, 108, 116, 124
OFF_DUAL = 164          # 5 tables x 2
WATER_TABLES = [204, 248, 292, 336, 380]   # surf, unused, old, good, super


def species_info(rom):
    p = ndspy.narc.NARC(rom.getFileByName(PERSONAL))
    info = {}
    for s in range(1, N_SPECIES + 1):
        d = p.files[s]
        info[s] = (sum(d[0:6]), d[6], d[7])
    return info


def pick(pool_sorted, usage, center, n, rng, width=45):
    """choose n distinct species near rank `center`, preferring unused ones."""
    lo = max(0, center - width); hi = min(len(pool_sorted), center + width + 1)
    window = pool_sorted[lo:hi]
    cand = sorted(window, key=lambda s: (usage[s], rng.random()))
    chosen = cand[:n]
    for s in chosen:
        usage[s] += 1
    return chosen


def patch(rom, seed=4):
    rng = random.Random(seed)
    info = species_info(rom)
    narc = ndspy.narc.NARC(rom.getFileByName(ENC))
    files = [bytearray(f) for f in narc.files]

    land = []
    for i, f in enumerate(files):
        if struct.unpack_from('<I', f, 0)[0] > 0:
            lv = [struct.unpack_from('<b', f, 4 + 8 * k)[0] for k in range(12)]
            land.append((sum(lv) / 12, i))
    land.sort()
    by_bst = sorted(range(1, N_SPECIES + 1), key=lambda s: (info[s][0], s))
    usage = {s: 0 for s in by_bst}
    na = len(land)
    for rank, (_, i) in enumerate(land):
        f = files[i]
        center = round(rank / max(1, na - 1) * (len(by_bst) - 1))
        chosen = pick(by_bst, usage, center, 12, rng)
        chosen.sort(key=lambda s: info[s][0])     # strongest into the rarest slots
        for k, s in enumerate(chosen):
            struct.pack_into('<i', f, 4 + 8 * k + 4, s)
        slot = lambda k: chosen[k]
        struct.pack_into('<ii', f, OFF_SWARM, slot(0), slot(1))
        struct.pack_into('<ii', f, OFF_DAY, slot(2), slot(3))
        struct.pack_into('<ii', f, OFF_NIGHT, slot(2), slot(3))
        struct.pack_into('<iiii', f, OFF_RADAR, slot(4), slot(5), slot(10), slot(11))
        for t in range(5):
            struct.pack_into('<ii', f, OFF_DUAL + 8 * t, slot(8), slot(9))

    # guarantee coverage: put any species still missing into a rare slot of a fitting area
    missing = [s for s in by_bst if usage[s] == 0]
    for s in missing:
        rank = by_bst.index(s)
        target = land[min(na - 1, round(rank / (len(by_bst) - 1) * (na - 1)))][1]
        f = files[target]
        # replace the most duplicated species among slots 6-11
        best = max(range(6, 12), key=lambda k: usage[struct.unpack_from('<i', f, 4 + 8 * k + 4)[0]])
        old = struct.unpack_from('<i', f, 4 + 8 * best + 4)[0]
        usage[old] -= 1; usage[s] += 1
        struct.pack_into('<i', f, 4 + 8 * best + 4, s)

    # water
    water_pool = sorted([s for s in by_bst if WATER in info[s][1:]], key=lambda s: (info[s][0], s))
    wusage = {s: 0 for s in water_pool}
    wslots = []
    for i, f in enumerate(files):
        for off in WATER_TABLES:
            if struct.unpack_from('<I', f, off)[0] > 0:
                lv = [struct.unpack_from('<b', f, off + 4 + 8 * k)[0] for k in range(5)]
                wslots.append((sum(lv) / 5, i, off))
    wslots.sort()
    nw = len(wslots)
    for rank, (_, i, off) in enumerate(wslots):
        center = round(rank / max(1, nw - 1) * (len(water_pool) - 1))
        chosen = pick(water_pool, wusage, center, 5, rng, width=12)
        chosen.sort(key=lambda s: info[s][0])
        for k, s in enumerate(chosen):
            struct.pack_into('<i', files[i], off + 4 + 8 * k + 4, s)

    narc.files = [bytes(f) for f in files]
    rom.setFileByName(ENC, narc.save())
    covered = sum(1 for s in usage if usage[s] > 0)
    return covered, na, nw
