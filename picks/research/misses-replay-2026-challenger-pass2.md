# Challenger pass 2: "the stats model adds nothing beyond the market" (CFB straight-up, 2026)

Run started 2026-12-03 08:50 CT (PowerShell Get-Date). Method: G:/My Drive/Claude Home/claude-audit/review-2026-12/challenger-prompt.md (v3, read 08:50), adapted: the claim is about a model, not one bet. LOCK = time of this review (no decision pending on a single game).

## Step 0 (written before opening any evidence file)

My own answer: in college football straight-up, a season-stats power-rating model should be WORSE than the closing line on Brier (I expect market Brier ~0.16-0.17 on FBS games, a stats model 0.18-0.20), and a 50/50 blend should land between them, slightly worse than market alone. I expect the model to beat the market only rarely and in small pockets (maybe early-season games where the market leans on preseason priors, or vs opening lines rather than closing lines). I'd expect "model disagrees by 10+" to be where the model is mostly wrong (the disagreement is mostly model noise), so the claim's direction is plausible to me before I look.

Three biggest inputs:
1. Closing lines in major sports are well-calibrated and beat public power ratings on log-loss/Brier in published comparisons (general knowledge, not the builder's data).
2. CFB has big talent/QB/injury information the market sees and a box-score model does not.
3. Opening lines are softer than closing lines; a model's best chance is against the line available at the pool's lock, not the close.

Shared sources with the builder: none of these three are the builder's model or data, but I cannot check them independently here without the builder's data set, so all numeric checks below necessarily use the builder's file. My Step 0 is an independent PRIOR, not an independent data check.

## Sources read (all read 2026-12-03 between 08:50 and 08:54 CT; Get-Date on this laptop)

- C:/Claude/sports-hq/picks/backtest/2026_w1-8.json (written Oct 31 2026 07:32), keys games (444), report.
- C:/Claude/sports-hq/picks/pp/model.py, pp/backtest.py, pp/sim.py, pp/market.py, pp/lines.py, pp/cards.py (lines 1-60, 240-300), pp/season_check.py; cache/points_model.json, cache/prior_scale.json.
- C:/Claude/sports-hq/picks/data/model_log/2026-w10..w13.json and data/postmortem/2026-w10..w13.json; git history of model_log (commit 3d545208, Nov 27 10:45) and the Nov 7 08:10 card build (commit aece4d24, picks/data/cards.json).
- C:/Claude/sports-hq/picks/slates/2026-w13.json (Yahoo lock record).
- https://www.thepredictiontracker.com/ncaaresults.php (season totals "through 2026-11-29", fetched 08:52).
- Scripts: C:/Users/mbrya/AppData/Local/Temp/claude/s/976671941583/scratchpad/ch2/a1.py, a2.py, a3.py (all math via py -I).

## Step 1. Theory

(a) Class claim: on 444 FBS-vs-FBS games (2026 wks 1-8) and 99 graded Yahoo picks (wks 10-13), when the stats model's win chance differs from the market's, the market's number is the better forecast; adding the model to the market makes Brier worse, never better.
(b) Team claim (no line): "Opponent-adjusted EPA/success-rate ratings from this season's box scores, shrunk to last year's SP+, do not know anything about who wins that the betting public's consensus doesn't already know."

## Step 2. Independence audit

- p_model: MODEL (CFBD box-score EPA/success/points, ridge toward 2025 SP+ x 2026 returning production). Built with no line input (model.py; backtest.py run()). Walk-forward: ratings(year, week) uses only rows with week < w; points map and prior scale fit on 2025 only (cache files). No leakage found; and any leakage would flatter the model, so it could not rescue the opposite of the claim.
- p_mkt: MARKET (median CFBD closing moneyline, devigged; spread->prob with sd 15.5 if no ML).
- Live card "model" = 50/50 logit blend of the two (cards.py blend()), so the card's probability is 50% market, 50% stats. Gate: Yahoo underdog rule (cards.py ~line 280) requires spread <= 4.5 (MARKET gate) AND "stats model" signal AND 2+ signals AND public >= 60% on favorite. The only non-market signal that can open the dog gate is the stats model, which this review finds carries no information.
- Note: the w10-12 model logs were back-filled on Nov 27, after those games. I checked week 10 against the card built Nov 7 08:10 (before kickoff): values match exactly (6 of 6 rows checked). So no hindsight leak in the live evidence.

## Step 3. Break attempts

a. Rebuild / recompute (HELD). Reproduced every number in evidence 1 exactly: Brier model 0.1953, market 0.1675, blend 0.1760; splits 117/63/264 with the same rates. Bootstrap (10,000) Brier gap model-minus-market +0.0278, 95% CI [+0.0152, +0.0405]; blend-minus-market +0.0085, CI [+0.0022, +0.0148]. Logistic regression y ~ logit(mkt) + (logit(model) - logit(mkt)): model coefficient -0.34 (se 0.19), i.e. if anything the model's disagreement points the wrong way. Best blend weight on the model is 0 (Brier rises monotonically 0.1675 -> 0.1760 from w=0 to 0.5). My Step 0 matched these (market ~0.17, model ~0.19-0.20, blend between): an independent prior only, not an independent data check.
   QB/coach-change subset: NOT CHECKED (no QB-change field in the backtest; building one needs per-team web research beyond the time box).

b. Hunt the wrong number.
   - Closing vs lock line (HELD): Yahoo locks per game at kickoff (slates/2026-w13.json: "Fri 11am games locked" while others open), and Michael edits picks up to kickoff, so the relevant line sits between open and close. Against the OPENING spread the answer is the same: Brier open 0.1691 vs model 0.1953 (gap CI [+0.014, +0.039]); model coefficient vs open -0.23 (se 0.18); best blend weight 0.
   - One real crack (WEAKENS "adds no information"): the model's side vs the opening line predicts the direction the line later moves: 224 of 399 moved games (56.1%, z 2.45, p 0.014). So the stats model holds a little information the OPENING market lacked, but the market absorbs it by close and it still has no outcome value even at the open. Correct wording: "nothing the market doesn't already have by game time", not "no information".
   - Late-season convergence (WEAKENS "in both directions"): Brier gap by week falls from 0.061 (wk1) to 0.002 (wk8). In live wks 10-13 the raw model's gap is +0.016, CI [-0.007, +0.040] (not significant), and on the "model higher by 10+" side the model was closer: 15 games, won 11, raw model expected 11.5, market 9.4 (builder's own blend-frame numbers say the same: 12 won vs model 12.0, market 10.7). That side is small (P(>=11 wins | market) = 0.28), so it does not show a model edge, but the builder's statement "market is closer in both directions" is false for its own live evidence. The "model lower by 10+" side strongly holds: 24 games won 17 vs raw model 11.1, market 16.1 (P(>=17 | model) = 0.011).
   - Change log: the Nov 27 commit re-labeled the wk1-8 backtest as "preseason" and started the live check; no rule change between card and lock found in the files read. Not a full change-log audit: NOT CHECKED beyond model_log history.

c. Base rates. Classes tried (7): all games; model-vs-market 10+ both sides (closing); same vs opening; weeks 1-3 / 4-8 / 6-8; market favorite <65% / 65-85% / 85%+; model flips the favorite; live wks 10-13 by 5-pt blend gap and 10-pt raw gap. N = 444 + 99, K independent = same (one row per game). In no class does the model's coefficient beat zero with significance; best is close games (<65%, n 138) coef +0.19 se 0.29. Model-flips-favorite: 73 games, model side won 32.9% vs market-implied 37.9% (closing) / 35.6% vs 38.6% (opening).

d. Pre-mortem (if the claim is wrong):
   1. It generalizes from one weak model to "season stats". The Prediction Tracker (through 2026-11-29, 764 games) shows several public stats systems beat the OPENING line's mean error (open 12.14; Computer Adjusted Line 11.71, Dokter Entropy 11.87, Slate Fluker 11.90, Donchess 11.95, Sagarin 12.02) though none beat the closing line (11.68). Knowable at lock: yes.
   2. Late-season the model converges on the market and small live samples could hide a weak edge (n 99). Knowable: yes, and it's untested, not refuted.
   3. "Late news" as the remaining edge is asserted, never tested. The data show close beats open by only 0.0023 Brier, so most news is absorbed by kickoff, which is when Yahoo locks.

e. Disconfirming sources (need 3):
   1. The Prediction Tracker 2026 CFB results page (opened, dated "through 2026-11-29"): no system beats the closing line on straight-up % or error; several beat the opening line. HELD for the close, WEAKENS any wording that "stats can't add" in general.
   2. Fair & Oster (Yale Cowles discussion paper 1381, 2007), reported by search as "spread absorbs computer-ranking information": PDF unreadable via fetch. NOT CHECKED.
   3. ESPN "how SP+ fared vs betting spreads" and Bennett 2019 (early-season AP Top 25 inefficiency): search summaries only, pages not opened. NOT CHECKED.
   Only 1 of 3 actually checked.

## Step 4. Edge test

Rules tested (3 versions): pick the model's side when it flips the market favorite; pick the model's side when it differs by 10+; blend weights 0-0.5. None reaches break-even: model-side hit rate minus market implied is -5.0 pts (closing) and -3.0 pts (opening) on 73 cases, intervals include and center below 0. No EDGE. CANDIDATE only: "model differs from OPENING line by 3+ points -> line moves toward model" (56% on 399, p 0.014): this predicts line moves, not winners, so it's only useful for timing (lock picks early when the model and line move agree); test: 2025 CFBD /lines opens vs closes, all FBS games, same model walk-forward, K >= 400.
Step 0 scored: my prior predicted market ~0.16-0.17 and model 0.18-0.20; actual 0.1675 and 0.1953.

## Step 5. Verdict

- "Model adds no information beyond the market": WEAKENED (Step 3b). True versus the market at game time (closing and opening, Brier and regression); but the model does anticipate line moves from the opener (56%, p 0.014), so "nothing the market won't have by kickoff" is the accurate form.
- "Market closer in both directions at 10+": HELD on wks 1-8 (444 games); WEAKENED (Step 3b) on the builder's own live wks 10-13, where on the model-higher side the model was closer (not significant, n 15-17).
- "Card should not move away from the market on season stats alone": HELD, and stronger than the builder says: the live card's 50/50 blend itself costs Brier (+0.0085, CI [+0.0022, +0.0148] in wks 1-8), and the stats model is the required signal that opens the Yahoo underdog gate.
- "A real edge must come from late news or pool strategy": WEAKENED (Step 3d). It does not follow from the data; late news is untested, and other routes (a stronger public system vs the opening line, line-timing) are not ruled out.
- SIZE (change in chance of finishing 1st): NOT CHECKED; the claim is about a model, not a pick.

OVERALL: WEAKENED (the direction holds; two sub-claims are overstated and the last sentence is an untested hypothesis).

## What the builder should change in its RULES

1. Set the Yahoo straight-up blend weight on the stats model to 0-0.1 (cards.py blend() is 50/50; backtest best weight is 0) instead of saying "don't move away" while the card's probability is half stats.
2. Remove "stats model" as the required signal in the Yahoo underdog gate; require a non-market, non-stats signal (dated injury/QB news) instead, or leave the gate market-only and say so.
3. Reword the claim: "no information beyond the line at kickoff", and drop "in both directions" until the live check (season_check.py) shows it on 30+ cases per side.
4. Label "edge from late news" as a CANDIDATE with a test: log the line at pick time and at kickoff for each card pick plus any news adjustment, grade news-adjusted picks vs the kickoff line over 30+ cases.
5. Before dismissing stats generally, benchmark p_model against one public system from the Prediction Tracker on the same games; ours trails the opening line while several public systems beat it.
