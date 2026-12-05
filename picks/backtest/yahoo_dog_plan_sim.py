"""Pass 11 (Dec 4 2026): in a winner-take-all pick'em group, does a planned set of underdogs beat all favorites?

Simulation only (no real money, no live card). Members are the group's own anonymous profile
(data/pool_profile.json): each takes the underdog at the group's rate for that spread, times their own lean.
Games win at the chance the spread implies. Michael's plan is the only thing that changes; every plan is scored on
the same games and the same member picks (common random numbers).

Plans:  K = how many underdogs a week. They are the games in the 'band' (spread lo..hi) with the smallest spreads.
        'late' plans play all favorites until he is `trigger` or more points behind the leader PER WEEK LEFT,
        then take K dogs.
Run: py picks/backtest/yahoo_dog_plan_sim.py
"""
import json
import sys
from math import erf, sqrt
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PROF = json.loads((ROOT / "data/pool_profile.json").read_text(encoding="utf-8"))
WEEKS, GAMES = 14, 25


def p_fav(s, sd):
    return 0.5 * (1 + np.vectorize(erf)(s / sd / sqrt(2)))


def world(n, seed, weeks=WEEKS, games=GAMES, sd=14.5, shuffle_lean=False):
    """Games and member scores, shared by every plan."""
    r = np.random.default_rng(seed)
    lean = np.array([o["lean"] for o in PROF["others"]])
    if shuffle_lean:                                    # a different group of the same kind
        lean = r.choice(lean, len(lean))
    s = r.choice(np.array(PROF["spreads"]), (n, weeks, games))
    s.sort(axis=2)                                      # smallest spread first, so the first K in a band are easy
    rate = np.zeros_like(s)
    for lo, hi, x in PROF["dog_rate_by_spread"]:
        rate[(s >= lo) & (s < hi)] = x
    fav_won = r.random(s.shape) < p_fav(s, sd)
    opp = np.zeros((n, weeks, len(lean)), np.int16)
    for j, l in enumerate(lean):
        dog = r.random(s.shape) < np.clip(rate * l, 0, 0.95)
        opp[:, :, j] = (dog != fav_won).sum(2)
    return s, fav_won, opp


def week_scores(s, fav_won, k, lo, hi):
    """His points each week taking the K smallest-spread dogs inside [lo, hi)."""
    inb = (s >= lo) & (s < hi)
    take = inb & (np.cumsum(inb, axis=2) <= k)
    return (take != fav_won).sum(2)


def p_first(me, opp):
    best = opp.max(1)
    ties = (opp == me[:, None]).sum(1)
    return float(np.where(me > best, 1.0, np.where(me == best, 1.0 / (1 + ties), 0.0)).mean())


def late_plan(fav_pts, dog_pts, opp, trigger, start=0):
    """All favorites, but a dog week whenever the gap to the leader is >= trigger x weeks left."""
    n, weeks = fav_pts.shape
    me = np.zeros(n)
    them = np.zeros((n, opp.shape[2]))
    used = np.zeros(n)
    for w in range(weeks):
        gap = them.max(1) - me
        go = (gap >= trigger * (weeks - w)) & (w >= start) & (gap > 0)
        me += np.where(go, dog_pts[:, w], fav_pts[:, w])
        used += go
        them += opp[:, w]
    return me, used.mean()


def season(n=20000, seed=1, **kw):
    s, fw, opp = world(n, seed, **kw)
    tot = opp.sum(1)
    fav = week_scores(s, fw, 0, 0, 99)
    out = {"all favorites": p_first(fav.sum(1), tot)}
    habit = opp.shape[2]
    out["(an even share of the group)"] = 1 / (habit + 1)
    for lo, hi in ((0, 3), (3, 7), (0, 7)):
        for k in (1, 2, 3, 5):
            out[f"{k} dogs a week, spread {lo}-{hi}"] = p_first(week_scores(s, fw, k, lo, hi).sum(1), tot)
    for lo, hi in ((0, 3), (3, 7), (0, 7)):
        for k in (3, 5):
            dog = week_scores(s, fw, k, lo, hi)
            for trig in (0.5, 1.0, 1.5):
                me, used = late_plan(fav, dog, opp, trig)
                out[f"only when behind {trig}+/week left: {k} dogs, spread {lo}-{hi} (used {used:.1f} weeks)"] = p_first(me, tot)
    return out


def from_gap(gap, weeks_left, n=20000, seed=5, games=GAMES, sd=14.5):
    """Standing `gap` behind the leader (others at their real Dec 1 spacing), what K is best from here?"""
    s, fw, opp = world(n, seed, weeks=weeks_left, games=games, sd=sd)
    pts = np.array([o["points"] for o in PROF["others"]], float)
    pts = pts - pts.max() + gap                         # leader is `gap` ahead of him (he is at 0)
    tot = opp.sum(1) + pts[None, :]
    out = {}
    for lo, hi in ((0, 3), (3, 7), (0, 7)):
        for k in (0, 1, 2, 3, 5, 8):
            if k == 0 and lo:
                continue
            key = "favorites" if k == 0 else f"{k} dogs {lo}-{hi}"
            out[key] = p_first(week_scores(s, fw, k, lo, hi).sum(1), tot)
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = season(seed=1)
    b = season(seed=2)                                  # fresh seasons: a plan picked on seed 1 is judged here
    print("FULL SEASON, chance of 1st (seed 1 | fresh seasons)")
    kb = {k.split(" (used")[0]: v for k, v in b.items()}
    for k, v in sorted(a.items(), key=lambda t: -t[1]):
        print(f"  {v:6.1%} | {kb[k.split(' (used')[0]]:6.1%}  {k}")
    print("\nFROM A GAP: best plan")
    for wl in (6, 4, 3, 2, 1):
        for gap in (2, 4, 6, 9, 12):
            o = from_gap(gap, wl)
            best = max(o, key=o.get)
            print(f"  {wl} weeks left, {gap:2d} back: favorites {o['favorites']:6.1%} | best {o[best]:6.1%} = {best}")
