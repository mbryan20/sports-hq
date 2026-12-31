# Pool Picks history

Weekly postmortems. Process is graded separately from outcome (method rule 9).

## Setup — Mon Oct 26, 2026
- Started mid-season. Survivor: eliminated in Week 7 (NYJ). BTO: $2,820 after Week 7 (Three Bet status). CFP: 11,904 points (#29). Yahoo Kosmos: 120 points, 4th of 14.
- Backtest of the stats-only college model on 2026 weeks 1–8 is on the main page (Model check).

## Backtest refresh and stale-line scanner — Sat Oct 31, 2026
Re-ran the walk-forward backtest through week 8, the last graded week (`picks/backtest/2026_w1-8.json`, 444 FBS games).

- **Straight-up:** model 70% vs market 75%. The gap narrows late (weeks 6–8: model 63% vs market 66%; week 5 the model was ahead 77–71) but never closes.
- **Model weight (MODEL_W):** the ATS cards center on market + w × (stats − market). Margin RMSE at w = 0 / 0.1 / 0.3 / 0.5: weeks 1–4 14.02 / 14.17 / 14.69 / 15.47; weeks 6–8 13.68 / 13.68 / 13.71 / 13.80. Least-squares w for weeks 6–8 is 0.09 ± 0.24, and walk-forward (w picked on prior weeks only) chose 0 every week (total RMSE 14.06 vs 14.10 at 0.1). A larger weight doesn't help late season, so **MODEL_W stays 0.1** (the cost vs 0 is negligible). When the model disagrees with the closing line by 3+ points, weeks 6–8 went 54.5% ATS (n=77, ±5.7), which is not significant.
- **Stale lines:** there's no pool-line history for weeks 1–8, so the opener stands in for an early-week pool line (CFBD consensus open for CFB; ESPN/DraftKings open for NFL weeks 1–7), graded at that number (push = ½). The side the market moved away from, at a gap of 1.5+ points, covered **61.6% in CFB (n=194, ±3.5)** and **60.9% in NFL (n=64, ±6.1)**. A key number gained with a gap under 1.5 did not cover more (CFB 51.7%, n=58; NFL 37%, n=19). The same sides at the closing number went 52% / 46%, so the edge is the stale number, not following the move.
- **Caveat:** week 9's pool lines sat ~0.35 pts from Saturday's market but ~1 pt from the opener, so the pools post after early movement and 1.5+ gaps will be rarer than in this test. This morning's scan flagged 5 of 18 open CFP games, led by Auburn +13.5 vs market +11.5.
- **Shipped:** the scanner (`pp/lines.py`, run.yml Wed–Sat) pushes once per game at 1.5+ points or a key number and shows the gap table on the Picks page. Card builds now pull ESPN's current line, so `fair_margins` and the NFL sim center on the market at build time, not CFBD's line from up to 6h earlier.

## Per-game breakdowns — Sat Oct 31, 2026
- **Shipped:** tap any game on the Picks page (a card row or the new "All pool games" table) to see what the model saw: lines and movement, model vs market, cover % at the pool line, a stats matchup with national ranks, strengths and weaknesses, dated injury/news items, weather and each pool's context. Built from the numbers by templates (`picks/pp/explain.py`); no AI.
- **Picks unchanged:** the Sat 8am refresh card was re-rendered around the posted picks (`--render-only`); every pick, wager and changed flag matched before and after.
- **Rule 4 in the text:** a weakness is labeled "exploitable" only when the opponent's matching unit ranks top 50 and leans on that play type; otherwise it reads "probably won't matter" with the reason. Example: Georgia's big-play defense (#113) vs Florida's big-play offense (#89).
- **Limits:** stats cover games before this week; havoc, plays and run rate are raw (not opponent-adjusted). NFL panels have no Open-Meteo pull (EPA splits from nflverse were added later the same day, commit 4e5d702). Research-run notes show the run date and log link rather than a per-note source; injury items keep their own dated source.

## New data sources and backtest — Sat Oct 31, 2026
Michael asked for sources beyond Yahoo and ESPN (rbsdm-style EPA, success rate, CPOE). The ranked list, terms and limits are in `method/sources.md`.

- **Built:** nflverse play-by-play (free, CC BY 4.0, the data behind rbsdm.com) now gives every NFL BTO game opponent-adjusted offense and defense EPA/play, success rate, EPA per dropback and per rush, explosive-play rate, plus early-down pass rate, pass rate over expected, CPOE and giveaways, each ranked 1-32 (`picks/pp/nflverse.py`). The NFL panels show it with rule-4 strengths/weaknesses and key matchups. nflverse's schedule file supplies closing lines back to 1999, which made a multi-season NFL backtest possible. College panels add current SP+ and the 247 talent composite (CFBD), plus line yards and standard-down success rows.
- **NFL backtest** (`py -m pp.backtest --nfl`, 2023-2026 weeks 2+, n=860, vs nflverse's closing line; `picks/backtest/nfl_2023-2026.json`):
  - The EPA model beats our old scores-only ratings as a standalone forecast: margin RMSE 13.27 vs 13.63, straight-up 61.4% vs 61.0%. Both trail the market: RMSE 12.58, straight-up 67.5%.
  - Leaning toward the stats hurt. The least-squares weight on (stats − market) was negative in all four seasons for the EPA model (pooled −0.26 ± 0.12; 2025-26 out of sample −0.44 ± 0.19). Walk-forward picked a weight of 0 in all 50 weeks for both models. At 3+ points of disagreement, the stats side covered 45.6% (n=294), which isn't significant.
  - **Change:** the NFL MODEL_W goes from 0.1 to 0. NFL BTO picks now center on the current market plus research. The EPA numbers stay on the panels as context. (Picks barely move: 0.1 × a few points.)
- **College extra stats** (`py -m pp.backtest --cfb-features`; fit on 2025, tested on 2026 weeks 1-8, n=444): adding standard/passing-down success rates or run/pass EPA moved the stats-only model from 70.0% to about 71.4% straight-up (margin RMSE 16.9 → 16.6). That's within noise (±2.2%), and the weight vs the market stayed negative (−0.10 to −0.14). **The college model is unchanged** and MODEL_W stays 0.1. The stats show on the panels instead.
- **Takeaway:** public efficiency stats are already in the closing line, in both NFL and college. The edges worth chasing are the ones the market gives away: stale pool lines (61% at 1.5+ points), line points across key numbers, and news that breaks after the pool posts. The new stats help explain each game and flag which weaknesses an opponent can actually exploit. On their own they don't beat the line.
- **Data on the page:** `picks/data/cards.json` now has `game_stats`, keyed by breakdown id (the `bd` on each card row): per-team `[value, rank]` pairs for the panels.

## Week 8 (CFBD 8, Oct 22-26) — graded Tue Oct 27, 2026
No cards were posted for this week (Pool Picks started Mon Oct 26), so there is no card record and no card-vs-entry differences. Entries were read read-only from all three sites; all were signed in.

**Records (card vs entered)**
- BTO: card none; entered 1-2, net -$200. Ole Miss +4.5 ($400, 1 LP) lost 27-34; CIN +3.5 ($800, 1 LP) won 35-13; KC +4.5 ($600, 2 LP) lost 3-20.
- CFP: card none; entered 1-0, net +5,952. Boise State -13.5 for 5,952 (100% of balance) won 31-10.
- Yahoo: card none; entered 12-13 (12 pts). TB1: Ole Miss 31-24 Texas (actual 27-34), NDSU 18-23 New Mexico (actual 16-21). TB2: most Texas St., fewest Pittsburgh. He took Yahoo's listed favorite in 24 of 25 games; the exception was Ole Miss over Texas (lost).

**Standings**
- BTO: $2,620, #20 of 49, Three Bet. Playoff line (#12) $3,500; leader $9,000.
- CFP: 11,904 pts, #29 of 63 alive. Money line (#12) 23,000; leader 105,000.
- Yahoo: 120 pts, 4th of 14. Leader 126, 3rd 123.

**Differences:** none to judge (no card posted).

**Process vs outcome**
- CFP all-in on Boise State -13.5 won, but the call was good for standings reasons, not because it won: at 5,952 vs a 23,000 money line, max variance was the only path, so it would have been right even as a loss.
- Card vs entries: no card yet, so no read on where Michael's judgment adds value. One process flag: Ole Miss was his side in both BTO and Yahoo (against the Yahoo favorite), so one game drove two losses; that's correlated exposure, worth sizing as one bet.
- Lesson: check whose page you're reading. Yahoo's `/college/3659/9/` is Michael's team ID, not a week number (other numbers show other members' picks), and Yahoo week = CFBD week. Runbook, grader label and slate file corrected; the grader also now grades all-caps college teams (LSU, BYU, USC) instead of treating them as NFL.

## Week 9 (CFBD 9, Oct 29-Nov 2) — graded Tue Nov 3, 2026
Entries were read read-only from all three sites in Michael's Chrome; all were signed in. Cards graded are the last posted before each pool locked (BTO final Thu Oct 29; CFP and Yahoo Sat 8am refresh).

**Records (card vs entered)**
- BTO: card 3-0, net +$2,620 (MIN +7.5 LP 4 $1,300 ★; Georgia -11.5 $660; Oregon -3.5 $660). Entered 2-1, net +$700: DET -2 (LP 1.5, $500 ★) won 19-15; Northwestern +4.5 (LP 1, $800) lost 26-34; Wake Forest -11 (LP 1.5, $1,000) won 51-7. He wagered $2,300 of $2,620.
- CFP: card 1-1, net 0; entered the same (Utah -6.5 for 5,952 won 49-25; Auburn +13.5 for 5,952 lost).
- Yahoo: card 18-7; entered 15-10. TB1: Ohio St. 31-24 USC (actual 18-30), Wisconsin 16-20 Iowa (actual 0-30). TB2: most Notre Dame, fewest Rutgers (both wrong).

**Standings**
- BTO: $3,320, #20 of 49, Three Bet (min $1,660 in week 10). Playoff line (#12) $4,250; leader $10,700. The card's picks would have made $5,240, above the line.
- CFP: 11,904 pts, #25 of 55 with points. Money line (#12) 22,000; leader 122,500. Rebuy window closes 11am Nov 7.
- Yahoo: 135 pts, 8th of 14 (tied with 7th). Leader 144, 3rd 141.

**Differences (judged on pre-kickoff information)**
- BTO MIN@DET, card MIN +7.5 (LP 4) vs entered DET -2 (LP 1.5): both won. Opposite sides of the Big Game, each buying through 3 against a market of DET -3. The card's was the stronger ticket: it also crossed 7, so it lost only to DET by 8+, while DET -2 needed a 3+ point win. Card better on process; same result.
- BTO Northwestern@Oregon, card Oregon -3.5 vs entered Northwestern +4.5: Michael's call was better. The market moved about 2 points toward Northwestern after the pool posted, so +3.5 (+4.5 with LP) was the stale-number side, the edge that covered about 61% in the backtest. The card's own Saturday CFP note dropped Oregon for that reason ("its edge was stats only"). Oregon won by 8, so the better call lost. Not confirmed: whether the move had happened before BTO's Friday 8pm lock.
- BTO, card only Georgia -11.5 (won 27-8) and entry only Wake Forest -11 (won 51-7): both reasonable. The card listed Wake Forest -12.5 as "also worth a look" at 53%; Michael's 1.5 LP improved that number.
- Yahoo Northwestern@Oregon, card Oregon vs entered Northwestern: the card was better. Straight-up the market had Oregon about 62%, and 7 of the 10 active group members also took Northwestern, so the pick was less likely to win and gave no separation from the group. The BTO spread edge on Northwestern +4.5 doesn't make Northwestern the straight-up winner.
- Yahoo Illinois@Maryland, card Illinois vs entered Maryland, and Washington St.@SDSU, card SDSU vs entered Washington St.: a wash. The card listed both under "Value of taking the other side": each was about a 47% winner, worth a combined +0.2 points of season win chance (4.0% → 4.3% with both). Michael was the only member on Maryland. Both lost by 6 or fewer (20-17, 26-20).

**Process vs outcome**
- Good decision that lost: Northwestern +4.5 in BTO was on the stale-number side of a 2-point move and lost when Oregon won by 8. Auburn +13.5 in CFP (2 points better than market) also lost. Neither result says the stale-line read was wrong.
- Card vs entries: the card would have been 3 Yahoo points and $1,920 better. Most of the gap is Northwestern in Yahoo plus the two card-endorsed contrarian picks (Maryland, Washington St.), which are legitimate season-win plays that lost close games. The repeatable value Michael added was the Northwestern spread read. No evidence yet that his Yahoo straight-up departures add value.
- Lesson: one game in two pools needs two separate decisions, a spread side and a straight-up winner. For the second week running (Ole Miss in week 8, Northwestern in week 9), his BTO side became his Yahoo pick, so one game cost him in both pools.

## Week 10 (CFBD 10, Nov 5-9) — graded Tue Nov 10, 2026
Entries were read read-only from all three sites in Michael's Chrome; all were signed in. Cards graded are the last posted before each pool locked (BTO final Thu Nov 5; CFP and Yahoo Sat 8am refresh). BTO had not scored Week 10 on the site yet (Tue evening), so its net and balance are computed from the final scores.

**Records (card vs entered)**
- BTO: card 1-2, net -$1,660 (Notre Dame -5.5 $830 ★ won; LSU -2.5 LP 2 $1,660 lost; NE -0.5 LP 2 $830 lost). Entered 1-2, net -$250: Notre Dame -2.5 (LP 3, $1,350 ★) won 31-24; LSU -3.5 (LP 1, $800) lost 13-31; NE -2.5 ($800) lost 27-45. Same three sides; he wagered $2,950 of $3,320.
- CFP: card 1-0, net +11,904; entered the same (Iowa +2.5 for 11,904, won 24-10).
- Yahoo: card 16-9; entered 16-9. TB1: Notre Dame 35-28 Miami (actual 31-24), Georgia 34-29 Ole Miss (actual 42-7). TB2: most Houston (wrong; SMU scored 51), fewest Nevada (right, 3, tied with NC State).

**Standings**
- BTO: site still shows $3,320, #20 of 49, Three Bet; expect $3,070 once Week 10 posts. Playoff line (#12) $4,250; leader $10,700 (both before Week 10).
- CFP: 23,808 pts, #14 (52 players with points). Money line (#12) 32,000; leader 79,360.
- Yahoo: 151 pts, 8th of 14 (tied with 7th). Leader 160, 3rd 156.

**Differences (judged on pre-kickoff information)**
- BTO, same sides, different line points and sizing. Card: biggest bet on LSU (pool -4.5 vs market -6, plus 2 LP = 62% cover), 2 LP on NE through 1-2, Notre Dame at -5.5 (55%). Michael: 3 LP and his biggest bet on Notre Dame (-2.5 vs market -7.5, through 3), 1 LP on LSU, none on NE. On the card's own cover numbers the card's package was worth about +$620 expected vs about +$500 for his. Close, card slightly better on process; his was $1,410 better on outcome because Notre Dame was the only cover. Not confirmed: his-line cover rates are my estimate scaled from the card's numbers, not a fresh sim.
- Yahoo Texas@Missouri, card Texas vs entered Missouri: the card was better. Missouri was on the card's upset-watch list but the market had it at 44%, and 24% of Yahoo players were on it (4 of 10 active group members, as it turned out), so the pick gave up 12 points of win chance for little separation. Texas won 34-20.
- Yahoo Fresno St.@Utah St., card Fresno St. vs entered Utah St.: Michael's call was better. Also on the upset-watch list: market 48%, line moving toward Utah St., only 8% of Yahoo players on it. A near coin flip with real separation is the right kind of contrarian pick. Utah St. won 17-10.

**Process vs outcome**
- Good decision that lost: the card's largest BTO bet, LSU -2.5 (1.5-point stale pool line plus 2 LP, 62% cover), lost by 18. One blowout doesn't make the stale-line edge wrong.
- Card vs entries: the biggest value this week came from Michael acting on the Saturday 8am CHANGE alerts. He switched CFP from Notre Dame -7.5 to the card's Iowa +2.5 and Yahoo from Northwestern to Iowa. Notre Dame won by exactly 7, so -7.5 would have lost the whole 11,904 balance. His own departures were a wash: two Yahoo upset-watch picks split 1-1 (Utah St. was the better call, Missouri the worse), and his BTO resizing gained $1,410 on outcome but was slightly worse by the card's numbers. Acting on the alert is repeatable. No evidence yet that his resizing adds value.
- Lesson: no change. The Saturday 8am saved-picks check is what caught the CFP bust. Keep it as is.

## Week 11 (CFBD 11, Nov 12-16) — graded Tue Nov 17, 2026
CFP and Yahoo entries were read read-only in Michael's Chrome tonight. **BTO was signed out in Chrome**, so its history and leaderboard weren't read; the BTO entry below is the saved bet read Sat Nov 14 at 7:55am, after the Friday 8pm lock (MIN +8.5, $3,070). Cards graded are the last posted before each pool locked (BTO final Thu Nov 12; CFP and Yahoo Sat 8am refresh).

**Records (card vs entered)**
- BTO: card 1-0, net +$3,070 (One Bet: MIN +8.5, 4 LP, $3,070). Entered the same; MIN won 20 points outright at GB.
- CFP: card 1-1, net 0 (Oklahoma +1.5 won 24-17; Boise State -13.5 lost, won only 46-41). Entered the same, 11,904 each.
- Yahoo: card 15-10; entered 15-10, all 25 picks the same. TB1: Texas 20-LSU 26 (actual 22-21), USC 24-Indiana 31 (actual 13-27). TB2: most Boise St. (46; Texas Tech scored 52), fewest Northwestern (19; Rutgers scored 0). All four wrong.

**Standings**
- BTO: not read (signed out). Expected $6,140 after the win. Before Week 11 he was #28 of 49, playoff line (#12) $5,050, leader $12,300, so the win likely puts him near the line. Not confirmed until BTO is read.
- CFP: 23,808 pts, #12 of 95 paid + 26 rebuys, the last paid spot ($45). #11 24,000, #13 23,000; leader 118,640.
- Yahoo: 166 pts, 6th of 14 (tied 5th-7th). Leader 175, 2nd 174, 4th 169.

**Differences (judged on pre-kickoff information)**
- None in the final entries. One change before lock: at 7:55am Saturday his saved CFP pair was Alabama -15.5 + Oklahoma +1.5; the 8:11am refresh CHANGE line said drop Alabama (backup QB starting, market had moved to -14, below the pool's -15.5) for the card's Boise State -13.5 (pool 3 points under a -16.5 market). He switched. That was the better call: Alabama -15.5 had become a stale number on the wrong side. Both would have lost (Alabama won by exactly 15, Boise by 5), so the switch cost and gained nothing.

**Process vs outcome**
- Good decision that lost: Boise State -13.5 was 3 points better than the market and missed the cover by 8.5 when Oregon State scored 41. The edge was sound; one cover doesn't test it.
- Card vs entries: Michael followed the card in all three pools, including acting on the Saturday CFP CHANGE alert for the second week running. Nothing of his own to grade this week; following the card is repeatable, and it went 17-11 across the three pools with BTO's balance doubled.
- Lesson: no change. All four Yahoo tiebreaker guesses missed, but tiebreakers only decide ties and one week isn't a pattern.

## Week 12 (CFBD 12, Nov 19-23) — graded Tue Nov 24, 2026
Entries were read read-only from all three sites in Michael's Chrome; all were signed in. Cards graded are the last posted before each pool locked (BTO final Thu Nov 19; CFP and Yahoo Sat 8am refresh). BTO had not scored Week 12 on the site yet (Tue evening), so its net is computed from the final scores. His BTO and CFP entries were the Wednesday draft card's picks, kept after the card changed.

**Records (card vs entered)**
- BTO: card 3-0, net +$6,140 (SF -0.5 LP 2.5 $3,060 ★ won 35-10; CAR +0 LP 1.5 $1,540 won 35-33; Texas Tech -3.5 $1,540 won 20-10). Entered 2-1, net +$3,060: SF -0.5 ★ and CAR -0.5 (LP 1) won; UCLA -3 (LP 0.5, $1,540) lost 16-18 at Michigan.
- CFP: card 2-0, net +23,808 (Texas Tech -3.5 and Arizona State +3.5, 11,904 each). Entered 1-1, net 0: Arizona State +3.5 won (lost 27-30); UCLA -3.5 lost.
- Yahoo: card 19-6; entered 18-7 (one difference, below). TB1: Kentucky 24-Missouri 30 (actual 14-28), Georgia 38-South Carolina 17 (actual 34-6). TB2: most Miami (FL) (28; Air Force scored 52), fewest Bowling Green (right, 0).

**Standings**
- BTO: site still shows $6,140, #17 of 50, Three Bet (Week 11 included, Week 12 not). Expect $9,200 once Week 12 posts; the card's picks would have made $12,280. Playoff line (#12) $7,600, leader $13,200 (both before Week 12).
- CFP: 23,808 pts, #8 of 95 paid + 26 rebuys (the $121 spot). #7 24,000, #9 22,000; leader 98,640. The card's pair would have made 47,616, #3 today ($303).
- Yahoo: 184 pts, 4th of 14 (tied with 5th). Leader 193, 2nd 192, 3rd 189. Up from 6th.

**Differences (judged on pre-kickoff information)**
- BTO UCLA -3 (entered; Wednesday draft) vs Texas Tech -3.5 (card from Thursday's final): the card was better. Thursday's CHANGE line put UCLA -3 at 52% to cover and Texas Tech -3.5 at 55%; the pool's Texas Tech number was a point stale against a -4.5 market, and the market kept moving (-5.5 by Saturday). Small expected gap, about $90 on a $1,540 bet; the result swung $3,080.
- BTO CAR -0.5 (LP 1) vs card CAR +0 (LP 1.5): same side; the card bought half a point more so a Baltimore win by 0 isn't possible to lose on. Both rated 58% and both won by 2. A wash.
- CFP UCLA -3.5 (entered) vs Texas Tech -3.5 (card's Saturday 8am refresh): the card was better, narrowly. The Saturday CHANGE line rated UCLA 54% and Texas Tech 56% (pool -3.5 vs market -5.5). But the CFP card changed its pair in all four runs (UCLA + Arizona State Wed; Tennessee + Texas Tech Thu; Arizona State + Ohio State Fri; Texas Tech + Arizona State Sat), mostly on 1-2 point cover gaps. Had he followed Friday's card he'd also have gone 1-1 (Nebraska beat Ohio State outright).
- Yahoo N. Carolina@Virginia, card Virginia vs entered N. Carolina: the card was better. Virginia was the betting favorite (Yahoo line 1.5; card 57% by stats, 52% by odds) with UNC's starting QB questionable, and 9 of the 10 active group members (74% Yahoo-wide) took UNC. Virginia was both the likelier winner and the pick that separated him from the leaders. Virginia won 41-24; it cost him a point the top three also missed.

**Process vs outcome**
- Bad decision that won: Friday's CFP card (Ohio State -3.5, a "one-point edge") would have lost outright; the card's 2-0 came from its fourth different pair of the week, picked on a 2-point cover gain. Most of the card's 23,808-point margin is the result, not the edge.
- Card vs entries: for the first time in three weeks Michael didn't act on the CHANGE alerts (Thursday BTO, Saturday CFP, Yahoo UNC all week). The expected cost was small (about 3 points of cover on one BTO bet and 2 on one CFP bet), the outcome cost large ($3,080 and 23,808 pts, which would have been 3rd in CFP). Nothing here was his own read beyond the Wednesday draft, so no repeatable value added or lost; Yahoo UNC sided with the group, as in weeks 8-10.
- Lesson: when the card flips a pick on a 1-2 point cover gain, it's close to a coin flip, and four flips in four runs make the alerts easy to tune out. Proposal (planned, not built): keep a posted pick unless the new one is clearly better, and have each CHANGE line say whether it's a must-switch or a marginal one.

## Week 13 (CFBD 13, Nov 26-29) — graded Tue Dec 1, 2026
Entries were read read-only from all three sites in Michael's Chrome; all were signed in. Cards graded are the last posted before each pool locked (BTO and CFP Saturday refresh, Yahoo Saturday refresh). His entries matched the final cards in every pool, so there are no differences to grade. CFP history shows teams and wagers but not lines; the card's lines are assumed.

**Records (card vs entered)**
- BTO: card 1-3, net -$5,520; entered the same. UCLA +6.5 ★ ($1,840) lost 10-45 to USC; PHI@DAL Dallas -8.5 ($1,840) lost 38-39; BUF -0.5 (LP 2, $1,840) won 13-10 over KC; DEN -0.5 (LP 2, $3,680) lost 5-27 at PIT.
- CFP: card 0-2, net -23,808; entered the same, 11,904 each. Mississippi State +19.5 lost 17-41; UCLA +7.5 lost 10-45. Both were his whole balance, so he is out.
- Yahoo: card 18-7; entered 18-7, all 25 picks the same. Misses: Colorado over UCF (47-28), Clemson over South Carolina (21-17), Virginia over Virginia Tech (37-13), Oklahoma over Missouri (34-31), Cal over Pittsburgh (41-17), Washington over Oregon (33-27), Auburn over Alabama (30-23). TB1: Michigan 10-Ohio St. 27 (actual 0-45), USC 27-UCLA 20 (actual 45-10). TB2: most Georgia (right, 63), fewest Michigan (scored 0; Georgia Tech also 0).

**Standings**
- BTO: $3,680, #25 of 50 (read Dec 1; Week 13 scored). Playoff line (#12) $7,900; leader $15,800. About $4,200 short of the line.
- CFP: 0 pts, out. 95 paid + 26 rebuys; leader 149,280. Pool is over.
- Yahoo: 202 pts, 4th of 14 (4th last week too, at 184). Leaders 211 (two tied), 3rd 207, 5th 200. Only 1st pays: 9 behind with Week 14 to play (short slate, ends Dec 5).

**Differences (judged on pre-kickoff information)**
- None in the final entries. For context, Wednesday's card had flipped Virginia to Virginia Tech and UCF to Colorado; Friday reversed UCF; the final card (and his entry) had Virginia Tech, UCF and Missouri. His earlier Colorado, Virginia and Oklahoma all won, so the three card flips cost 3 Yahoo points (18 instead of 21). Pre-kickoff they were near coin flips (Virginia Tech was a 3.0-point Yahoo favorite, Colorado 2.5, Missouri 2.0), so the flips were not supported by a real edge.

**Process vs outcome**
- Bad decision that lost: the CFP card staked 100% of the balance (23,808) on two long-shot covers (+19.5 and +7.5). Each was close to 50/50 at best, so about a one-in-four chance of ruin on a coin flip; both lost and ended the pool. Sizing was the error, not the picks. Ruled out going forward by the Nov 28 no-all-in rule.
- Card vs entries: Michael followed the card everywhere (nothing of his own to grade). The one place his own earlier picks beat the card was Yahoo, where the card's flips on toss-ups cost 3 points. Following the card is repeatable but not free: a flip on a near coin flip loses about as often as it wins and also cost him the pick that kept him closest to 1st.
- Lesson: no change. The Nov 28 rules (no switch on a toss-up unless 60%+ and 10+ points better; no all-in; challenged bets get resized) already cover both problems.

## Week 14 (CFBD 14, Dec 4-5) — graded Tue Dec 8, 2026
Entries were read read-only from all three sites in Michael's Chrome (Tue ~11:45pm); all were signed in. Cards graded are the last posted before each pool locked (BTO Friday final, Yahoo Saturday refresh). No CFP card was posted: he had 0 points after Week 13, and the CFP history shows "You didn't pick this week."

**Records (card vs entered)**
- BTO: card 1-0, net +$3,680; entered the same. One Bet mode (exactly one bet, 100% of the balance, 4 line points): New Mexico -2.5 (pool line -6.5 plus 4 LP), $3,680, won 30-27 over North Dakota State.
- CFP: no card, no entry.
- Yahoo: card 8-2 (missed Liberty, lost 17-20 to Jacksonville St., and Miami (FL), lost 31-34 to Wake Forest). Entered 7-3 on the site: 7-1 on the 8 saved picks, plus two Friday games that were never saved (Liberty and Georgia Southern) and count as misses. TB1: Texas Tech 20-Utah 23 (actual 33-34), UCLA 16-Indiana 27 (actual 21-31). TB2 not entered.

**Standings**
- BTO: $7,360, #11 of 49, Three Bet mode. Above the playoff line: #12 has $6,790, #13 $6,500; leader $25,600. He climbed from #25. The pool runs through week 16; the week 15 games weren't posted yet when this was read.
- CFP: 0 pts, out. Week 14 was the pool's last week; the final leader has 94,000.
- Yahoo: 209 pts, 4th of 14, season over (ended Dec 5). 1st 219, 2nd 217, 3rd 213, 5th 208. Only 1st paid. The site still lists 12 dropped points for him, so his 7-point week was not the one dropped. Not confirmed: whether Yahoo recalculates the drop after the season.

**Differences (judged on pre-kickoff information)**
- Yahoo Wake Forest@Miami (FL), card Miami vs entered Wake Forest: a coin flip. The card rated Miami 52% by stats and 58% by the market, and it labeled the game "Toss-up: your saved Wake Forest is fine", so no switch was pushed. Wake won 34-31. His pick stood and won, which is how the Nov 28 toss-up rule is meant to work.
- Yahoo Texas@Georgia, card Georgia vs entered Texas: the card was better. Georgia was 71% by stats and 74% by the market, with 90% of Yahoo players on Georgia. A contrarian pick only pays when it can move you toward 1st. By Saturday's 8am refresh 1st was already out of reach (205 vs 215 with 5 games left), so taking Texas cost about half a point of expected score and bought nothing. Georgia won 34-17. With Georgia he'd have had 210, still 4th.
- Not a pick difference, but it cost a point: the Friday games Jacksonville St.@Liberty and Louisiana Tech@Georgia Southern were never saved. The card had Liberty (lost) and Georgia Southern (won 41-17), so the unsaved games cost 1 point and no places. A card error to fix: Saturday's card said "Final: Louisiana Tech won" for that game. Georgia Southern won 41-17, and the grader scored it correctly.

**Process vs outcome**
- Good decision that won: the BTO bet used all 4 free line points (pool -6.5 → -2.5). New Mexico won by exactly 3, so the line points were the whole margin. Taking free points was the process; the result was close to a coin flip (New Mexico at -7.5 in the CFP pool did not cover).
- Card vs entries: his two Yahoo departures split 1-1 (Wake Forest, a toss-up, won; Texas, about 1 in 4, lost). Net 0 against the card, then -1 for the unsaved Friday game. No repeatable edge either way. The Texas pick is lower expected value unless it's chasing 1st, and 1st was already gone.
- Lesson: no change. The toss-up rule did its job (no push to switch Wake Forest), and the BTO One Bet stake was the site's required 100%, not a sizing choice.

## Week 15 (CFBD 15, Dec 8-14) — graded Tue Dec 15, 2026
Nothing to grade: no pool had games this week. All three sites were read read-only in Michael's Chrome (Tue ~8:10pm) and all were signed in. BTO skipped the Army-Navy week, and its own "Week 15" is the Dec 17-21 slate. CFP and Yahoo are over.

**Records (card vs entered)**
- BTO: no games, no card, no entry. The history page ends at Week 14.
- CFP: no week 15; the pool ended after week 14.
- Yahoo: no week 15; the season ended Dec 5.

**Standings**
- BTO: $7,360, #11 of 49, Three Bet mode. Every balance is the same as after Week 14: #12 $6,790 is the last playoff spot, #13 has $6,500, the leader $25,600. Two regular-season weeks left (organizer's Dec 15 email).
- CFP: 0 pts, out; final leader 94,000.
- Yahoo: 209 pts, 4th of 14; final 1st 219, 2nd 217, 3rd 213. Still 12 points dropped for him, the same as on Dec 8, so his total hasn't changed since the season ended.

**Differences (judged on pre-kickoff information)**
- None. No picks on either side.

**Process vs outcome**
- Decisions: none to judge this week. BTO hadn't posted its games by the Thursday run, so the card said "not posted" and gave no picks, which was right.
- Card vs entries: nothing to compare.
- Lesson: no change to how picks are made. Two fixes to the card builder, found by a trial build on the new slate: it couldn't find bowl games (8 of the 16 games, including the required Big Game), so Wednesday's draft would have failed; and it would have counted 1 BTO week left instead of 2, which feeds the bet sizing. Both are fixed and tested.

**Next: BTO week 15 (Dec 17-21)**
- 16 games are posted and due Fri Dec 18, 8:00pm CT. SF @ LAC locks Thu 7:15pm, before Thursday night's final card, so Wednesday's draft is the last card before that game locks.

## Week 16 (CFBD 16, BTO's own "Week 15", Dec 17-21) — graded Wed Dec 23, 2026
The Tuesday 8pm run started late, Wed 9:00am. All three sites were read read-only in Michael's Chrome and all were signed in. Only BTO had games. The card graded is the last one posted, the Friday Dec 18 rerun (6:29pm).

**Records (card vs entered)**
- BTO card: 2-1, net +$2,940. BYU +2.5 ($1,470) won 31-21 over Indiana, App State -3.5 ($2,940) won 45-10, Tennessee -3.5 ($1,470) lost 24-25 to Iowa.
- BTO entered: 1-2, net -$1,470. App State -4.5 ($1,740) won, Tennessee -2.5 ($1,470) lost, Cleveland +3.5 ($1,740) lost 13-21 to the Giants.
- CFP and Yahoo: no games; both seasons are over.

**Standings**
- BTO: $5,890, #14 of 49 (was #11), now One Bet mode. Playoff line: #12 has $7,270, #13 $6,220. Leader $25,900.
- CFP: 0 pts, out. The leaderboard is unchanged; final leader 94,000.
- Yahoo: 209 pts, 4th of 14, final. 1st 219, 2nd 217, 3rd 213. Still 12 points dropped.

**Differences (judged on pre-kickoff information)**
- Third bet, card BYU +2.5 vs entered Cleveland +3.5: the card was better. BYU was a 1.5-point market favorite and the pool was giving it 1.5 points; the card had it at 60% to cover. The card's page had Cleveland at 46% at the pool line, before line points; one line point crosses 3, which makes it roughly a coin flip (my estimate, not a card number). The result agreed, and this swap was $3,210 of the $4,410 gap. BYU also locked at 7:00pm Friday, 31 minutes after the card was posted. Not confirmed: whether he saw it in time.
- App State stake and line points, card $2,940 with 2 line points vs entered $1,740 with 1: the card was better if its 62% was right, because the 2x rule lets the biggest bet go on the best number. It cost $1,200 of the gap. The line points didn't matter in a 35-point win.
- Tennessee line points, card 1 vs entered 2: no real difference. It was the required Big Game and close to a coin flip (54% on the card). It lost outright, so no number of line points would have saved it.

**Process vs outcome**
- Good decision that won: BYU. The pool line was 3 points off the market, and that gap was visible before kickoff. Tennessee was a near coin flip that the rules required, and it lost by 1.
- Card vs entries: his two changes (Cleveland for BYU, a flatter stake on App State) cost $4,410 against the card. With the card he'd have $10,300 and be about #7. It's one week and three bets, so it's thin evidence about his judgment. What repeats is the method: a pool line well off the market beats a line that matches it.
- Lesson: post the card well before the first game it uses locks. The Wednesday card's Alabama and Chargers bets had already locked when Friday's rerun went up, and the new BYU pick left him 31 minutes to act. No change to how picks are made.

**Next: BTO week 16 (Dec 24-28), the last regular-season week**
- 16 games are posted and saved for tonight's draft; nothing was picked on the site when read. Bets are due Fri Dec 25, 8:00pm CT, but two games lock Thursday (San Diego State @ UNLV 6:00pm, Texans @ Eagles 7:15pm) and three lock Friday from noon.
- One Bet mode: the site requires one bet of the whole $5,890 with 4 line points. The top 12 make the playoffs; a win puts him at $11,780, a loss at $0.

## Week 17 (CFBD 17, BTO's own "Week 16", Dec 24-28) — graded Wed Dec 30, 2026
The Tuesday 8pm run started late, Wed 6:31pm. BTO and Yahoo were read read-only in Michael's Chrome. The CFP pool site was signed out, so it wasn't read; that pool is over and had no games. Only BTO had games. The card changed during the week: Detroit on Wednesday, Thursday and early Saturday, then James Madison on Saturday's automatic backup card (1:06pm). The grader scores the last card posted.

**Records (card vs entered)**
- BTO card (last posted): 1-0, net +$5,890. James Madison -0.5 (4 line points) won 31-17 over Pittsburgh.
- BTO entered: 1-0, net +$5,890. Detroit -1.5 (4 line points) won 17-10 over the Giants. This was also Thursday's FINAL card.
- CFP and Yahoo: no games; both seasons are over.

**Standings**
- BTO: $11,780, #8 of 49 (was #14). He made the 12-player playoffs as the #8 seed. The last playoff spot had $9,410, #13 had $8,150, and the leader finished with $21,900. Regular-season prize money went to the top 4.
- CFP: not read (signed out). It was 0 pts, out, at the last read on Dec 23.
- Yahoo: 209 pts, 4th of 14, final. 1st 219, 2nd 217, 3rd 213. Still 12 points dropped.

**Differences (judged on pre-kickoff information)**
- Entered Detroit -1.5 vs last card James Madison -0.5: entering Detroit was right on what he had in time. Thursday's card gave Detroit 63% to cover and James Madison 66%, too small a gap to switch under the toss-up rule. By Saturday the market had moved to James Madison -11.5 against the pool's -4.5 and the card had it at 77%, a real edge. That card went up at 1:06pm, 6 minutes after James Madison kicked off and after Friday's 8:00pm deadline, so he couldn't have used it. Both bets won, so it cost nothing.

**Process vs outcome**
- Good decision that won: Detroit. The market had it at -6, and the line points took the pool line from -5.5 to -1.5, past the key number 3. It won by 7, so it would have covered the pool's -5.5 even without them. At 63% it still loses more than 1 time in 3, and a loss would have meant $0 and no playoffs.
- Card vs entries: no value added or lost. He entered Thursday's final card exactly, and it paid the same as the later pick. One bet says nothing about whose judgment is better.
- Lesson: a card posted after the deadline shouldn't change the pick. The backup card swapped in a game that had already started, which can only confuse. The backup should hold the last card once BTO has locked. Not fixed in this run.

**Next: BTO playoffs, round 1 (locks Thu Dec 31, 8:00pm CT)**
- #8 vs #9, best of 5, no wagers and no line points. Each player ranks the same five games and picks a side on each: Iowa @ Notre Dame (-9.5), Texas (-3.5) @ Wake Forest, Seahawks (-3.5) @ Panthers, Broncos (-2.5) @ Patriots, and the Texas-Wake Forest total (45.5). He chooses 1st, 3rd and 5th.
- Nothing was ranked when read Wed ~6:40pm. If only one player submits, that player gets all five preferred sides.
- The games are saved for tonight's 9pm draft, the last scheduled card before the lock. The card builder only sizes wagers, so the draft has to rank these five by hand.
