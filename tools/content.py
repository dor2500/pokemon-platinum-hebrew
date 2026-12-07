"""New original characters in Twinleaf Town (scripts, events, trainers, Hebrew text)."""
import struct, json, os
import ndspy.narc
import events

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OP = json.load(open(os.path.join(HERE, 'decomp', 'opcodes.json')))

TWINLEAF_EVENTS = 390
TWINLEAF_SCRIPTS = 1052
TWINLEAF_TEXT = 554
TRAINER_NAMES = 618

FLAG_HAS_POKEDEX = 0x90
F_GIFT, F_BARAK, F_NOGA = 0x94, 0x95, 0x96          # unused flags in Platinum
VAR_RESULT = 0x800C

# gfx ids (generated/object_events_gfx.txt line-1)
GFX_OLD_WOMAN, GFX_SAILOR, GFX_ACE_TRAINER_F, GFX_EXPERT_M = 165, 56, 14, 17
# trainer classes (generated/trainer_classes.txt line-1)
CLASS_SAILOR, CLASS_ACE_TRAINER_F = 46, 25
TR_BARAK, TR_NOGA = 5, 6                               # TRAINER_DUMMY_005/006

SP = dict(RIOLU=447, EEVEE=133, DRATINI=147, LARVITAR=246, BELDUM=374, GIBLE=443, PIKACHU=25,
          LUCARIO=448, GARCHOMP=445, DRAGONITE=149, TYRANITAR=248, METAGROSS=376, TOGEKISS=468,
          STARAVIA=397, MACHOP=66, BUIZEL=418, SHINX=403)
IT = dict(MASTER_BALL=1, ULTRA_BALL=2, RARE_CANDY=50, EXP_SHARE=216, MAX_POTION=24, FULL_RESTORE=23,
          LEFTOVERS=234, LUCKY_EGG=231, MAX_REPEL=77, SITRUS_BERRY=158, LIFE_ORB=270, FOCUS_SASH=275,
          CHOICE_SCARF=287, NUGGET=92)

# ---------------------------------------------------------------- texts (Hebrew)
TEXTS = {
    'gift_notyet': 'שלום, ילד יקר! אני סבתא שושנה.<p>תחזור אליי אחרי שתקבל את הפוקידקס מפרופסור רואן, ויהיה לי משהו מיוחד בשבילך.',
    'gift_full': 'אוי, הצוות שלך כמעט מלא!<p>תשאיר מקום לשלושה פוקימונים ותחזור אליי.',
    'gift_hello': 'הנה אתה! שמעתי שהתחלת מסע גדול.<p>סבתא שושנה תמיד דואגת שלנכדים שלה יהיה כל מה שצריך!',
    'gift_got': 'קיבלת את ריולו, איווי ודרטיני!<p>וגם כדור מאסטר, ממתקים נדירים, שיתוף נ”ס, ביצת מזל וכמה כדורי אולטרה!',
    'gift_done': 'תשמור על הפוקימונים שלי טוב, כן?<p>ותאכל משהו, אתה נראה רזה!',
    'barak_hi': 'אהוי! אני קפטן ברק, מלח שהפליג בכל ימי סינו!<p>הים לימד אותי דבר אחד: רק מי שנלחם מול הגלים מתחזק!<p>בוא נראה מה יש לך!',
    'barak_win': 'וואו, ניצחת אותי ביושר! אתה מלח אמיתי!<p>הנה, קח את זה לדרך. זה יעזור לפוקימונים שלך לגדול.',
    'barak_done': 'כשהרוח נושבת חזק, פוקימונים אמיצים מתחזקים. בהצלחה, מלח!',
    'noga_hi': 'אני המאסטרית נוגה. אני מאמנת פוקימונים כבר שלושים שנה.<p>הצוות שלי חזק מאוד. רק מאמנים מנוסים מצליחים מולו.<p>אתה בטוח שאתה רוצה להילחם בי?',
    'noga_no': 'החלטה חכמה. תתאמן עוד ותחזור אליי.',
    'noga_win': 'מדהים... מזמן לא הפסדתי ככה!<p>אתה ראוי לפרס של מאסטר אמיתי.',
    'noga_done': 'אני מחכה לראות אותך באליטה ארבע. אל תאכזב אותי!',
    'need_mon': 'אין לך אף פוקימון! תחזור אליי כשיהיה לך פוקימון משלך.',
    'avner': 'שלום! אני אבנר המספר, ואני יודע אלף סיפורים!<p>טיפ: אם תחזיק את כפתור B על אופניים, תוכל לקפוץ מעל מכשולים מסוימים!<p>בדיחה: למה פיקאצ’ו לא משחק קלפים? כי הוא תמיד מקבל זרם!<p>טיפ: פוקימונים מכל האזורים מסתובבים עכשיו בדשא. תבדוק כל מסלול!<p>ובדיחה אחרונה: מה אומר מגיקארפ אחרי שהוא מנצח? “סוף סוף נתתי בראש!”',
}
ORDER = list(TEXTS)
NAMES = {TR_BARAK: 'ברק', TR_NOGA: 'נוגה'}


def text_ids(rom):
    # build.py has already appended TEXTS (in ORDER) to the end of the Twinleaf text bank
    import ndspy.narc
    count = struct.unpack_from('<H', ndspy.narc.NARC(rom.getFileByName('msgdata/pl_msg.narc')).files[TWINLEAF_TEXT], 0)[0]
    base = count - len(ORDER)
    return {k: base + i for i, k in enumerate(ORDER)}


# ---------------------------------------------------------------- tiny script assembler
class Asm:
    def __init__(self):
        self.b = bytearray(); self.labels = {}; self.fix = []

    def op(self, name, *shorts):
        self.b += struct.pack('<H', OP['SCRCMD_' + name])
        for s in shorts:
            self.b += struct.pack('<H', s)
        return self

    def byte_op(self, name, *bytes_):
        self.b += struct.pack('<H', OP['SCRCMD_' + name]) + bytes(bytes_)

    def label(self, n):
        self.labels[n] = len(self.b)

    def goto_if(self, cond, lbl):
        self.b += struct.pack('<HB', OP['SCRCMD_GOTOIF'], cond)
        self.fix.append((len(self.b), lbl)); self.b += b'\0\0\0\0'

    def goto(self, lbl):
        self.b += struct.pack('<H', OP['SCRCMD_GOTO'])
        self.fix.append((len(self.b), lbl)); self.b += b'\0\0\0\0'

    def msg(self, mid):
        self.byte_op('MESSAGE', mid)

    def say_end(self, mid):
        self.msg(mid); self.op('WAITBUTTON'); self.op('CLOSEMESSAGE'); self.op('RELEASEALL'); self.op('END')

    def finish(self):
        for pos, lbl in self.fix:
            struct.pack_into('<i', self.b, pos, self.labels[lbl] - (pos + 4))
        return bytes(self.b)


EQ, NE, LT, GT = 1, 5, 0, 2


def script_gift(t):
    a = Asm()
    a.op('LOCKALL'); a.op('FACEPLAYER')
    a.op('CHECKFLAG', F_GIFT); a.goto_if(EQ, 'done')
    if not os.environ.get('PKTEST'):
        a.op('CHECKFLAG', FLAG_HAS_POKEDEX); a.goto_if(LT, 'notyet')
    a.op('GETPARTYCOUNT', VAR_RESULT); a.op('COMPAREVARTOVALUE', VAR_RESULT, 3); a.goto_if(GT, 'full')
    a.msg(t['gift_hello']); a.op('WAITBUTTON')
    for sp in ('RIOLU', 'EEVEE', 'DRATINI'):
        a.op('GIVEPOKEMON', SP[sp], 10, 0, VAR_RESULT)
    for it, n in (('MASTER_BALL', 1), ('RARE_CANDY', 10), ('EXP_SHARE', 1), ('LUCKY_EGG', 1), ('ULTRA_BALL', 20), ('MAX_REPEL', 5)):
        a.op('ADDITEM', IT[it], n, VAR_RESULT)
    a.op('SETFLAG', F_GIFT)
    a.say_end(t['gift_got'])
    a.label('done'); a.say_end(t['gift_done'])
    a.label('notyet'); a.say_end(t['gift_notyet'])
    a.label('full'); a.say_end(t['gift_full'])
    return a.finish()


def script_trainer(t, flag, trainer, hi, win, done, reward, ask=None, no=None):
    a = Asm()
    a.op('LOCKALL'); a.op('FACEPLAYER')
    a.op('CHECKFLAG', flag); a.goto_if(EQ, 'done')
    a.op('GETPARTYCOUNT', VAR_RESULT); a.op('COMPAREVARTOVALUE', VAR_RESULT, 0); a.goto_if(EQ, 'nomon')
    a.msg(t[hi])
    if ask:
        a.op('SHOWYESNOMENU', VAR_RESULT)
        a.op('COMPAREVARTOVALUE', VAR_RESULT, 1); a.goto_if(EQ, 'no')
    else:
        a.op('WAITBUTTON')
    a.op('CLOSEMESSAGE')
    a.op('STARTTRAINERBATTLE', trainer, 0)
    a.op('CHECKWONBATTLE', VAR_RESULT)
    a.op('COMPAREVARTOVALUE', VAR_RESULT, 0); a.goto_if(EQ, 'lost')
    a.op('SETFLAG', flag)
    for it, n in reward:
        a.op('ADDITEM', IT[it], n, VAR_RESULT)
    a.say_end(t[win])
    a.label('lost'); a.op('BLACKOUTFROMBATTLE'); a.op('RELEASEALL'); a.op('END')
    a.label('done'); a.say_end(t[done])
    a.label('nomon'); a.say_end(t['need_mon'])
    if ask:
        a.label('no'); a.say_end(t[no])
    return a.finish()


def script_talk(t, key):
    a = Asm()
    a.op('LOCKALL'); a.op('FACEPLAYER')
    a.say_end(t[key])
    return a.finish()


def add_scripts(data, scripts):
    """append script entries to a script file; returns (new_bytes, first_new_id)."""
    offs = []
    o = 0
    while struct.unpack_from('<H', data, o)[0] != 0xFD13:
        offs.append(o + 4 + struct.unpack_from('<i', data, o)[0]); o += 4
    hdr_end = o + 2
    body = data[hdr_end:]
    n_old, n_new = len(offs), len(scripts)
    shift = 4 * n_new
    new_hdr_len = 4 * (n_old + n_new) + 2
    targets = [x + shift for x in offs]
    pos = hdr_end + shift + len(body)
    pos += pos & 1
    blob = bytearray()
    new_targets = []
    for s in scripts:
        new_targets.append(pos + len(blob)); blob += s
        if len(blob) & 1: blob += b'\0'
    out = bytearray()
    for i, tgt in enumerate(targets + new_targets):
        out += struct.pack('<i', tgt - (4 * i + 4))
    out += struct.pack('<H', 0xFD13)
    assert len(out) == new_hdr_len
    out += body
    if len(out) & 1: out += b'\0'
    out += blob
    return bytes(out), n_old + 1


def mon(level, species, item=None, iv=0):
    return (iv, level, species, item)


def write_trainer(rom, tid, cls, party, ai=7):
    td = ndspy.narc.NARC(rom.getFileByName('poketool/trainer/trdata.narc'))
    tp = ndspy.narc.NARC(rom.getFileByName('poketool/trainer/trpoke.narc'))
    has_item = any(m[3] for m in party)
    td.files[tid] = struct.pack('<BBBB4HII', 2 if has_item else 0, cls, 0, len(party), 0, 0, 0, 0, ai, 0)
    b = b''
    for iv, lv, sp, it in party:
        b += struct.pack('<HHH', iv, lv, sp) + (struct.pack('<H', it or 0) if has_item else b'') + struct.pack('<H', 0)
    tp.files[tid] = b
    rom.setFileByName('poketool/trainer/trdata.narc', td.save())
    rom.setFileByName('poketool/trainer/trpoke.narc', tp.save())


def patch(rom):
    t = text_ids(rom)
    # trainers
    write_trainer(rom, TR_BARAK, CLASS_SAILOR, [mon(9, SP['MACHOP'], iv=50), mon(10, SP['BUIZEL'], iv=50), mon(11, SP['STARAVIA'], iv=60)], ai=1)
    I = IT
    write_trainer(rom, TR_NOGA, CLASS_ACE_TRAINER_F, [
        mon(62, SP['LUCARIO'], I['LIFE_ORB'], 255), mon(62, SP['TOGEKISS'], I['LEFTOVERS'], 255),
        mon(63, SP['METAGROSS'], I['SITRUS_BERRY'], 255), mon(63, SP['TYRANITAR'], I['FOCUS_SASH'], 255),
        mon(64, SP['DRAGONITE'], I['CHOICE_SCARF'], 255), mon(66, SP['GARCHOMP'], I['SITRUS_BERRY'], 255)])
    # scripts
    narc = ndspy.narc.NARC(rom.getFileByName('fielddata/script/scr_seq.narc'))
    scripts = [
        script_gift(t),
        script_trainer(t, F_BARAK, TR_BARAK, 'barak_hi', 'barak_win', 'barak_done', [('RARE_CANDY', 3), ('MAX_POTION', 3)]),
        script_trainer(t, F_NOGA, TR_NOGA, 'noga_hi', 'noga_win', 'noga_done', [('MASTER_BALL', 1), ('NUGGET', 5)], ask=True, no='noga_no'),
        script_talk(t, 'avner'),
    ]
    data, first = add_scripts(narc.files[TWINLEAF_SCRIPTS], scripts)
    narc.files[TWINLEAF_SCRIPTS] = data
    rom.setFileByName('fielddata/script/scr_seq.narc', narc.save())
    # objects
    ev_narc = ndspy.narc.NARC(rom.getFileByName('fielddata/eventdata/zone_event.narc'))
    ev = events.parse(ev_narc.files[TWINLEAF_EVENTS])
    base = events.obj(ev['obj'][0])
    used = {events.obj(o)['lid'] for o in ev['obj']}
    lid = max(used) + 1
    placements = [  # (gfx, x, z, dir) on tiles other NPCs walk on
        (GFX_OLD_WOMAN, 120, 878, 2),
        (GFX_SAILOR, 112, 883, 3),
        (GFX_ACE_TRAINER_F, 118, 878, 3),
        (GFX_EXPERT_M, 108, 887, 1),
    ]
    for k, (gfx, x, z, d) in enumerate(placements):
        o = dict(base)
        o.update(lid=lid + k, gfx=gfx, move=14 + d, ttype=0, flag=0, script=first + k, dir=d,
                 d0=0, d1=0, d2=0, rx=0, rz=0, x=x, z=z, y=base['y'])
        ev['obj'].append(events.objbytes(o))
    ev_narc.files[TWINLEAF_EVENTS] = events.build(ev)
    rom.setFileByName('fielddata/eventdata/zone_event.narc', ev_narc.save())
    return first, len(scripts)
