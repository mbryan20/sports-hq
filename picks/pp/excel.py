"""Picks model in Excel (Michael, Nov 28: "I want models I can interact with"; later "I even asked for an excel
version earlier"). Fix plan Dec 1 item 5.5.

One workbook, rebuilt after every Tuesday grading (pp.grade calls write()), saved to Drive "For Michael":
  Settings  the levers: how much the card trusts our model vs the betting market, and the Yahoo CHANGE bar.
  Games     every graded Yahoo game: our model's chance, the market's chance, the blend (live Excel formula from
            Settings), the pick that blend makes, who won, whether that pick was right, and Michael's own pick.
  All games every FBS and NFL game logged since Dec 4 (pp.game_log), pool or not: both chances, who won, who was right.
  Summary   right picks per week at the Settings weight vs model-only, market-only and his own picks, plus a
            table of every weight from 0 to 1 so he can see which mix would have done best.
Data: data/model_log/2026-wNN.json (model + market chance per game, logged when the card was built) and
data/postmortem/2026-wNN.json (results and his entered picks). Public game data only; no rival names.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(r"G:\My Drive\Claude Home\For Michael\Picks model (Excel).xlsx")


def _team(pick, away=None, home=None):
    """The team in a pick ("UCF (dog)", "Texas Tech -3.5", "Ohio St"), spelled as in the game key when given."""
    p = re.sub(r"\(.*?\)", "", str(pick or ""))
    p = re.sub(r"\s*[+-]?\d+(\.\d+)?\s*$", "", p).strip()
    if away is None:
        return p
    key = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())
    for t in (away, home):
        if key(p) in (key(t), key(re.sub(r"\(.*?\)", "", t))):
            return t
    return p


def rows(root=ROOT):
    """[{week, key, away, home, model_team, model, market, winner, mine}] for every logged game with a result."""
    out = []
    for f in sorted((root / "data" / "model_log").glob("2026-w*.json")):
        wk = int(f.stem.split("w")[1])
        pm = root / "data" / "postmortem" / f"2026-w{wk:02d}.json"
        if not pm.exists():
            continue
        y = (json.loads(pm.read_text(encoding="utf-8")).get("pools") or {}).get("yahoo") or {}
        res = {p["key"]: p for p in (y.get("card") or {}).get("picks") or []}
        mine = {p["key"]: p.get("pick") for p in (y.get("entered") or {}).get("picks") or []}
        for r in json.loads(f.read_text(encoding="utf-8")):
            c = res.get(r["key"])
            if not c or c.get("result") not in (0, 1, 0.0, 1.0) or r.get("model") is None or r.get("market") is None:
                continue
            away, home = r["key"].split("@", 1)
            ct = _team(c.get("pick"), away, home)
            other = home if ct == away else away
            winner = ct if c["result"] == 1 else other
            out.append({"week": wk, "key": r["key"], "away": away, "home": home, "model_team": r["pick_team"],
                        "model": float(r["model"]), "market": float(r["market"]), "winner": winner,
                        "mine": _team(mine[r["key"]], away, home) if mine.get(r["key"]) else ""})
    return out


def all_games(wb, games):
    """The 'All games' tab: totals on top, one row per finished game (its own tab, so the Yahoo tabs stay as they are)."""
    from openpyxl.styles import Font, PatternFill
    s = wb.create_sheet("All games")
    n = len(games) + 6
    s["A1"] = "Every college and NFL game, pool or not (stats-only model vs the betting market)"
    s["A1"].font = Font(bold=True, size=14)
    s.append(["", "Games", "Model right", "Market right"])
    for lg in ("College", "NFL"):
        r = s.max_row + 1
        s.append([lg, f'=COUNTIF(A7:A{n},A{r})', f'=SUMIF(A7:A{n},A{r},I7:I{n})', f'=SUMIF(A7:A{n},A{r},J7:J{n})'])
    s.append([])
    s.append(["League", "Date", "Week", "Game", "Home team", "Our model: home wins", "Market: home wins", "Winner", "Model right?", "Market right?"])
    for c in (*s[2], *s[6]):
        c.font, c.fill = Font(bold=True), PatternFill("solid", fgColor="DDE7F5")
    for i, g in enumerate(games, start=7):
        s.append(["NFL" if g["league"] == "nfl" else "College", g["kick"][:10], g["week"], f'{g["away"]} @ {g["home"]}', g["home"],
                  g["model"], g["market"], g["home"] if g["home_won"] else g["away"],
                  f"=IF((F{i}>=0.5)=(H{i}=E{i}),1,0)", f"=IF((G{i}>=0.5)=(H{i}=E{i}),1,0)"])
        s[f"F{i}"].number_format = s[f"G{i}"].number_format = "0%"
    for c, w in zip("ABCDEFGHIJ", (10, 12, 9, 38, 22, 14, 14, 22, 12, 12)):
        s.column_dimensions[c].width = w
    s.freeze_panes = "A7"


def build(data, path, games=()):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.formatting.rule import FormulaRule
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    bold, head = Font(bold=True), PatternFill("solid", fgColor="DDE7F5")
    lever = PatternFill("solid", fgColor="FFF2CC")

    s = wb.active
    s.title = "Settings"
    s["A1"] = "Picks model: change the yellow cells, everything else recalculates"
    s["A1"].font = Font(bold=True, size=14)
    s["A3"], s["B3"] = "Trust in our model (0 = market only, 1 = our model only)", 0.5
    s["A4"], s["B4"] = "Yahoo CHANGE bar: card must give its team at least", 0.60
    s["A5"], s["B5"] = "...and beat the other side by at least (points of chance)", 0.10
    for c in ("B3", "B4", "B5"):
        s[c].fill = lever
    s["B3"].number_format = "0.00"
    s["B4"].number_format = s["B5"].number_format = "0%"
    dv = DataValidation(type="decimal", operator="between", formula1="0", formula2="1")
    s.add_data_validation(dv)
    dv.add("B3:B5")
    notes = ["How it works:",
             "Each game has our model's chance and the betting market's chance for the same team.",
             "The card blends them on the log-odds scale: blend = 1/(1+e^-(w*logit(model) + (1-w)*logit(market))), w = B3.",
             "The live card uses w = 0.5. Under the CHANGE bar a game is a toss-up: your saved pick stands (rule since Nov 28).",
             "Games tab: one row per graded Yahoo game. Summary tab: right picks by week, and every weight from 0 to 1.",
             "Rebuilt automatically after each Tuesday grading. Edits here aren't saved back; save a copy to keep your own."]
    for i, n in enumerate(notes):
        s[f"A{8 + i}"] = n
    s["A8"].font = bold
    s.column_dimensions["A"].width = 62
    s.column_dimensions["B"].width = 10

    g = wb.create_sheet("Games")
    hdr = ["Week", "Game", "Team (chances are for)", "Our model", "Market", "Blend", "Pick at this weight", "Toss-up?",
           "Winner", "Right at this weight?", "Model-only right?", "Market-only right?", "Your pick", "You right?"]
    g.append(hdr)
    for i, r in enumerate(data, start=2):
        other = f'IF(C{i}="{r["home"]}","{r["away"]}","{r["home"]}")'
        g.append([r["week"], f'{r["away"]} @ {r["home"]}', r["model_team"], r["model"], r["market"],
                  f"=1/(1+EXP(-(Settings!$B$3*LN(D{i}/(1-D{i}))+(1-Settings!$B$3)*LN(E{i}/(1-E{i})))))",
                  f'=IF(F{i}>=0.5,C{i},{other})',
                  f'=IF(OR(MAX(F{i},1-F{i})<Settings!$B$4,ABS(2*F{i}-1)<Settings!$B$5),"toss-up","")',
                  r["winner"], f'=IF(G{i}=I{i},1,0)',
                  f'=IF(IF(D{i}>=0.5,C{i},{other})=I{i},1,0)',
                  f'=IF(IF(E{i}>=0.5,C{i},{other})=I{i},1,0)',
                  r["mine"] or None, f'=IF(M{i}="","",IF(M{i}=I{i},1,0))'])
    n = len(data) + 1
    for c in "DEF":
        for cell in g[c][1:]:
            cell.number_format = "0%"
    for i, w in enumerate([7, 30, 18, 10, 9, 9, 18, 9, 18, 11, 15, 16, 18, 10], start=1):
        g.column_dimensions[chr(64 + i)].width = w
    green, red = PatternFill("solid", fgColor="D9EAD3"), PatternFill("solid", fgColor="F4CCCC")
    for col in "JKLN":
        rng = f"{col}2:{col}{n}"
        g.conditional_formatting.add(rng, FormulaRule(formula=[f"{col}2=1"], fill=green))
        g.conditional_formatting.add(rng, FormulaRule(formula=[f'AND({col}2<>"",{col}2=0)'], fill=red))
    g.freeze_panes = "C2"
    g.auto_filter.ref = f"A1:N{n}"

    m = wb.create_sheet("Summary")
    m["A1"] = "Right picks (graded Yahoo games)"
    m["A1"].font = Font(bold=True, size=14)
    m.append([])
    m.append(["Week", "Games", "Right at your weight", "Model only", "Market only", "Your picks", "Toss-ups",
              "Right on toss-ups"])
    weeks = sorted({r["week"] for r in data})
    G = f"Games!$A$2:$A${n}"
    for wk in weeks:
        rr = m.max_row + 1
        m.append([wk, f"=COUNTIF({G},A{rr})",
                  f"=SUMIF({G},A{rr},Games!$J$2:$J${n})", f"=SUMIF({G},A{rr},Games!$K$2:$K${n})",
                  f"=SUMIF({G},A{rr},Games!$L$2:$L${n})", f"=SUMIF({G},A{rr},Games!$N$2:$N${n})",
                  f'=COUNTIFS({G},A{rr},Games!$H$2:$H${n},"toss-up")',
                  f'=SUMIFS(Games!$J$2:$J${n},{G},A{rr},Games!$H$2:$H${n},"toss-up")'])
    last = m.max_row
    m.append(["All", *[f"=SUM({c}4:{c}{last})" for c in "BCDEFGH"]])
    for c in m[m.max_row]:
        c.font = bold
    m.append([])
    m.append(["What if the card trusted our model this much?"])
    m.cell(m.max_row, 1).font = bold
    m.append(["Weight", "Right picks", "Out of"])
    for k in range(11):
        w = k / 10
        rr = m.max_row + 1
        blend = (f"1/(1+EXP(-({w}*LN(Games!$D$2:$D${n}/(1-Games!$D$2:$D${n}))+{1 - w}*"
                 f"LN(Games!$E$2:$E${n}/(1-Games!$E$2:$E${n})))))")
        m.append([w, f'=SUMPRODUCT(--((({blend})>=0.5)=(Games!$C$2:$C${n}=Games!$I$2:$I${n})))', n - 1])
    top, bot = m.max_row - 10, m.max_row
    m.append([])
    m.append([f'="Best minus worst weight: "&(MAX(B{top}:B{bot})-MIN(B{top}:B{bot}))&" games out of {n - 1}. '
              f'A gap that small is luck, not proof one mix is better: treat it as a tie."'])
    m.cell(m.max_row, 1).font = bold
    for row in m.iter_rows(min_row=3, max_row=3):
        for c in row:
            c.font, c.fill = bold, head
            c.alignment = Alignment(wrap_text=True)
    for i, w in enumerate([12, 12, 14, 11, 11, 11, 9, 12], start=1):
        m.column_dimensions[chr(64 + i)].width = w
    for c in g[1]:
        c.font, c.fill = bold, head
    if games:
        all_games(wb, games)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def write(path=OUT, root=ROOT):
    data = rows(root)
    if not data:
        return None
    if not Path(path).parent.exists():
        return None
    from . import game_log
    return build(data, path, game_log.graded())


if __name__ == "__main__":
    p = write()
    print("Picks model workbook:", p)
