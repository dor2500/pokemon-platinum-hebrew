"""New original characters in Twinleaf Town (scripts, events, trainers, Hebrew text)."""
import struct, json, os
import ndspy.narc
import events

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OP = json.load(open(os.path.join(HERE, 'decomp', 'opcodes.json')))

TWINLEAF_EVENTS, TWINLEAF_SCRIPTS, TWINLEAF_TEXT = 390, 1052, 554
SANDGEM_EVENTS, SANDGEM_SCRIPTS, SANDGEM_TEXT = 397, 1059, 561
JUBILIFE_EVENTS, JUBILIFE_SCRIPTS, JUBILIFE_TEXT = 2, 2, 23
TRAINER_NAMES = 618

FLAG_HAS_POKEDEX = 0x90
# unused flags in Platinum
F_GIFT, F_BARAK, F_NOGA = 0x94, 0x95, 0x96
F_DANI, F_ITAY, F_RONI, F_OMER, F_YANIV = 0xA4, 0xAA, 0xAE, 0xB7, 0xD4
VAR_RESULT = 0x800C

# gfx ids (generated/object_events_gfx.txt line-1)
GFX_OLD_WOMAN, GFX_SAILOR, GFX_ACE_TRAINER_F, GFX_EXPERT_M = 165, 56, 14, 17
GFX_COLLECTOR, GFX_NURSE, GFX_SCIENTIST_M, GFX_GENTLEMAN = 19, 26, 29, 36
GFX_CLOWN, GFX_BLACK_BELT, GFX_PSYCHIC = 43, 51, 70
# trainer classes (generated/trainer_classes.txt line-1)
CLASS_SAILOR, CLASS_ACE_TRAINER_F = 46, 25
CLASS_BLACK_BELT, CLASS_GENTLEMAN, CLASS_COLLECTOR, CLASS_PSYCHIC_M = 14, 34, 37, 49
TR_BARAK, TR_NOGA, TR_ITAY, TR_OMER, TR_YANIV = 5, 6, 7, 8, 9   # TRAINER_DUMMY_005..009

SP = dict(RIOLU=447, EEVEE=133, DRATINI=147, LARVITAR=246, BELDUM=374, GIBLE=443, PIKACHU=25,
          LUCARIO=448, GARCHOMP=445, DRAGONITE=149, TYRANITAR=248, METAGROSS=376, TOGEKISS=468,
          STARAVIA=397, MACHOP=66, BUIZEL=418, SHINX=403,
          BULBASAUR=1, CHARMANDER=4, SQUIRTLE=7, TREECKO=252, TORCHIC=255, MUDKIP=258,
          TOGEPI=175, BAGON=371, MACHOKE=67, HERACROSS=214, ALAKAZAM=65, GENGAR=94, GARDEVOIR=282)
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
SANDGEM_TEXTS = {
    'dani_notyet': 'שלום! אני פרופסור דני, עוזר מחקר של פרופסור רואן.<p>קבל קודם את הפוקידקס מהמעבדה, ואז תחזור אליי למתנה מיוחדת מקנטו!',
    'dani_full': 'אין לך מספיק מקום בצוות!<p>תפנה מקום לשלושה פוקימונים ותחזור אליי.',
    'dani_hello': 'כל הכבוד שקיבלת את הפוקידקס!<p>הבאתי איתי שלושה פוקימונים נדירים ממחוז קנטו. קח אותם באהבה!',
    'dani_got': 'קיבלת את בלבאזור, צ’ארמנדר וסקווירטל!<p>וגם 20 כדורי אולטרה ו־5 ממתקים נדירים!',
    'dani_done': 'תגדל את שלושת המתחילים של קנטו היטב!<p>הם יהפכו לחזקים במיוחד.',
    'michal_heal': 'שלום! אני האחות מיכל.<p>בוא ארפא את כל הפוקימונים שלך כאן ועכשיו!<p>הצוות שלך בריא ומלא אנרגיה! בהצלחה במסע!',
    'itay_hi': 'היי! אני איתי האספן!<p>אני אוסף פוקימונים נדירים מכל סינו. בוא נבדוק מי חזק יותר!',
    'itay_win': 'וואו, קרב מעולה! הפוקימונים שלך מרשימים מאוד.<p>קח את זה לדרך!',
    'itay_done': 'אומרים שבדשא של סנדג’ם אפשר למצוא פוקימונים מפתיעים. תמשיך לחקור!',
    'need_mon': 'אין לך אף פוקימון! תחזור אליי כשיהיה לך פוקימון משלך.',
}
JUBILIFE_TEXTS = {
    'roni_full': 'הצוות שלך מלא מדי כרגע!<p>תשאיר מקום לשלושה פוקימונים ותחזור אליי.',
    'roni_hello': 'שלום, מאמן צעיר! אני רוני האספן.<p>הבאתי במיוחד ממחוז הואן את שלושת המתחילים הקלאסיים. הם שלך!',
    'roni_got': 'קיבלת את טריקו, טורצ’יק ומדקיפ!<p>וגם שרידי אוכל, צעיף בחירה ו־10 כדורי אולטרה!',
    'roni_done': 'עם המתחילים של הואן והציוד שנתתי לך, אף מכון לא יעצור אותך!',
    'omer_hi': 'הא! אני הסנסאי עומר!<p>האגרופים והפוקימונים שלי מתאמנים כל יום בג’ובילייף.<p>מוכן לאתגר אמיתי?',
    'omer_no': 'חכם לבדוק כוחות קודם. תחזור כשתהיה מוכן!',
    'omer_win': 'רוח לחימה אדירה! ניצחת בכבוד.<p>קח את כדור החיים הזה ואת האספקה!',
    'omer_done': 'המשך להתאמן! הדרך לליגה של סינו עוד ארוכה.',
    'yaniv_hi': 'אני הקוסם יניב... אני רואה עתיד של קרב גדול!<p>הצוות שלי ברמות 36 עד 40. אתה מעז להילחם בי?',
    'yaniv_no': 'כוחותיך עדיין לא בשלים. תתאמן ותשוב!',
    'yaniv_win': 'בלתי ייאמן! אפילו החיזיון שלי לא צפה את זה!<p>קח כדור מאסטר ונאגטים כפרס!',
    'yaniv_done': 'הגורל שלך מזהיר. נתראה בפסגה!',
    'tal_heal': 'אהלן! אני טל הבדחן!<p>בוא קודם ארפא לך את הצוות בחינם... הופ! כולם בריאים!<p>בדיחה: מה עושה סנורלקס כשהוא ממהר? מתהפך לצד השני!<p>טיפ: כל 493 הפוקימונים מפוזרים במשחק, אז תבדוק כל אזור!',
    'need_mon': 'אין לך אף פוקימון! תחזור אליי כשיהיה לך פוקימון משלך.',
}

TOWN_TEXTS = {
    TWINLEAF_TEXT: (list(TEXTS), TEXTS),
    SANDGEM_TEXT: (list(SANDGEM_TEXTS), SANDGEM_TEXTS),
    JUBILIFE_TEXT: (list(JUBILIFE_TEXTS), JUBILIFE_TEXTS),
}
ORDER = list(TEXTS)
NAMES = {TR_BARAK: 'ברק', TR_NOGA: 'נוגה', TR_ITAY: 'איתי', TR_OMER: 'עומר', TR_YANIV: 'יניב'}


def text_ids(rom, bank, order):
    # build.py has already appended order texts to the end of the text bank
    count = struct.unpack_from('<H', ndspy.narc.NARC(rom.getFileByName('msgdata/pl_msg.narc')).files[bank], 0)[0]
    base = count - len(order)
    return {k: base + i for i, k in enumerate(order)}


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


def script_gift(t, flag, mons, level, items, prefix, need_pokedex=True):
    a = Asm()
    a.op('LOCKALL'); a.op('FACEPLAYER')
    a.op('CHECKFLAG', flag); a.goto_if(EQ, 'done')
    if need_pokedex and not os.environ.get('PKTEST'):
        a.op('CHECKFLAG', FLAG_HAS_POKEDEX); a.goto_if(LT, 'notyet')
    a.op('GETPARTYCOUNT', VAR_RESULT); a.op('COMPAREVARTOVALUE', VAR_RESULT, 6 - len(mons)); a.goto_if(GT, 'full')
    a.msg(t[prefix + '_hello']); a.op('WAITBUTTON')
    for sp in mons:
        a.op('GIVEPOKEMON', SP[sp], level, 0, VAR_RESULT)
    for it, n in items:
        a.op('ADDITEM', IT[it], n, VAR_RESULT)
    a.op('SETFLAG', flag)
    a.say_end(t[prefix + '_got'])
    a.label('done'); a.say_end(t[prefix + '_done'])
    if need_pokedex:
        a.label('notyet'); a.say_end(t[prefix + '_notyet'])
    a.label('full'); a.say_end(t[prefix + '_full'])
    return a.finish()


def script_heal(t, key):
    a = Asm()
    a.op('LOCKALL'); a.op('FACEPLAYER')
    a.op('HEALPARTY')
    a.say_end(t[key])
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


def add_town_npcs(sc_narc, ev_narc, sc_id, ev_id, scripts, placements):
    """Append scripts and place corresponding NPC object events in a town."""
    data, first = add_scripts(sc_narc.files[sc_id], scripts)
    sc_narc.files[sc_id] = data
    ev = events.parse(ev_narc.files[ev_id])
    base = events.obj(ev['obj'][0])
    lid = max(events.obj(o)['lid'] for o in ev['obj']) + 1
    for k, (gfx, x, z, d) in enumerate(placements):
        o = dict(base)
        o.update(lid=lid + k, gfx=gfx, move=14 + d, ttype=0, flag=0, script=first + k, dir=d,
                 d0=0, d1=0, d2=0, rx=0, rz=0, x=x, z=z, y=0)
        ev['obj'].append(events.objbytes(o))
    ev_narc.files[ev_id] = events.build(ev)
    return first, len(scripts)


def patch(rom):
    I = IT
    # trainers
    write_trainer(rom, TR_BARAK, CLASS_SAILOR, [
        mon(9, SP['MACHOP'], iv=50), mon(10, SP['BUIZEL'], iv=50), mon(11, SP['STARAVIA'], iv=60)], ai=1)
    write_trainer(rom, TR_NOGA, CLASS_ACE_TRAINER_F, [
        mon(62, SP['LUCARIO'], I['LIFE_ORB'], 255), mon(62, SP['TOGEKISS'], I['LEFTOVERS'], 255),
        mon(63, SP['METAGROSS'], I['SITRUS_BERRY'], 255), mon(63, SP['TYRANITAR'], I['FOCUS_SASH'], 255),
        mon(64, SP['DRAGONITE'], I['CHOICE_SCARF'], 255), mon(66, SP['GARCHOMP'], I['SITRUS_BERRY'], 255)])
    write_trainer(rom, TR_ITAY, CLASS_COLLECTOR, [
        mon(12, SP['EEVEE'], iv=80), mon(13, SP['TOGEPI'], iv=80), mon(14, SP['BAGON'], I['SITRUS_BERRY'], 100)], ai=3)
    write_trainer(rom, TR_OMER, CLASS_BLACK_BELT, [
        mon(22, SP['MACHOKE'], iv=120), mon(24, SP['HERACROSS'], I['SITRUS_BERRY'], 140),
        mon(25, SP['LUCARIO'], I['LIFE_ORB'], 160)])
    write_trainer(rom, TR_YANIV, CLASS_PSYCHIC_M, [
        mon(36, SP['ALAKAZAM'], I['FOCUS_SASH'], 200), mon(37, SP['GENGAR'], I['CHOICE_SCARF'], 200),
        mon(38, SP['GARDEVOIR'], I['LEFTOVERS'], 200), mon(40, SP['METAGROSS'], I['LIFE_ORB'], 220)])

    sc_narc = ndspy.narc.NARC(rom.getFileByName('fielddata/script/scr_seq.narc'))
    ev_narc = ndspy.narc.NARC(rom.getFileByName('fielddata/eventdata/zone_event.narc'))

    t_tw = text_ids(rom, TWINLEAF_TEXT, TOWN_TEXTS[TWINLEAF_TEXT][0])
    first, n_tw = add_town_npcs(sc_narc, ev_narc, TWINLEAF_SCRIPTS, TWINLEAF_EVENTS, [
        script_gift(t_tw, F_GIFT, ('RIOLU', 'EEVEE', 'DRATINI'), 10,
                    (('MASTER_BALL', 1), ('RARE_CANDY', 10), ('EXP_SHARE', 1), ('LUCKY_EGG', 1), ('ULTRA_BALL', 20), ('MAX_REPEL', 5)), 'gift'),
        script_trainer(t_tw, F_BARAK, TR_BARAK, 'barak_hi', 'barak_win', 'barak_done', [('RARE_CANDY', 3), ('MAX_POTION', 3)]),
        script_trainer(t_tw, F_NOGA, TR_NOGA, 'noga_hi', 'noga_win', 'noga_done', [('MASTER_BALL', 1), ('NUGGET', 5)], ask=True, no='noga_no'),
        script_talk(t_tw, 'avner'),
    ], [
        (GFX_OLD_WOMAN, 120, 878, 2),
        (GFX_SAILOR, 112, 883, 3),
        (GFX_ACE_TRAINER_F, 118, 878, 3),
        (GFX_EXPERT_M, 108, 887, 1),
    ])

    t_sg = text_ids(rom, SANDGEM_TEXT, TOWN_TEXTS[SANDGEM_TEXT][0])
    _, n_sg = add_town_npcs(sc_narc, ev_narc, SANDGEM_SCRIPTS, SANDGEM_EVENTS, [
        script_gift(t_sg, F_DANI, ('BULBASAUR', 'CHARMANDER', 'SQUIRTLE'), 8,
                    (('ULTRA_BALL', 20), ('RARE_CANDY', 5)), 'dani'),
        script_heal(t_sg, 'michal_heal'),
        script_trainer(t_sg, F_ITAY, TR_ITAY, 'itay_hi', 'itay_win', 'itay_done', [('RARE_CANDY', 5), ('SITRUS_BERRY', 5)]),
    ], [
        (GFX_SCIENTIST_M, 180, 846, 1),
        (GFX_NURSE, 174, 856, 1),
        (GFX_COLLECTOR, 165, 845, 1),
    ])

    t_jb = text_ids(rom, JUBILIFE_TEXT, TOWN_TEXTS[JUBILIFE_TEXT][0])
    _, n_jb = add_town_npcs(sc_narc, ev_narc, JUBILIFE_SCRIPTS, JUBILIFE_EVENTS, [
        script_gift(t_jb, F_RONI, ('TREECKO', 'TORCHIC', 'MUDKIP'), 10,
                    (('LEFTOVERS', 1), ('CHOICE_SCARF', 1), ('ULTRA_BALL', 10)), 'roni', need_pokedex=False),
        script_trainer(t_jb, F_OMER, TR_OMER, 'omer_hi', 'omer_win', 'omer_done',
                       [('LIFE_ORB', 1), ('RARE_CANDY', 5), ('FULL_RESTORE', 5)], ask=True, no='omer_no'),
        script_trainer(t_jb, F_YANIV, TR_YANIV, 'yaniv_hi', 'yaniv_win', 'yaniv_done',
                       [('MASTER_BALL', 1), ('NUGGET', 5)], ask=True, no='yaniv_no'),
        script_heal(t_jb, 'tal_heal'),
    ], [
        (GFX_GENTLEMAN, 150, 757, 1),
        (GFX_BLACK_BELT, 166, 758, 1),
        (GFX_PSYCHIC, 158, 779, 1),
        (GFX_CLOWN, 175, 780, 2),
    ])

    rom.setFileByName('fielddata/script/scr_seq.narc', sc_narc.save())
    rom.setFileByName('fielddata/eventdata/zone_event.narc', ev_narc.save())
    return first, n_tw + n_sg + n_jb
