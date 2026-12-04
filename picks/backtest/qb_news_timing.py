"""Misses replay, pass 7: after a starting NFL quarterback's status changes, how long until the betting line moves?

Uses only what Sports HQ itself recorded: the hourly player snapshots in git (docs/data/players_nfl.json, from Nov 6 2026)
and the hourly market lines (docs/data/pick_line_history). Rule fixed before any result was read:
  starter  = projected for 12+ points this week in the snapshot before the change
  ruled out = his tag goes from none/Q to D, OUT, IR, PUP, SUSP or INACTIVE in the same NFL week, before kickoff
  back     = the reverse (D/OUT/... to none/Q)
  moved    = the market line changes by 1+ point toward the expected side
Read-only. Run: py -X utf8 picks/backtest/qb_news_timing.py"""
import datetime as dt
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILE = "docs/data/players_nfl.json"
DEAD = {"D", "OUT", "IR", "PUP", "SUSP", "INACTIVE", "NA"}
LEAGUES = ("Domo Arigato", "Guillotine")          # Sleeper leagues: projections rebuilt every run
MIN_PROJ, MOVE = 12.0, 1.0


def git(*a, **kw):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, check=True, **kw).stdout


def snapshots():
    """(commit time, {qb name: (team, tag, proj, week)}) oldest first."""
    log = git("log", "--reverse", "--format=%H %ct", "--", FILE).decode().split()
    pairs = list(zip(log[::2], log[1::2]))
    p = subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    for sha, ct in pairs:
        p.stdin.write(f"{sha}:{FILE}\n".encode())
        p.stdin.flush()
        head = p.stdout.readline().split()
        if len(head) < 3 or head[1] != b"blob":
            continue
        raw = p.stdout.read(int(head[2]) + 1)
        try:
            d = json.loads(raw)
        except ValueError:
            continue
        out = {}
        for lg in LEAGUES:
            L = (d.get("leagues") or {}).get(lg)
            if not L:
                continue
            for x in L["players"]:
                if x["pos"] == "QB" and x["name"] not in out:
                    out[x["name"]] = (x["team"], x["inj"], x["proj"] or 0.0, L["week"], x.get("kick"))
        yield int(ct), out
    p.stdin.close()


def events():
    last, best, ev = {}, {}, []
    for t, qbs in snapshots():
        for n, (team, tag, proj, week, kick) in qbs.items():
            old = last.get(n)
            if old and old[3] == week and old[0] == team and kick and t < dt.datetime.fromisoformat(kick).timestamp():
                was, now = old[1] in DEAD, tag in DEAD
                if now and not was and best.get((n, week), 0) >= MIN_PROJ:
                    ev.append((t, "out", n, team, week, old[1], tag, best[(n, week)], kick))
                elif was and not now and proj >= MIN_PROJ:
                    ev.append((t, "back", n, team, week, old[1], tag, proj, kick))
            best[(n, week)] = max(best.get((n, week), 0), proj)
            last[n] = (team, tag, proj, week, kick)
    return ev


def main():
    lines = {}
    for f in sorted((ROOT / "docs/data/pick_line_history").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf8"))
        for k, g in d["games"].items():
            if g.get("league") == "NFL":
                lines[(d["week"], k)] = g
    print(len(lines), "NFL games with line history;", sorted({k[1] for k in lines})[:6])
    for e in events():
        t = dt.datetime.fromtimestamp(e[0], dt.timezone.utc).strftime("%a %m-%d %H:%MZ")
        print(t, *e[1:])


if __name__ == "__main__":
    main()
