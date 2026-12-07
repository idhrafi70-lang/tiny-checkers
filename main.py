"""Dev engine v2: faster gen/eval, PVS + killers + history.
Bit i = rank*8+file. Side to move always moves 'up' (flip each ply).
State: (um, uk, tm, tk)."""
import json, os, sys, http.client, urllib.parse

FILES = "abcdefgh"
MASK64 = (1 << 64) - 1
FILE_A = 0x0101010101010101
FILE_H = 0x8080808080808080
CENTER = 0x1818181818181818          # files d,e
CENTER4 = 0x3C3C3C3C0000              # files c-f, ranks 3-6 (0-based 2-5)
RANKW = [0, 2, 8, 18, 32, 50, 72, 98]  # 2*r*r advancement


def flip(x):
    x = ((x & 0xFFFFFFFF) << 32) | (x >> 32)
    x = ((x & 0x0000FFFF0000FFFF) << 16) | ((x >> 16) & 0x0000FFFF0000FFFF)
    x = ((x & 0x00FF00FF00FF00FF) << 8) | ((x >> 8) & 0x00FF00FF00FF00FF)
    return x


def sq_name(s):
    return FILES[s & 7] + str((s >> 3) + 1)


def sq_of(name):
    return (ord(name[1]) - 49) * 8 + (ord(name[0]) - 97)


def parse_position(pos):
    fields = pos.split()
    bm = bk = wm = wk = 0
    for i, ch in enumerate(fields[0]):
        if ch == '.':
            continue
        rank = i // 4
        file = (i % 4) * 2 + (rank % 2)
        bit = 1 << (rank * 8 + file)
        if ch == 'b':
            bm |= bit
        elif ch == 'B':
            bk |= bit
        elif ch == 'w':
            wm |= bit
        elif ch == 'W':
            wk |= bit
    return bm, bk, wm, wk, fields[1] == 'b'


# ---------- move generation ----------
# A move is (taken, path, num, nuk, ntm, ntk); taken = captured value
# (man 1, king 3), path = tuple of squares (None when paths=False).
def gen_caps(um, uk, tm, tk, paths=True):
    out = []

    def jumps(men, kings, em, ek, s, is_king, path, taken):
        f = s & 7
        dirs = ((9, 0, 5), (7, 2, 7))
        if is_king:
            dirs += ((-9, 2, 7), (-7, 0, 5))
        found = False
        b = 1 << s
        occ = men | kings | em | ek
        for d, lo, hi in dirs:
            if not lo <= f <= hi:
                continue
            v = s + d
            l = s + 2 * d
            if l < 0 or l > 63:
                continue
            if ((em | ek) >> v) & 1 and not (occ >> l) & 1:
                found = True
                if (em >> v) & 1:
                    nem, nek, val = em & ~(1 << v), ek, 1
                else:
                    nem, nek, val = em, ek & ~(1 << v), 3
                nb = 1 << l
                if not is_king and l >= 56:
                    out.append((taken + val,
                                path + (l,) if paths else None,
                                men & ~b, kings | nb, nem, nek))
                elif is_king:
                    jumps(men & ~b, kings & ~b | nb, nem, nek, l, True,
                          path + (l,) if paths else path, taken + val)
                else:
                    jumps(men & ~b | nb, kings, nem, nek, l, False,
                          path + (l,) if paths else path, taken + val)
        if not found and len(path) > 1:
            out.append((taken, path if paths else None, men, kings, em, ek))

    pieces = um | uk
    while pieces:
        b = pieces & -pieces
        s = b.bit_length() - 1
        pieces ^= b
        jumps(um, uk, tm, tk, s, bool(uk & b), (s,), 0)
    return out


def gen_steps(um, uk, tm, tk):
    """Quiet moves via bitboard shifts. Each: (0, path, num, nuk, ntm, ntk)."""
    out = []
    empty = ~(um | uk | tm | tk) & MASK64
    # (pieces, shift, mask, is_king, delta) ; landing = (pieces & mask) << shift
    for pieces, shift, mask, is_king in (
            (um, 9, ~FILE_H & MASK64, False), (um, 7, ~FILE_A & MASK64, False),
            (uk, 9, ~FILE_H & MASK64, True), (uk, 7, ~FILE_A & MASK64, True),
            (uk, -9, ~FILE_A & MASK64, True), (uk, -7, ~FILE_H & MASK64, True)):
        land = (((pieces & mask) << shift) & empty) if shift > 0 else \
               (((pieces & mask) >> -shift) & empty)
        while land:
            b = land & -land
            t = b.bit_length() - 1
            land ^= b
            s = t - shift
            sb = 1 << s
            if is_king:
                out.append((0, (s, t), um, uk & ~sb | b, tm, tk))
            elif t >= 56:
                out.append((0, (s, t), um & ~sb, uk | b, tm, tk))
            else:
                out.append((0, (s, t), um & ~sb | b, uk, tm, tk))
    return out


def gen_moves(um, uk, tm, tk):
    caps = gen_caps(um, uk, tm, tk)
    return caps if caps else gen_steps(um, uk, tm, tk)


# ---------- evaluation ----------
import base64 as _b, zlib as _z
_BLOB = "eNp1k01rE1EUhp+mmZjmo000aatJjLVBsSgRQRAXlipY1y78Ay79EaU/w607wYUgbgU3BVEQxY9YPxtrrMUkmiaZJk2nvknnzkjE98Jl3nvPOfe855w5VKbLBuMMIRDAIojTes8O30gN37ejxInSsd4S4ysT/IuR/hYr02SLveFLHQS0nLEa21Q4YM6rVU5wjLrhk11tn2XpolblNGf4YfjoNrt8IOzxCleYY93wXF0qNkkbnp/jHuelyEWwIu1fmDE8e45lblAyfHxTKlf1hov4GtdZoNyd4CAJ7FBjcO+/n+AaF1jvBffrZ20xykfGvLpZXOain993i6eKlDfcznCcWbqGrxR5SJJLnv0CDlN0DO/u8oaslou1okp7kp+Gl1K8UoWPGD4TIaIXvH6sNnlGj5zhzoiiR329zy1eqD9xw58U+S1FjuF30zzQidf/R/O01D3bq0eGx7Q5aviveW0RRXARsWXfVqWMnhQhMpopFwWHl3xi0pvLoHI7JQ8X0w3KvPPn00nIN+3Hu39bWkvyMPPQUfSsJtJ7cKDF07ORVfxpv/4BW7y9P8t9vM5TU7d63vyg/6Pn66kf1lFOE2x+gj36y/Ov5KW34OdnEN1RFZuEeknZ5v7Kz9QJGlohe0q+ST9fz7858A+HU5rFWX39B4WWehHz+7t4trG0ebW6eOcmS9xiZfkPoPGhTA=="
_H = 8
_S1 = 0.003092675931810394
_SB1 = 0.001834058738130284
_S2 = 0.006549090381682388
_SB2 = 0.0004819872987082624
_raw = _z.decompress(_b.b64decode(_BLOB))
_W1 = [b - 256 if b > 127 else b for b in _raw[:128 * _H]]
_B1 = [b - 256 if b > 127 else b for b in _raw[128 * _H:128 * _H + _H]]
_W2 = [b - 256 if b > 127 else b for b in _raw[128 * _H + _H:128 * _H + 2 * _H]]
_B2 = _raw[128 * _H + 2 * _H]
_B2 = _B2 - 256 if _B2 > 127 else _B2
_B1S = [v * _SB1 for v in _B1]
_W2S = [v * _S2 for v in _W2]
_B2S = _B2 * _SB2
_DI = [-1] * 64
for _r in range(8):
    for _f in range(8):
        if (_r + _f) % 2 == 0:
            _DI[_r * 8 + _f] = _r * 4 + (_f - (_r % 2)) // 2


def evaluate(um, uk, tm, tk):
    mat = 100 * (um.bit_count() - tm.bit_count()) + 200 * (uk.bit_count() - tk.bit_count())
    h = [0] * _H
    for bits, base in ((um, 0), (uk, 1), (tm, 2), (tk, 3)):
        while bits:
            b = bits & -bits
            q = b.bit_length() - 1
            bits ^= b
            off = (_DI[q] * 4 + base) * _H
            for j in range(_H):
                h[j] += _W1[off + j]
    out = _B2S
    for j in range(_H):
        v = h[j] * _S1 + _B1S[j]
        if v > 0:
            out += v * _W2S[j]
    return mat + int(out * 300)


# ---------- search ----------
INF = 100000
MATE = 90000
NODES = [0]
LIMIT = [30000]
TT = {}
KILL = [[None, None] for _ in range(128)]
HIST = {}


class Abort(Exception):
    pass


def quiesce(um, uk, tm, tk, alpha, beta, ply):
    NODES[0] += 1
    if NODES[0] > LIMIT[0]:
        raise Abort
    stand = evaluate(um, uk, tm, tk)
    if stand >= beta:
        return beta
    if stand > alpha:
        alpha = stand
    if ply > 24 or not (um | uk):
        return alpha if (um | uk) else -MATE + ply
    caps = gen_caps(um, uk, tm, tk, paths=False)
    if not caps:
        if not gen_steps(um, uk, tm, tk):
            return -MATE + ply
        return alpha
    caps.sort(key=lambda mv: -mv[0])
    for taken, _, num, nuk, ntm, ntk in caps:
        sc = -quiesce(flip(ntm), flip(ntk), flip(num), flip(nuk),
                      -beta, -alpha, ply + 1)
        if sc >= beta:
            return beta
        if sc > alpha:
            alpha = sc
    return alpha


def search(um, uk, tm, tk, depth, alpha, beta, ply):
    NODES[0] += 1
    if NODES[0] > LIMIT[0]:
        raise Abort
    if not (um | uk):
        return -MATE + ply
    key = (um, uk, tm, tk)
    tt = TT.get(key)
    if tt is not None and tt[0] >= depth:
        val, flag, bmv = tt[1], tt[2], tt[3]
        if flag == 0:
            return val
        if flag == 1 and val >= beta:
            return val
        if flag == 2 and val <= alpha:
            return val
    if depth <= 0:
        return quiesce(um, uk, tm, tk, alpha, beta, ply)
    moves = gen_moves(um, uk, tm, tk)
    if not moves:
        return -MATE + ply
    # ordering: TT move, captures by value, killers, quiets by history
    ttmv = tt[3] if tt is not None else None
    kill = KILL[ply] if ply < 128 else (None, None)
    caps = [m for m in moves if m[0] > 0]
    quiets = [m for m in moves if m[0] == 0]
    caps.sort(key=lambda mv: -mv[0])
    quiets.sort(key=lambda mv: -HIST.get((mv[1][0], mv[1][-1]), 0))
    ordered = []
    if ttmv is not None:
        for m in moves:
            if m[1] == ttmv:
                ordered.append(m)
                break
    ordered += [m for m in caps if m not in ordered]
    ordered += [m for m in quiets
                if m[1] in kill and m not in ordered]
    ordered += [m for m in quiets if m not in ordered]
    best = -INF
    best_move = None
    a = alpha
    first = True
    for taken, path, num, nuk, ntm, ntk in ordered:
        if first:
            sc = -search(flip(ntm), flip(ntk), flip(num), flip(nuk),
                         depth - 1, -beta, -a, ply + 1)
            first = False
        else:
            # PVS null window
            sc = -search(flip(ntm), flip(ntk), flip(num), flip(nuk),
                         depth - 1, -a - 1, -a, ply + 1)
            if a < sc < beta:
                sc = -search(flip(ntm), flip(ntk), flip(num), flip(nuk),
                             depth - 1, -beta, -a, ply + 1)
        if sc > best:
            best = sc
            best_move = path
        if sc > a:
            a = sc
            if path is not None and taken == 0 and ply < 128:
                # quiet move improved alpha: history + killer
                HIST[(path[0], path[-1])] = \
                    HIST.get((path[0], path[-1]), 0) + depth * depth
                if path != kill[0]:
                    KILL[ply][1] = KILL[ply][0]
                    KILL[ply][0] = path
        if a >= beta:
            break
    flag = 1 if best >= beta else (2 if best <= alpha else 0)
    if len(TT) < 500000:
        TT[key] = (depth, best, flag, best_move)
    return best


LAST_SCORE = [0]


def best_move(um, uk, tm, tk, root_moves, budget, flipped=False):
    LIMIT[0] = budget
    cands = []
    for mv in root_moves:
        path = [sq_of(mv[i:i + 2]) for i in range(0, len(mv), 2)]
        if flipped:
            path = [s ^ 56 for s in path]
        cands.append((mv, tuple(path)))
    if len(cands) == 1:
        return cands[0][0]
    ours = gen_moves(um, uk, tm, tk)
    by_path = {mv[1]: mv for mv in ours}
    best_mv, best_sc = cands[0][0], -INF
    depth = 1
    NODES[0] = 0
    LIMIT[0] = budget
    while depth <= 30:
        try:
            cur_best, cur_sc = None, -INF
            for mv, path in cands:
                applied = by_path.get(path)
                if applied is None:
                    continue
                _, _, num, nuk, ntm, ntk = applied
                sc = -search(flip(ntm), flip(ntk), flip(num), flip(nuk),
                             depth - 1, -INF, INF, 1)
                if sc > cur_sc:
                    cur_sc, cur_best = sc, mv
            if cur_best is not None:
                best_mv, best_sc = cur_best, cur_sc
            depth += 1
        except Abort:
            break
    LAST_SCORE[0] = best_sc
    return best_mv


# ---------- env client ----------
def main():
    url = os.environ.get("MAKEFUN_ENV_URL")
    if not url:
        sys.exit("MAKEFUN_ENV_URL is not set")
    u = urllib.parse.urlparse(url)
    conn = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=30)

    def post(path, body):
        conn.request("POST", path, body=json.dumps(body),
                     headers={"content-type": "application/json"})
        res = conn.getresponse()
        data = res.read()
        if res.status >= 400:
            sys.exit(f"{path}: HTTP {res.status} {data.decode(errors='replace')}")
        return json.loads(data)

    budget = int(os.environ.get("CHECKERS_NODES", "30000"))
    while True:
        g = post("/game", {})
        if g["status"] == "done":
            break
        while g["status"] == "your_move":
            bm, bk, wm, wk, black_to_move = parse_position(g["position"])
            if black_to_move:
                um, uk, tm, tk = bm, bk, wm, wk
                flipped = False
            else:
                um, uk, tm, tk = flip(wm), flip(wk), flip(bm), flip(bk)
                flipped = True
            mv = best_move(um, uk, tm, tk, g["legal_moves"], budget, flipped)
            g = post("/move", {"game": g["game"], "move": mv})
        print(f"game {g['game']}: {g['outcome']} by {g['reason']} "
              f"({g.get('opponent_name')} {g.get('opponent_rating')})", file=sys.stderr)
    print(f"done: {g.get('wins')} won, {g.get('draws')} drawn, "
          f"{g.get('losses')} lost", file=sys.stderr)


if __name__ == "__main__":
    main()
