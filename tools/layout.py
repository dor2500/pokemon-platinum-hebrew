"""Prepare English strings for translation and lay out Hebrew translations (wrap + RTL)."""
import re, unicodedata
from msg import TOKEN, S2C

# --- source preparation -----------------------------------------------------
def lines_of(s):
    return re.split(r'\\n|\\r|\\f', s)

def prepare(s):
    """English game string -> (mode, text for translator, meta)."""
    trail = ''
    m = re.search(r'((?:\\r|\{020[0-8](?:,\d+)*\})+)$', s)
    body = s
    if m and m.group(0) != s:
        trail = m.group(0); body = s[:m.start()]
    if '\\r' in body or '\\f' in body or ('\\r' in trail):
        mode = 'dialog'
        t = re.sub(r'\\n|\\f', ' ', body)
        t = t.replace('\\r', '<p>')
    elif '\\n' in body:
        ls = body.split('\\n')
        nonempty = [l for l in ls if l.strip()]
        flow = nonempty and max(len(l) for l in ls) >= 18 and \
            sum(len(l.split()) for l in nonempty) / len(nonempty) >= 2
        if flow:
            mode = 'flow'
            t = re.sub(r'(\\n){2,}', '<p>', body).replace('\\n', ' ')
        else:
            mode = 'hard'
            t = body.replace('\\n', '<br>')
    else:
        mode = 'line'; t = body
    t = re.sub(r'  +', ' ', t) if mode in ('dialog', 'flow') else t
    return mode, t, trail

# --- measuring ---------------------------------------------------------------
VAR_W = 48      # estimated px of a string variable
NUM_W = 24

def tok_width(tok, widths, extra):
    if tok.startswith('{'):
        m = re.match(r'\{([0-9A-F]{4})', tok)
        if not m:
            return 0
        c = int(m.group(1), 16)
        if c >> 8 == 0x01:
            return NUM_W if 0x0132 <= c <= 0x013F else VAR_W
        return 0
    code = extra.get(tok) or S2C.get(tok)
    if code is None:
        return 6
    return widths[code - 1]

def tokens(s):
    return [m.group(0) for m in TOKEN.finditer(s)]

def width(s, widths, extra):
    return sum(tok_width(t, widths, extra) for t in tokens(s))

def orig_max_width(s, widths, extra):
    return max(width(l, widths, extra) for l in lines_of(s))

# --- wrapping ----------------------------------------------------------------
def wrap(text, maxw, widths, extra):
    words = text.split(' ')
    lines, cur = [], ''
    for w in words:
        cand = (cur + ' ' + w) if cur else w
        if cur and width(cand, widths, extra) > maxw:
            lines.append(cur); cur = w
        else:
            cur = cand
    lines.append(cur)
    return lines

# --- bidi --------------------------------------------------------------------
MIRROR = {'(': ')', ')': '(', '[': ']', ']': '[', '<': '>', '>': '<',
          '“': '”', '”': '“', '‘': '’', '«': '»', '»': '«'}

def cls(tok):
    if tok.startswith('{'):
        m = re.match(r'\{([0-9A-F]{4})', tok)
        c = int(m.group(1), 16) if m else 0
        if 0x0132 <= c <= 0x013F:
            return 'L'          # numbers
        if c >> 8 == 0x01:
            return 'R'          # names (already stored visually)
        return 'N'
    if tok[0] in 'אבגדהוזחטיךכלםמןנסעףפץצקרשת':
        return 'R'
    if tok.isalnum() or tok in 'éÉ':
        return 'L'
    return 'N'

def visual(line):
    """logical RTL line -> left-to-right visual order string."""
    toks = tokens(line)
    # glue formatting tokens to the following token
    units = []
    pending = ''
    for t in toks:
        if cls(t) == 'N' and t.startswith('{') and not re.match(r'\{01', t):
            pending += t; continue
        units.append([pending + t, cls(t), t]); pending = ''
    if pending:
        units.append([pending, 'N', pending])
    # resolve LTR runs: L ... L with neutrals in between (no R inside)
    n = len(units)
    i = 0
    runs = []   # list of (isLTR, [units])
    while i < n:
        if units[i][1] == 'L':
            j = i
            k = i
            while k < n and units[k][1] != 'R':
                if units[k][1] == 'L':
                    j = k
                k += 1
            # numbers followed by % or similar keep with run
            runs.append((True, units[i:j + 1])); i = j + 1
        else:
            runs.append((False, [units[i]])); i += 1
    out = []
    for ltr, us in reversed(runs):
        if ltr:
            out += [u[0] for u in us]
        else:
            u = us[0]
            base = u[2]
            if base in MIRROR:
                out.append(u[0][:len(u[0]) - len(base)] + MIRROR[base])
            else:
                out.append(u[0])
    return ''.join(out)

# --- full layout -------------------------------------------------------------
def layout(en, mode, trail, he, widths, extra, boxw=None):
    """Return final game string (readable format) from Hebrew translation."""
    he = he.strip()
    he = re.sub(r'[ \t]+', ' ', he)
    maxw = max(orig_max_width(en, widths, extra), 40)
    if mode == 'line':
        return visual(he) + trail
    if mode == 'hard':
        return '\\n'.join(visual(l.strip()) for l in he.split('<br>')) + trail
    pages = [p.strip() for p in he.split('<p>')]
    if mode == 'flow':
        paras = []
        for p in pages:
            paras.append('\\n'.join(visual(l) for l in wrap(p, maxw, widths, extra)))
        return '\\n\\n'.join(paras) + trail
    # dialog: 2-line message box
    out = []
    for p in pages:
        if not p:
            out.append(''); continue
        bw = boxw or maxw
        ls = []
        for l in wrap(p, bw, widths, extra):
            v = visual(l)
            pad = bw - width(v, widths, extra)
            ls.append(('{0203,%d}' % pad if pad > 0 and boxw else '') + v)
        s = ls[0]
        for k, l in enumerate(ls[1:], start=1):
            s += ('\\n' if k == 1 else '\\f') + l
        out.append(s)
    res = '\\r'.join(out)
    # the original body ended with a page break inside the body? keep trail
    return res + trail
