"""3-Ball BB dynasty value, fitted on real past seasons (replaces the rough age curve in shq/nba_trade.py only where
it tested better). Pure Python, no AI, no extra packages.

What it predicts: a player's value per game (Val, the Players page's number: this league's 8 categories as z-scores
against the top 170 players, shq/nba_values.py) in each of the next three seasons, from what is known today:
- this season's Val so far and how far into the season we are (early-season numbers are noisier, so they count less
  in November than in March), his minutes and the share of his team's games he has played;
- last season's Val and games (a rookie has none: that is a driver of its own);
- his age (a bent line: young players grow, the bend points at 23, 28 and 32 let it fade faster with age).
Plus the chance he plays a real season (PLAYED+ games) in each of those years (a logistic fit on age, value and games).

Dynasty value (players.json "dyn", what the Trade check adds up) = W_NOW x his value above waiver level now +
sum over the next three seasons of W[h] x chance he plays x his expected value above waiver level that season. The
expectation counts the spread of outcomes (a 20-year-old projected just below waiver level still has a real chance
to be above it), so prospects keep value without a hand-set bonus.

Fit and test (py -m shq.nba_dyn --fit, laptop only; reads .cache/nba_dyn/ from shq/nba_dyn_data.py): rows are every
player in the top POP by Val at three points of each season (Nov 30, Jan 31, season end), 2014-15 to 2025-26. Fit on
target seasons through 2021-22, tested on 2022-23 to 2024-25 (never seen in the fit) against today's age curve, ESPN's
preseason rank order and "same as this season". The model ships (state/nba_dyn_model.json "ship": true) only if it
beats the age curve on those unseen seasons; the shipped coefficients are then refit on every season. The cloud only
reads that file."""
import json
import math
import sys
import time
import traceback

from .common import CACHE, STATE, get_json, load_json, save_json

MODEL = STATE / "nba_dyn_model.json"
CATS = [(0, False), (1, False), (2, False), (3, False), (6, False), (17, False), (19, False), (20, False)]
N = 170                      # 3-Ball rosters: 10 teams x 17 spots, as players.json "n" says
POP = 300                    # players per snapshot that count (top 300 by Val so far)
MIN_GP = 5                   # games so far to count
PLAYED = 20                  # games for a season to count as played
H = (1, 2, 3)
W_NOW = 0.25                 # default weights: now, next season, the one after, the third
W = (0.35, 0.25, 0.15)
TRAIN_LAST, TEST = 2022, (2023, 2024, 2025)
RIDGE = 1.0
SEASON_GAMES = 82

FEATURES = ["v0", "v0s", "vp", "vps", "rookie", "age", "k23", "k28", "k32", "min", "gp0", "gpp"]
LABELS = {"v0": "this season", "v0s": "this season", "vp": "last season", "vps": "last season", "rookie": "rookie",
          "age": "age", "k23": "age", "k28": "age", "k32": "age", "min": "minutes", "gp0": "games played",
          "gpp": "games played", "v0a": "age", "vpa": "age"}
SURV = ["age", "k28", "k32", "v0", "vp", "gp0", "gpp", "rookie"]


# ---------- features ----------
def feats(v0, s, vp, gp0_share, gpp_share, minutes, age, spec="A"):
    """The model's inputs for one player. vp None = no last season (rookie): his current Val stands in."""
    rookie = 1.0 if vp is None else 0.0
    vp = v0 if vp is None else vp
    a = float(age)
    f = {"v0": v0, "v0s": v0 * s, "vp": vp, "vps": vp * s, "rookie": rookie, "age": a, "k23": max(a - 23, 0.0),
         "k28": max(a - 28, 0.0), "k32": max(a - 32, 0.0), "min": minutes, "gp0": gp0_share, "gpp": gpp_share}
    if spec == "B":
        f["v0a"] = v0 * (a - 27) / 5
        f["vpa"] = vp * (a - 27) / 5
    return f


def names(spec):
    return FEATURES + (["v0a", "vpa"] if spec == "B" else [])


# ---------- small linear algebra ----------
def solve(a, b):
    """Gaussian elimination with partial pivoting: x with a x = b."""
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        if abs(m[c][c]) < 1e-12:
            continue
        for r in range(n):
            if r != c and m[r][c]:
                k = m[r][c] / m[c][c]
                m[r] = [x - k * y for x, y in zip(m[r], m[c])]
    return [m[i][n] / m[i][i] if abs(m[i][i]) > 1e-12 else 0.0 for i in range(n)]


def standardize(xs):
    k = len(xs[0])
    mu = [sum(x[j] for x in xs) / len(xs) for j in range(k)]
    sd = [(sum((x[j] - mu[j]) ** 2 for x in xs) / len(xs)) ** 0.5 or 1.0 for j in range(k)]
    return mu, sd


def ridge(xs, ys, lam=RIDGE):
    """Linear fit with standardized inputs and a light ridge penalty: {"mu", "sd", "b0", "b"} (b on the raw scale)."""
    mu, sd = standardize(xs)
    z = [[(x[j] - mu[j]) / sd[j] for j in range(len(mu))] for x in xs]
    ym = sum(ys) / len(ys)
    k = len(mu)
    a = [[sum(r[i] * r[j] for r in z) + (lam if i == j else 0.0) for j in range(k)] for i in range(k)]
    b = [sum(r[i] * (y - ym) for r, y in zip(z, ys)) for i in range(k)]
    beta = solve(a, b)
    braw = [beta[j] / sd[j] for j in range(k)]
    return {"mu": mu, "sd": sd, "b0": ym - sum(braw[j] * mu[j] for j in range(k)), "b": braw}


def linear(m, x):
    return m["b0"] + sum(b * v for b, v in zip(m["b"], x))


def logistic(xs, ys, lam=1.0, iters=25):
    """Logistic fit by Newton steps on standardized inputs: same shape as ridge()."""
    mu, sd = standardize(xs)
    z = [[1.0] + [(x[j] - mu[j]) / sd[j] for j in range(len(mu))] for x in xs]
    k = len(z[0])
    beta = [0.0] * k
    for _ in range(iters):
        g = [0.0] * k
        hm = [[(lam if i == j and i else 0.0) for j in range(k)] for i in range(k)]
        for r, y in zip(z, ys):
            p = 1 / (1 + math.exp(-max(min(sum(a * b for a, b in zip(beta, r)), 30), -30)))
            w = p * (1 - p)
            for i in range(k):
                g[i] += (y - p) * r[i]
                for j in range(i, k):
                    hm[i][j] += w * r[i] * r[j]
        for i in range(k):
            g[i] -= lam * beta[i] if i else 0.0
            for j in range(i):
                hm[i][j] = hm[j][i]
        step = solve(hm, g)
        beta = [b + s for b, s in zip(beta, step)]
        if max(abs(s) for s in step) < 1e-6:
            break
    braw = [beta[j + 1] / sd[j] for j in range(len(mu))]
    return {"mu": mu, "sd": sd, "b0": beta[0] - sum(braw[j] * mu[j] for j in range(len(mu))), "b": braw}


def prob(m, x):
    t = linear(m, x)
    return 1 / (1 + math.exp(-max(min(t, 30), -30)))


def above_expect(mu, sigma, repl):
    """E[max(X - repl, 0)] for X ~ Normal(mu, sigma)."""
    if sigma <= 0:
        return max(mu - repl, 0.0)
    d = (mu - repl) / sigma
    pdf = math.exp(-d * d / 2) / math.sqrt(2 * math.pi)
    cdf = 0.5 * (1 + math.erf(d / math.sqrt(2)))
    return sigma * pdf + (mu - repl) * cdf


# ---------- ranking metrics ----------
def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(a, b):
    if len(a) < 3:
        return None
    ra, rb = ranks(a), ranks(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5
    return num / den if den else None


def mae(p, y):
    return sum(abs(a - b) for a, b in zip(p, y)) / len(y) if y else None


# ---------- the live use ----------
def model():
    return load_json(MODEL)


def season_share(gp_max, games=SEASON_GAMES):
    return min(max(gp_max / games, 0.0), 1.0)


def iso_fit(xs, ys):
    """Monotone (never rising) fit of y on rank x, by pooling adjacent violators: [[rank, value]] knots at each pooled
    block's mean rank."""
    pts = sorted(zip(xs, ys))
    blocks = []                                   # [sum x, sum y, n]
    for x, y in pts:
        blocks.append([x, y, 1])
        while len(blocks) > 1 and blocks[-2][1] / blocks[-2][2] < blocks[-1][1] / blocks[-1][2]:
            b = blocks.pop()
            for i in range(3):
                blocks[-1][i] += b[i]
    return [[round(sx / n, 2), round(sy / n, 4)] for sx, sy, n in blocks]


def iso_eval(knots, x):
    """The monotone fit at rank x: straight lines between knots, flat past the ends."""
    if x <= knots[0][0]:
        return knots[0][1]
    for (x0, y0), (x1, y1) in zip(knots, knots[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / ((x1 - x0) or 1)
    return knots[-1][1]


def blend_weight(mp, ev, ys):
    """The least-squares w in y = (1 - w) x model + w x ESPN, kept within 0..1."""
    num = sum((y - a) * (b - a) for a, b, y in zip(mp, ev, ys))
    den = sum((b - a) ** 2 for a, b in zip(mp, ev))
    return min(max(num / den, 0.0), 1.0) if den else 0.0


def predict(m, f, rank=None):
    """{"mu": [Val per horizon], "p": [chance he plays], "x": inputs, "espn": (rank, Val his rank usually gives, shift)
    or None} for one player's feature dict. With ESPN's rank and a shipped blend, next season's Val becomes
    (1 - w) x the model's + w x the Val that rank usually produces next season; the same shift moves the later seasons,
    so the model's age path is kept."""
    xs = [f[k] for k in m["features"]]
    sx = [f[k] for k in m["surv_features"]]
    mu = [linear(m["val"][str(h)], xs) for h in H]
    p = [prob(m["surv"][str(h)], sx) if m["surv"].get(str(h)) else 1.0 for h in H]
    bl, esp = m.get("espn_blend") or {}, None
    if rank and bl.get("ship") and bl.get("iso"):
        ev = iso_eval(bl["iso"], rank)
        shift = bl["w"] * (ev - mu[0])
        mu = [x + shift for x in mu]
        esp = (rank, ev, shift)
    return {"mu": mu, "p": p, "x": xs, "espn": esp}


def dyn_value(m, f, above_now, repl, w_now=W_NOW, w=W, rank=None):
    pr = predict(m, f, rank)
    e = [p * above_expect(mu, m["sigma"][str(h)], repl) for h, mu, p in zip(H, pr["mu"], pr["p"])]
    return w_now * above_now + sum(a * b for a, b in zip(w, e)), e, pr


def drivers(m, f, top=3):
    """The biggest pushes on his next-season value versus an average player in the fit, grouped by plain label:
    [(label, push)] largest first."""
    vm = m["val"]["1"]
    pushes = {}
    for name, b, mu in zip(m["features"], vm["b"], vm["mu"]):
        lab = LABELS.get(name, name)
        pushes[lab] = pushes.get(lab, 0.0) + b * (f[name] - mu)
    return sorted(pushes.items(), key=lambda kv: -abs(kv[1]))[:top]


def why_text(m, f, pr, age):
    parts = [f"{lab} {'+' if v >= 0 else ''}{v:.1f}" for lab, v in drivers(m, f)]
    mu = " → ".join(f"{x:+.1f}" for x in pr["mu"])
    play = round(100 * pr["p"][0])
    esp = ""
    if pr.get("espn"):
        rk, ev, shift = pr["espn"]
        esp = (f" ESPN's preseason rank #{rk} usually means {ev:+.1f} next season, which moves the model's line "
               f"{'+' if shift >= 0 else ''}{shift:.1f}.")
    return (f"Next 3 seasons' Val {mu}; plays next season {play}%. Biggest pushes vs an average player: "
            f"{', '.join(parts)}.{esp}")


RANK_FILE, RANK_MAX_AGE = CACHE / "nba_espn_ranks.json", 24 * 3600


def fetch_ranks():
    """{espn id: ESPN's ROTO draft rank} for this season, from the public 3-Ball league feed (the same order as ESPN's
    league-defaults list, checked Nov 30, 2026); cached a day; {} when ESPN can't be read."""
    from . import espn_fantasy as ef
    from .radar import SOURCE
    hit = load_json(RANK_FILE)
    if hit and time.time() - hit["t"] < RANK_MAX_AGE and hit.get("season") == SOURCE["season"]:
        return hit["ranks"]
    filt = {"players": {"limit": 400, "sortDraftRanks": {"sortPriority": 100, "sortAsc": True, "value": "ROTO"}}}
    try:
        raw = get_json(ef._url("nba", SOURCE["season"], SOURCE["league_id"]), {"view": "kona_player_info"},
                       headers={"X-Fantasy-Filter": json.dumps(filt)})
    except Exception:
        traceback.print_exc()
        return (hit or {}).get("ranks") or {}
    out = {}
    for e in raw.get("players") or []:
        p = e.get("player") or {}
        rk = ((p.get("draftRanksByRankType") or {}).get("ROTO") or {}).get("rank")
        if rk and p.get("id"):
            out[str(p["id"])] = int(rk)
    if out:
        CACHE.mkdir(exist_ok=True)
        save_json(RANK_FILE, {"t": time.time(), "season": SOURCE["season"], "ranks": out})
    return out or (hit or {}).get("ranks") or {}


PREV_FILE, PREV_MAX_AGE = CACHE / "nba_prev_season.json", 7 * 24 * 3600     # last season doesn't change


def fetch_prev():
    """{espn id: {"line": per-game stats, "gp": games}} for last season, from ESPN's public 3-Ball player pool (the same
    read shq/radar.py makes, asking for last season's averages instead); cached a week; {} when ESPN can't be read."""
    from . import espn_fantasy as ef
    from .radar import KEEP, SOURCE
    hit = load_json(PREV_FILE)
    if hit and time.time() - hit["t"] < PREV_MAX_AGE and hit.get("season") == SOURCE["season"]:
        return hit["players"]
    prev_id = f"00{SOURCE['season'] - 1}"
    filt = {"players": {"filterStatus": {"value": ["FREEAGENT", "WAIVERS", "ONTEAM"]}, "limit": 1000,
                        "sortPercOwned": {"sortPriority": 1, "sortAsc": False},
                        "filterStatsForTopScoringPeriodIds": {"value": 1, "additionalValue": [prev_id]}}}
    try:
        raw = get_json(ef._url("nba", SOURCE["season"], SOURCE["league_id"]), {"view": "kona_player_info"},
                       headers={"X-Fantasy-Filter": json.dumps(filt)})
    except Exception:
        traceback.print_exc()
        return (hit or {}).get("players") or {}
    out = {}
    for e in raw.get("players") or []:
        p = e["player"]
        avg = next((s.get("averageStats") for s in p.get("stats") or [] if s.get("id") == prev_id), None) or {}
        if avg.get("40"):
            out[str(p["id"])] = {"line": {k: round(v, 3) for k, v in avg.items() if k in KEEP and v},
                                 "gp": int(avg.get("42") or 0)}
    if out:
        CACHE.mkdir(exist_ok=True)
        save_json(PREV_FILE, {"t": time.time(), "season": SOURCE["season"], "players": out})
    return out or (hit or {}).get("players") or {}


def prev_values(prev, n):
    """{espn id: (last season's Val, games)} on that season's own z scale; {} when there is too little."""
    from .nba_values import value_pool
    lines = {pid: d["line"] for pid, d in prev.items() if d.get("gp")}
    if len(lines) < n + 1:
        return {}
    vals, _ = value_pool(lines, CATS, n)
    return {pid: (v, prev[pid]["gp"]) for pid, (v, _) in vals.items()}


def annotate(block, prev=None, m=None, ranks=None):
    """Put "dyn", "dh" (expected value above waiver level, next 3 seasons) and "why" on each player in a 3-Ball values
    block, when the shipped model exists. prev: fetch_prev()'s shape, ranks: fetch_ranks()'s (each read here when
    None). A player ESPN doesn't rank gets the model alone. Returns True when it did (the age curve's numbers stay
    otherwise)."""
    m = m or model()
    if not m or not m.get("ship") or not block:
        return False
    from .nba_swaps import dead
    n = block.get("n") or N
    prev = prev_values(fetch_prev() if prev is None else prev, n)
    if ranks is None:
        ranks = fetch_ranks() if (m.get("espn_blend") or {}).get("ship") else {}
    gp_max = max([p.get("gp") or 0 for p in block["players"]] + [1])
    s = season_share(gp_max)
    prev_max = max([g for _, g in prev.values()] + [1])
    repl = block["repl"]
    for p in block["players"]:
        if p.get("age") is None:
            continue                                   # no age: the age curve's number stays (it adds nothing for him)
        if dead(p):
            p["dyn"], p["dh"], p["why"] = 0.0, [0.0, 0.0, 0.0], "No NBA team: counts 0."
            continue
        vp, gpp = prev.get(p["id"], (None, 0))
        f = feats(p["v"], s, vp, (p.get("gp") or 0) / gp_max, gpp / prev_max, p.get("min") or 0.0, math.floor(p["age"]),
                  m.get("spec", "A"))
        d, e, pr = dyn_value(m, f, max(p["v"] - repl, 0.0), repl, rank=ranks.get(p["id"]))
        p["dyn"], p["dh"] = round(d, 2), [round(x, 2) for x in e]
        p["why"] = why_text(m, f, pr, p["age"])
    t = block.setdefault("trade", {})
    bl = m.get("espn_blend") or {}
    t["dynmodel"] = {"w_now": W_NOW, "w": list(W), "test": m.get("test"), "drivers": m.get("top_drivers"),
                     "fit": m.get("fit_note"),
                     **({"espn": {k: bl.get(k) for k in ("ship", "w", "test", "drivers", "note")}} if bl else {})}
    return True


# ---------- fitting (laptop) ----------
def season_vals(stats, n=N):
    """{nba id: Val} for one read, and waiver level (the n+1-th best)."""
    from .nba_values import value_pool
    lines = {pid: d["line"] for pid, d in stats.items() if d["gp"] > 0 and d["line"].get("40")}
    if len(lines) <= n:
        return {}, 0.0
    vals, _ = value_pool(lines, CATS, n)
    out = {pid: v for pid, (v, _) in vals.items()}
    return out, sorted(out.values(), reverse=True)[n]


def build_rows(spec="A"):
    """Every (season, read, player) row with features, targets and the baselines' inputs."""
    from . import nba_dyn_data as dd
    full, fv, frepl = {}, {}, {}
    for y in range(dd.FIRST, dd.LAST + 1):
        full[y] = dd.load_stats(y, "full")
        fv[y], frepl[y] = season_vals(full[y]) if full[y] else ({}, 0.0)
    espn = {}
    for y in range(dd.FIRST, dd.LAST + 1):
        by_name = {}
        for r in dd.load_espn(y):
            by_name.setdefault(dd.norm_name(r["name"]), r["rank"])
        espn[y] = by_name
    rows = []
    for t in range(dd.FIRST + 1, dd.LAST + 1):
        if not full.get(t):
            continue
        gp_full = max(d["gp"] for d in full[t].values())
        prev_max = max([d["gp"] for d in full.get(t - 1, {}).values()] + [1])
        for snap in dd.SNAPS:
            cur = full[t] if snap == "full" else dd.load_stats(t, snap)
            if not cur:
                continue
            vals, repl = (fv[t], frepl[t]) if snap == "full" else season_vals(cur)
            gp_max = max(d["gp"] for d in cur.values())
            s = gp_max / gp_full
            top = [pid for pid in sorted(vals, key=lambda i: -vals[i]) if cur[pid]["gp"] >= MIN_GP][:POP]
            for pid in top:
                d = cur[pid]
                vp = fv.get(t - 1, {}).get(pid)
                gpp = full.get(t - 1, {}).get(pid, {}).get("gp", 0)
                f = feats(vals[pid], s, vp, d["gp"] / gp_max, gpp / prev_max, d["line"]["40"], d["age"], spec)
                tg = {}
                for h in H:
                    y = t + h
                    if y not in full or not full[y]:
                        continue
                    nxt = full[y].get(pid)
                    played = bool(nxt and nxt["gp"] >= PLAYED and pid in fv[y])
                    tg[h] = {"y": y, "played": played, "val": fv[y][pid] if played else None, "repl": frepl[y]}
                rows.append({"t": t, "snap": snap, "id": pid, "name": d["name"], "age": d["age"], "v0": vals[pid],
                             "repl": repl, "f": f, "tg": tg, "espn": espn.get(t + 1, {}).get(dd.norm_name(d["name"])),
                             "espn_t": espn.get(t, {}).get(dd.norm_name(d["name"]))})
    return rows


def fit(rows, spec, train, surv=True):
    """{"val": {h: ridge}, "surv": {h: logistic}, "sigma": {h}} fitted on the rows `train(row, h)` accepts."""
    fn = names(spec)
    out = {"features": fn, "surv_features": SURV, "spec": spec, "val": {}, "surv": {}, "sigma": {}}
    for h in H:
        rs = [r for r in rows if h in r["tg"] and train(r, h)]
        pl = [r for r in rs if r["tg"][h]["played"]]
        xs = [[r["f"][k] for k in fn] for r in pl]
        ys = [r["tg"][h]["val"] for r in pl]
        vm = ridge(xs, ys)
        res = [y - linear(vm, x) for x, y in zip(xs, ys)]
        out["val"][str(h)] = vm
        out["sigma"][str(h)] = (sum(e * e for e in res) / len(res)) ** 0.5
        out["surv"][str(h)] = None if not surv else logistic([[r["f"][k] for k in SURV] for r in rs], [1.0 if r["tg"][h]["played"] else 0.0 for r in rs])
        out.setdefault("n_rows", {})[str(h)] = len(rs)
    return out


def curve(r):
    from .nba_trade import AGE_MULT, OLD_MULT, PROSPECT_AGE, PROSPECT_STEP
    age = r["age"]
    mult = next((m for top, m in AGE_MULT if age < top + 1), OLD_MULT)
    return max(r["v0"] - r["repl"], 0.0) * mult + PROSPECT_STEP * max(0.0, PROSPECT_AGE - age)


def future_target(r, w=W):
    return sum(wi * (max(r["tg"][h]["val"] - r["tg"][h]["repl"], 0.0) if r["tg"][h]["played"] else 0.0)
               for h, wi in zip(H, w))


def evaluate(m, rows, snaps=("nov30", "jan31", "full")):
    """Unseen-season scores: next-season Val (players who played it) and the next-3-seasons dynasty target."""
    rs = [r for r in rows if r["snap"] in snaps]
    nxt = [r for r in rs if 1 in r["tg"] and r["tg"][1]["y"] in TEST and r["tg"][1]["played"]]
    pred = [predict(m, r["f"])["mu"][0] for r in nxt]
    y = [r["tg"][1]["val"] for r in nxt]
    cur = [r["v0"] for r in nxt]
    cv = [curve(r) for r in nxt]
    # the curve and ESPN's rank aren't on the Val scale: a straight line fitted on the training seasons puts them there
    trn = [r for r in rows if r["snap"] in snaps and 1 in r["tg"] and r["tg"][1]["y"] <= TRAIN_LAST and r["tg"][1]["played"]]
    cal = ridge([[curve(r)] for r in trn], [r["tg"][1]["val"] for r in trn], lam=0.0)
    out = {"n": len(nxt),
           "model": {"rho": spearman(pred, y), "mae": mae(pred, y)},
           "curve": {"rho": spearman(cv, y), "mae": mae([linear(cal, [c]) for c in cv], y)},
           "same": {"rho": spearman(cur, y), "mae": mae(cur, y)}}
    # ESPN's preseason ROTO rank for next season (from 2020 on): players he ranked; unranked rows left out of all three
    # ESPN only keeps preseason ranks from 2022-23 on, so there is no training season to put them on the Val scale:
    # rank match only
    ranked = [(r, p) for r, p in zip(nxt, pred) if r["espn"]]
    if ranked:
        ye = [r["tg"][1]["val"] for r, _ in ranked]
        out["espn"] = {"n": len(ranked), "rho": spearman([-r["espn"] for r, _ in ranked], ye),
                       "model_rho": spearman([p for _, p in ranked], ye), "model_mae": mae([p for _, p in ranked], ye),
                       "curve_rho": spearman([curve(r) for r, _ in ranked], ye),
                       "same_rho": spearman([r["v0"] for r, _ in ranked], ye)}
    # dynasty target: rows whose next three seasons are all in the unseen window
    dyn_rows = [r for r in rs if all(h in r["tg"] for h in H) and all(r["tg"][h]["y"] in TEST for h in H)]
    if dyn_rows:
        yt = [future_target(r) for r in dyn_rows]
        md = [dyn_value(m, r["f"], 0.0, r["repl"], w_now=0.0)[0] for r in dyn_rows]
        out["dyn3"] = {"n": len(dyn_rows), "model": spearman(md, yt), "curve": spearman([curve(r) for r in dyn_rows], yt),
                       "same": spearman([max(r["v0"] - r["repl"], 0.0) for r in dyn_rows], yt),
                       "model_mae": mae(md, yt)}
    return out


def cv_score(rows, spec):
    """Leave-one-target-season-out on the training seasons: mean next-season Spearman (choosing the spec without
    touching the test seasons)."""
    seasons = sorted({r["tg"][1]["y"] for r in rows if 1 in r["tg"] and r["tg"][1]["y"] <= TRAIN_LAST})
    scores = []
    for hold in seasons:
        m = fit(rows, spec, lambda r, h, hold=hold: r["tg"][h]["y"] <= TRAIN_LAST and r["tg"][h]["y"] != hold, surv=False)
        te = [r for r in rows if 1 in r["tg"] and r["tg"][1]["y"] == hold and r["tg"][1]["played"]]
        scores.append(spearman([predict(m, r["f"])["mu"][0] for r in te], [r["tg"][1]["val"] for r in te]))
    return sum(scores) / len(scores)


def top_drivers(m, rows):
    """How much each plain-label driver moves next-season predictions across real players: the spread (standard
    deviation) of its grouped push over the rows, as a share of all drivers' spreads. [(label, share %)]. Grouping
    first keeps the bent age line's pieces, which partly cancel, from looking bigger than age really is."""
    vm = m["val"]["1"]
    pushes = {}
    for r in rows:
        g = {}
        for name, b, mu in zip(m["features"], vm["b"], vm["mu"]):
            lab = LABELS.get(name, name)
            g[lab] = g.get(lab, 0.0) + b * (r["f"][name] - mu)
        for lab, v in g.items():
            pushes.setdefault(lab, []).append(v)
    size = {}
    for lab, vs in pushes.items():
        mean = sum(vs) / len(vs)
        size[lab] = (sum((v - mean) ** 2 for v in vs) / len(vs)) ** 0.5
    tot = sum(size.values()) or 1
    return [[k, round(100 * v / tot)] for k, v in sorted(size.items(), key=lambda kv: -kv[1])]


def r3(x):
    if isinstance(x, float):
        return round(x, 3)
    if isinstance(x, dict):
        return {k: r3(v) for k, v in x.items()}
    if isinstance(x, list):
        return [r3(v) for v in x]
    return x


BLEND_SEASONS = (2023, 2024, 2025)   # seasons ESPN keeps ranks for whose next season is known (2022-23 to 2024-25)


def blend_eval(m, rows, key="espn_t", by="t", seasons=BLEND_SEASONS):
    """Leave-one-season-out test of blending ESPN's rank into the model's next-season Val.

    key "espn_t": ESPN's rank for the season being read (what is known on that day; the live use).
    key "espn": ESPN's rank for the target season itself (only known once ESPN publishes next season's ranks).
    For each held-out season: the monotone rank -> next-season Val fit and the blend weight come from the other
    seasons only; the model is the one fitted on seasons through 2021-22, so every scored reading is unseen.
    Scores: rank match and error on the held-out readings, for the blend, the model alone, ESPN's rank alone (as the
    Val its rank usually gives) and the age curve, all on the same readings."""
    season_of = (lambda r: r["t"]) if by == "t" else (lambda r: r["tg"][1]["y"])
    rs = [r for r in rows if 1 in r["tg"] and r["tg"][1]["played"] and r.get(key) and season_of(r) in seasons]
    mp = {id(r): predict(m, r["f"])["mu"][0] for r in rs}
    pred, alone, ws, per = {}, {}, [], {}
    for s in seasons:
        tr = [r for r in rs if season_of(r) != s]
        te = [r for r in rs if season_of(r) == s]
        if not tr or not te:
            continue
        iso = iso_fit([r[key] for r in tr], [r["tg"][1]["val"] for r in tr])
        w = blend_weight([mp[id(r)] for r in tr], [iso_eval(iso, r[key]) for r in tr], [r["tg"][1]["val"] for r in tr])
        ws.append(w)
        for r in te:
            ev = iso_eval(iso, r[key])
            alone[id(r)], pred[id(r)] = ev, (1 - w) * mp[id(r)] + w * ev
        yt = [r["tg"][1]["val"] for r in te]
        per[str(s)] = {"n": len(te), "w": w, "blend": spearman([pred[id(r)] for r in te], yt),
                       "model": spearman([mp[id(r)] for r in te], yt), "espn": spearman([-r[key] for r in te], yt)}
    sc = [r for r in rs if id(r) in pred]

    def score(get, snaps=("nov30", "jan31", "full")):
        sub = [r for r in sc if r["snap"] in snaps]
        y = [r["tg"][1]["val"] for r in sub]
        p = [get(r) for r in sub]
        return {"rho": spearman(p, y), "mae": mae(p, y)}
    out = {"n": len(sc), "w_folds": ws, "w": sum(ws) / len(ws) if ws else 0.0, "per_season": per}
    for snaps, name in ((("nov30", "jan31", "full"), "all"), (("nov30",), "nov30")):
        out[name] = {"blend": score(lambda r: pred[id(r)], snaps), "model": score(lambda r: mp[id(r)], snaps),
                     "espn": {**score(lambda r: alone[id(r)], snaps), "rho": score(lambda r: -r[key], snaps)["rho"]},
                     "curve": {"rho": score(curve, snaps)["rho"]}, "same": score(lambda r: r["v0"], snaps)}
    return out


def blend_drivers(m, rows, w, iso, key="espn_t"):
    """top_drivers() with ESPN's rank as one more driver, over the readings ESPN ranks: the model's pushes count
    (1 - w), ESPN's push is w x (the Val his rank usually gives - the average)."""
    rs = [r for r in rows if r.get(key) and r["t"] in BLEND_SEASONS]
    vm = m["val"]["1"]
    evs = [iso_eval(iso, r[key]) for r in rs]
    mean_ev = sum(evs) / len(evs)
    pushes = {}
    for r, ev in zip(rs, evs):
        g = {}
        for name, b, mu in zip(m["features"], vm["b"], vm["mu"]):
            lab = LABELS.get(name, name)
            g[lab] = g.get(lab, 0.0) + (1 - w) * b * (r["f"][name] - mu)
        g["ESPN's rank"] = w * (ev - mean_ev)
        for lab, v in g.items():
            pushes.setdefault(lab, []).append(v)
    size = {}
    for lab, vs in pushes.items():
        mean = sum(vs) / len(vs)
        size[lab] = (sum((v - mean) ** 2 for v in vs) / len(vs)) ** 0.5
    tot = sum(size.values()) or 1
    return [[k, round(100 * v / tot)] for k, v in sorted(size.items(), key=lambda kv: -kv[1])]


def blend(m_test, final, rows):
    """Test the ESPN blend and, when it earns it, attach it to the shipped model ("espn_blend")."""
    live = blend_eval(m_test, rows)                                       # ESPN's rank for the season being read
    target = blend_eval(m_test, rows, key="espn", by="target", seasons=TEST)  # ESPN's rank for the target season
    a = live["all"]
    beats_espn = a["blend"]["rho"] > a["espn"]["rho"] and a["blend"]["mae"] < a["espn"]["mae"]
    beats_model = a["blend"]["rho"] > a["model"]["rho"] and a["blend"]["mae"] < a["model"]["mae"]
    ship = beats_espn or beats_model
    rs = [r for r in rows if 1 in r["tg"] and r["tg"][1]["played"] and r.get("espn_t") and r["t"] in BLEND_SEASONS]
    iso = iso_fit([r["espn_t"] for r in rs], [r["tg"][1]["val"] for r in rs])
    note = ("beats ESPN's rank alone and the model alone" if beats_espn else
            "beats the model alone but not ESPN's rank alone" if beats_model else "beats neither: not used")
    print("ESPN blend (live):", note, json.dumps(r3({k: live[k] for k in ("w", "all", "nov30")})))
    print("ESPN blend (target-season rank):", json.dumps(r3({k: target[k] for k in ("w", "all")})))
    final["espn_blend"] = {"ship": ship, "w": round(live["w"], 3), "iso": iso, "note": note,
                           "test": r3({"live": live, "target": target}),
                           "drivers": blend_drivers(final, rows, live["w"], iso) if ship else None}
    return final


def main():
    specs = {}
    rows_by = {}
    for spec in ("A", "B"):
        rows_by[spec] = build_rows(spec)
        specs[spec] = cv_score(rows_by[spec], spec)
        print(f"spec {spec}: rows {len(rows_by[spec])}, training CV next-season Spearman {specs[spec]:.3f}")
    spec = max(specs, key=specs.get)
    rows = rows_by[spec]
    m = fit(rows, spec, lambda r, h: r["tg"][h]["y"] <= TRAIN_LAST)
    test = {"all": evaluate(m, rows), "nov30": evaluate(m, rows, ("nov30",))}
    print(json.dumps(r3(test), indent=1))
    a, n30 = test["all"], test["nov30"]
    beats = (a["model"]["rho"] > a["curve"]["rho"] and a["model"]["mae"] < a["curve"]["mae"]
             and n30["model"]["rho"] > n30["curve"]["rho"] and a.get("dyn3", {}).get("model", 0) > a.get("dyn3", {}).get("curve", 1))
    final = fit(rows, spec, lambda r, h: True)        # shipped numbers: every season
    final.update({"ship": bool(beats), "test": r3(test), "cv": r3(specs), "top_drivers": top_drivers(final, rows),
                  "sigma": {k: round(v, 3) for k, v in final["sigma"].items()},
                  "fit_note": "Fitted on 2014-15 to 2025-26 (stats.nba.com per-game lines, three reads a season); "
                              "tested on 2022-23 to 2024-25 with a fit on seasons through 2021-22 only."})
    for part in ("val", "surv"):
        for h, mm in final[part].items():
            final[part][h] = {k: (round(v, 6) if isinstance(v, float) else [round(x, 6) for x in v]) for k, v in mm.items()}
    blend(m, final, rows)
    MODEL.write_text(json.dumps(final, indent=1) + "\n", encoding="utf-8")
    print("ship" if beats else "NOT shipped: the age curve stays", "->", MODEL.name)


if __name__ == "__main__":
    if sys.argv[1:] == ["--fit"]:
        main()
