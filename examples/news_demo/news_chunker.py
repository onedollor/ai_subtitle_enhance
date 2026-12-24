#!/usr/bin/env python3
"""News subtitle chunker v3: quote-aware clauses + jieba POS-aware line breaking."""
import jieba, jieba.posseg as pseg

OPEN = '《“（(【「『‘'
CLOSE = '》”）)】」』’'
PUNCT = '，。！？：；、'
STRIP_TRAIL = '，。、；：,.;:'
FRIENDLY = set('的是时后前中里上下被把让给对向和与就才都也又还却但而因为所以如果虽然可那这着了过地得来说看想问走')
PARTICLES = '的了着过地得吗呢吧啊'
CONTENT_PREFIX = ('n', 'v', 'a', 'i', 'j', 'l', 's', 'z', 'b', 'nr', 'ns', 'nt', 'nz', 'an', 'vn')
MAX_LEN = 14
MIN_SIDE = 5


def depths(chars):
    d = 0; out = []
    for c in chars:
        if c in OPEN:
            out.append(d); d += 1
        elif c in CLOSE:
            out.append(d); d = max(0, d - 1)
        else:
            out.append(d)
    return out


def split_clauses(chars):
    dep = depths([c['ch'] for c in chars])
    out = []; cur = []
    for c, dp in zip(chars, dep):
        cur.append(c)
        if c['ch'] in PUNCT and dp == 0:
            out.append(cur); cur = []
    if cur: out.append(cur)
    return out


def is_content(pos):
    return pos.startswith(CONTENT_PREFIX)


def split_long(seq, max_len=MAX_LEN):
    n = len(seq)
    if n <= max_len:
        return [seq]
    text = ''.join(c['ch'] for c in seq)
    dep = depths([c['ch'] for c in seq])
    toks = [(w, p) for w, p in pseg.lcut(text) if w]
    boundaries = []  # (cut_index, prev_token, prev_pos, next_token, next_pos)
    pos = 0
    for i, (w, p) in enumerate(toks):
        pos += len(w)
        if 0 < pos < n:
            nxt = toks[i+1] if i+1 < len(toks) else ('', '')
            boundaries.append((pos, w, p, nxt[0], nxt[1]))

    def allowed(cut):
        if cut < MIN_SIDE or cut > n - MIN_SIDE:
            return False
        if dep[cut] > 0:
            return False
        if seq[cut-1]['ch'].isascii() and seq[cut]['ch'].isascii():
            return False
        if seq[cut-1]['ch'] == '—' and seq[cut]['ch'] == '—':
            return False
        return True

    cand = [b for b in boundaries if allowed(b[0])]
    if not cand:
        cand = [(c, '', '', '', '') for c in range(MIN_SIDE, n-MIN_SIDE+1) if allowed(c)]
    if not cand:
        return [seq]
    mid = n / 2.0
    NOUN_PREFIX = ('n', 's', 'nr', 'ns', 'nt', 'nz')
    GOOD_END = set('是时后前中里上下了过来说看想问走')
    BAD_END = set('的地得和与及或就才都也又还却但而可着')
    def is_noun(pos):
        return pos.startswith(NOUN_PREFIX)
    def score(b):
        cut, w, p, nw, np_ = b
        d = abs(cut - mid)
        bonus = 0.0
        if w and w[-1] in GOOD_END:
            bonus -= 2.0
        if w and (w[-1] in BAD_END):
            bonus += 2.5
        if w and w in CLOSE:
            bonus -= 2.0
        if nw and nw[0] in PARTICLES:
            bonus += 3.5
        if w and w[-1] in '他她它我你' and nw and nw[0] in '又也还就才都却':
            bonus += 2.5
        if w and nw and is_noun(p) and is_noun(np_):
            bonus += 2.5
        if w in set('才就都也又还却但而') and nw in set('把被让给对向'):
            bonus += 3.0
        if p == 'r' and is_noun(np_):
            bonus += 1.5
        if nw and nw.startswith(('那段','这段','那种','这种','那个','这个','那次','这次','那位','这位','那样','这样')):
            bonus -= 1.5
        if nw and np_ in ('t', 'ns', 'nt', 'p'):
            bonus -= 1.0
        return (d + bonus, d, 0 if w and w[-1] in GOOD_END else 1)
    best = min(cand, key=score)
    cut = best[0]
    return split_long(seq[:cut], max_len) + split_long(seq[cut:], max_len)


def chunk_chars(chars, max_len=MAX_LEN):
    cues = []
    for cl in split_clauses(chars):
        for seq in split_long(cl, max_len):
            disp = seq
            while len(disp) > 1 and disp[-1]['ch'] in STRIP_TRAIL:
                disp = disp[:-1]
            if not disp: continue
            text = ''.join(c['ch'] for c in disp)
            if not text.strip(): continue
            cues.append({'text': text, 'chars': disp,
                         'start': disp[0]['start_ms']/1000.0,
                         'end': disp[-1]['end_ms']/1000.0})
    return cues
