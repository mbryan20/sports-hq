# Misses replay 2026 (Pass 1)

Started Thu Dec 3 2026 by the spare-time job (backburner item 4h, Michael's Dec 2 ask: find what could and should have been factored in beyond the betting line). Research and tests only: no live card, model or rule was changed.

Sources: `picks/data/postmortem/2026-w08..w13.json` (graded card picks), `picks/data/model_log/2026-w10..w13.json` (our model's and the market's win chance, Yahoo only), CFBD game results (cached, read Dec 3 ~9:30am CT). Week 8 has no graded picks (0-0 in all pools). Weeks 9 and 14 have no model log.

## 1. How much the Yahoo card just follows the market (weeks 10-13, 100 graded picks)

| Measure | Value |
|---|---|
| Picks on the market favorite | 96 of 100 |
| Mean gap, our win chance vs market's | 5 points; 59 of 100 within 5 |
| Wins | 68 (model expected 68.3, market 69.1) |
| Brier score (lower = better) | model 0.213, market 0.208 |

So the card is the market with small nudges, and the nudges made it slightly worse, not better. This backs Michael's complaint: the model leans on the line.

Split by which way the model nudged:

| Model vs market | Games | Won | Model expected | Market expected |
|---|---|---|---|---|
| Model MORE sure than market (5+ pts) | 17 | 12 | 12.0 | 10.7 |
| Model LESS sure than market (5+ pts) | 24 | 17 | 13.7 | 16.1 |
| Within 5 pts | 59 | 39 | 42.7 | 42.4 |

- Lead (CANDIDATE, not an edge; 41 games, one season): when our stats disagree by lowering the favorite's chance, the favorite still won 71% (market said 67%, we said 57%). Our "fade" signal is the wrong way round or noise. When our stats raise the favorite, they matched results (12 of 12.0).
- Test for Pass 2: same split on the 2023-2025 backtest (picks/backtest), out of sample, with counts and a 95% interval. If "model below market" keeps losing to the market, drop the downward nudge (cap the blend at the market when the model is lower).
- **Pass 2 (done Dec 3, same day): out-of-sample check on 2026 weeks 1-8** (`picks/backtest/2026_w1-8.json`, 444 FBS games, market = closing line, the model's own chance, read Dec 3):

  | Model vs market (on the favorite) | Games | Favorite won | Model said | Market said |
  |---|---|---|---|---|
  | Model LOWER by 10+ pts (5+ after the 50/50 blend) | 117 | 75.2% (±7.8) | 50.8% | 73.3% |
  | Model HIGHER by 10+ pts | 63 | 63.5% (±11.9) | 81.5% | 65.1% |
  | Within 10 pts | 264 | 78.0% (±5.0) | 76.1% | 75.9% |

  Result: in weeks 1-8 the market was closer in BOTH directions; in weeks 10-13 the "higher" bucket held (17 games) but that does not survive the larger sample. Our stats model adds no straight-up information beyond the line (Brier weeks 1-8: model 0.195, market 0.168, blend 0.176). So "lean less on the line" is the wrong fix: the line is the better number. A real edge has to come from what the line can't know yet (late QB and injury news) or from pool strategy (only 1st pays in Yahoo: pick low-ownership upsets on purpose when we're behind), not from our season stats. Status after the independent challenger (Opus, fresh, saw only the claim and the data; full write-up in misses-replay-2026-challenger-pass2.md): **WEAKENED, core HELD.**
  - HELD: numbers reproduce; no data leakage (ratings use only earlier weeks); bootstrap 10,000x: model worse than market by 0.028 Brier (95% 0.015 to 0.041), the 50/50 blend also worse by 0.0085 (0.002 to 0.015); best weight on the model = 0. Same answer against the OPENING line (Brier 0.169 vs 0.195), so it is not just "the closing line knows more".
  - WEAKENED: "both directions" fails on the live weeks 10-13 (model-higher: 11 of 15 won, model 11.5, market 9.4); too small to call (p 0.28). Our model does predict which way the line moves (56% of 399 moved games, p 0.014): it carries information, but the market has it by kickoff. "Late news or pool strategy are the only routes" was never tested.
  - Challenger's rule changes (for the plan list, not applied): Yahoo model weight 0 to 0.1 (now 0.5); stop requiring our stats model's signal to pick an underdog; log the line at pick time and at kickoff; benchmark our model against one public system (The Prediction Tracker, read Dec 3) on the same games.
- The 59 near-agreement games won 39 vs ~42.5 expected: about 3.5 wins short. Either bad luck or something both missed; the tag table below is meant to tell which.

## 2. Every lost pick, weeks 9-13 (48)

Model/market = our and the market's win chance for our side (Yahoo straight-up only). BTO and CFP are against the spread.

### Weeks 9-11 (helper read Dec 3)

Read Dec 3, 2026. Every source below was opened that day (WebFetch); the date shown is the page's own date. "(y)" = public before kickoff, "(n)" = only known during or after the game. "Not confirmed" = I could not open a page that settles it.

| week | pool | game | our pick | final | tags (knowable y/n) | one-line why | source link(s) + date read |
|---|---|---|---|---|---|---|---|
| 9 | cfp | Auburn @ Ole Miss | Auburn +13.5 | Ole Miss 45-15 | NONE-VARIANCE; MATCHUP (n) | Within 17-15 in Q3, then Ole Miss scored 28 straight; Auburn ran for only 63 yards and gave up 487. No injury or late news in the recap. A fumble is mentioned only in a search summary: not confirmed | [abc3340, Oct 31 2026](https://abc3340.com/sports/auburn-university/tigers-run-out-of-gas-run-into-trinidad-in-45-15-loss-to-ole-miss-auburn-rebels); read Dec 3 |
| 9 | yahoo | Baylor @ UCF | UCF | Baylor 41-9 | COACHING (y); QB-NEWS (y); MOTIVATION (y); KEY-INJURY (n) | Baylor fired Aranda that week, so this was the interim coach's first game. UCF started backup Jenkins (Barnett out 5 games, hamstring) and was coming off the BYU upset (letdown spot). Jenkins got hurt in Q3 | [theScore, game Oct 30 2026](https://www.thescore.com/ncaaf/news/3639995/baylor-clobbers-ucf-in-1-st-game-since-coaching-change); read Dec 3 |
| 9 | yahoo | Connecticut @ Air Force | Connecticut | Air Force 35-26 | MATCHUP (y) | Triple option ran 74 times for 366 yards and kept the ball. UConn came back to 28-26, then a 2-pt try failed and Air Force drained 12 minutes | [WFSB, Oct 31 2026](https://wfsb.com/2026/10/31/huskies-comeback-falls-short-ground-pound-loss-air-force); read Dec 3 |
| 9 | yahoo | Clemson @ Florida St. | Florida St. | Clemson 36-24 | KEY-INJURY (y); TURNOVERS (n); COACHING (n) | Top rusher Kromah was ruled out for the season Oct 18; FSU ran 29 times for 65 yards. Daniels threw 3 INTs and fumbled. Norvell was fired the next day | [Bay News 9 recap, Oct 31 2026](https://baynews9.com/fl/tampa/sports/2026/11/01/tait-reynolds-scores-3-touchdowns-in-clemson-s-36-24-win-over-florida-state); [Bay News 9 Kromah, Oct 18 2026](https://baynews9.com/fl/tampa/ap-online/2026/10/18/florida-state-running-back-ousmane-kromah-has-season-ending-surgery-in-loss-to-miami); read Dec 3 |
| 9 | yahoo | Oklahoma St. @ Iowa St. | Oklahoma St. | Iowa St. 51-49 | NONE-VARIANCE | OSU led 49-48 with 53 seconds left. An unsportsmanlike penalty moved the kickoff, and Iowa St. kicked a field goal as time expired | [WOWT, Oct 31 2026](https://www.wowt.com/2026/11/01/konrardy-hits-field-goal-time-expires-lift-iowa-state-past-no-24-oklahoma-state-51-49/?outputType=amp); read Dec 3 |
| 9 | yahoo | Ohio St. @ USC | Ohio St. | USC 30-18 | QB-NEWS (y); TRAVEL-REST (y); WEATHER (rain; forecast not checked) | Sayin was ruled out indefinitely Oct 20, so true freshman Fahey made his first start on the road. Ohio St. had 11 penalties in the rain and fell behind 27-9 | [ABC6, Oct 31 2026](https://abc6onyourside.com/sports/ohio-state-sports/usc-southern-california-trojans-osu-ohio-state-buckeyes-college-football-big-ten-b1g-los-angeles-memorial-coliseum-luke-fahey); [ClickOrlando/AP, Oct 20 2026](https://www.clickorlando.com/sports/2026/10/21/ohio-state-qb-julian-sayin-out-indefinitely-after-injuring-throwing-arm/); read Dec 3 |
| 9 | yahoo | Washington @ Nebraska | Nebraska | Washington 17-10 | TURNOVERS (n) | Colandrea threw 3 INTs, including a 48-yard pick-six. Washington's backup QB led the late go-ahead drive. Nebraska's third straight blown 4th-quarter lead | [WOWT, Oct 31 2026](https://www.wowt.com/2026/10/31/washington-defeats-husker-football-team-halloween-matchup-17-10/); read Dec 3 |
| 9 | yahoo | Oregon St. @ Fresno St. | Oregon St. | Fresno St. 38-22 | TURNOVERS (n); WEATHER (rain per search title; not confirmed) | Oregon St. outgained Fresno 450-392 but lost 2 fumbles, failed on 3 fourth downs and gave up 5 sacks | [KPTV/AP, Nov 1 2026](https://www.kptv.com/2026/11/01/jayden-mandal-throws-2-td-passes-josiah-freeman-fresno-state-beats-oregon-state-38-22/); read Dec 3 |
| 10 | bto | Alabama @ LSU | LSU -2.5 (LP 2) | Alabama 31-13 | NONE-VARIANCE; MATCHUP (n) | 17-13 after three quarters. LSU went 0-for-4 on fourth down, threw 1 INT, gave up 4 sacks and was shut out in the 4th. No pre-game news found (Alabama QB Russell's ankle injury happened during the game) | [abc3340, Nov 7 2026](https://abc3340.com/sports/university-of-alabama/alabama-owns-death-valley-from-day-to-night-shuts-out-lsu-in-the-fourth-quarter); [WAFB preview, Nov 6 2026](https://www.wafb.com/2026/11/08/alabama-defeats-lsu-tiger-stadium-31-13/); read Dec 3 |
| 10 | bto | GB @ NE | NE -0.5 (LP 2) | GB 45-27 (file had no score; game Nov 8) | TURNOVERS (n) | 4 NE turnovers (Maye 3 first-half INTs, plus a Stevenson fumble) turned into 21 GB points. All injuries happened during the game | [Chicago Sun-Times, Nov 8 2026](https://chicago.suntimes.com/nfl/2026/11/08/packers-force-4-turnovers-in-45-27-win-over-patriots); read Dec 3 |
| 10 | yahoo | Nebraska @ Illinois | Nebraska | Illinois 24-13 | NONE-VARIANCE; MOTIVATION (y: Nebraska on a 3-game skid, Illinois on a 3-game run) | Nebraska outgained Illinois (426 yards) but lost on a fake-FG trick play and failed fourth downs. No turnovers besides downs | [Huskers.com, Nov 6 2026](https://huskers.com/news/2026/11/6/huskers-fall-at-illinois-24-13); read Dec 3 |
| 10 | yahoo | Oregon @ Ohio St. | Ohio St. | Oregon 41-28 | QB-NEWS (y, both sides); NONE-VARIANCE | Fahey's 2nd start (Sayin out) against Oregon's backup Raiola (Moore out for the season). Ohio St. led 14-0, then Oregon scored 38 straight, helped by a fake punt | [OPB/AP, Nov 8 2026](https://www.opb.org/article/2026/11/07/oregon-storms-back-from-2-touchdown-deficit-to-hammer-no-11-ohio-state-41-28/); read Dec 3 |
| 10 | yahoo | Penn St. @ Washington | Washington | Penn St. 28-25 | NONE-VARIANCE; QB-NEWS (Williams started after relieving Brown the week before; whether announced before kickoff: not confirmed) | Down 28-6 at the half, Washington shut Penn St. out after the break but fell 3 short | [Field Level Media, Nov 7 2026](https://fieldlevelmedia.com/ncaaf/penn-state-builds-big-lead-then-holds-on-to-win-at-washington/); read Dec 3 |
| 10 | yahoo | Alabama @ LSU | LSU | Alabama 31-13 | NONE-VARIANCE; MATCHUP (n) | Same game as the BTO row: 0-for-4 on fourth down and shut out in the 4th | [abc3340, Nov 7 2026](https://abc3340.com/sports/university-of-alabama/alabama-owns-death-valley-from-day-to-night-shuts-out-lsu-in-the-fourth-quarter); read Dec 3 |
| 10 | yahoo | UCF @ Kansas | Kansas | UCF 33-32 | NONE-VARIANCE; QB-NEWS (Barnett back from injury for UCF; pre-game status not confirmed) | Kansas scored 25 straight to lead 32-27, then UCF scored the winning TD with 3 seconds left | [Fox Sports/AP, Nov 7 2026](https://www.foxsports.com/articles/cfb/piening-scores-late-touchdown-as-ucf-stuns-kansas-3332); [CBS recap page, Nov 7 2026](https://www.cbssports.com/college-football/gametracker/NCAAF_20261107_UCF@KANSAS/); read Dec 3 |
| 10 | yahoo | Michigan St. @ Michigan | Michigan | Michigan St. 15-6 | TURNOVERS (n); MOTIVATION (y: rivalry, 3-6 MSU); MATCHUP (y: Michigan's weak offense and kicking, 5 missed FGs in 3 games) | Michigan lost 4 turnovers (2 INTs, 2 fumbles), gave up 5 sacks and missed another FG. MSU's QB returned from injury (when that was announced: not confirmed) | [WXYZ/AP, game Nov 7 2026 (page undated)](https://www.wxyz.com/sports/michigan-state-makes-5-field-goals-forces-4-turnovers-and-has-5-sacks-in-15-6-win-over-michigan); read Dec 3 |
| 10 | yahoo | Air Force @ Army | Army | Air Force 24-21 | MATCHUP (y); MOTIVATION (y: Commander-in-Chief's Trophy) | Air Force out-rushed Army 260-182 and held the ball for 11 of the last 15 minutes. Army's last drive went 2 yards | [BVM Sports, Nov 8 2026](https://bvmsports.com/2026/11/08/air-force-rallies-past-army-football-24-21-at-michie-stadium/); read Dec 3 |
| 10 | yahoo | Oklahoma @ Florida | Florida | Oklahoma 23-7 | QB-NEWS (y); COACHING (y); TURNOVERS (n) | Florida QB Jones was making his 2nd start (10-of-22). Oklahoma had just fired its OC, with Witten calling plays. Florida threw an end-zone INT on 4th-and-3 | [News4Jax/AP, Nov 8 2026](https://www.news4jax.com/sports/2026/11/08/oklahoma-throttles-no-25-florida-for-a-23-7-victory/); read Dec 3 |
| 10 | yahoo | Fresno St. @ Utah St. | Fresno St. | Utah St. 17-10 | NONE-VARIANCE | A coin flip (51%). Fresno ran for 16 yards and didn't score a TD until 1:30 left | [Fox13 Utah, page undated (image file says Nov 7)](https://www.fox13now.com/sports/utah-state-aggies/utah-state-keeps-fresno-state-out-of-the-end-zone-until-late-in-the-game-wins-17-10); read Dec 3 |
| 11 | cfp | Oregon State @ Boise State | Boise State -13.5 | Boise 46-41 (no cover by 8.5) | TURNOVERS (n); QB-NEWS (y; favored Boise); MOTIVATION (y: host spot at stake) | Boise won but didn't cover. Oregon St. backup Murphy threw for 396 yards, and a 58-yard pick-six gave the Beavers an early lead | [OPB/AP, Nov 15 2026](https://www.opb.org/article/2026/11/15/no-17-boise-state-outlasts-oregon-state-46-41-to-wrap-up-host-spot-in-pac-12-title-game/); read Dec 3 |
| 11 | yahoo | Tennessee @ Texas A&M | Texas A&M | Tennessee 22-7 | NONE-VARIANCE; TURNOVERS (n) | A coin flip (market 50%). A&M had 179 yards, a roughing penalty extended a Tennessee TD drive, and 2 late INTs | [Fox 26, Nov 14 2026](https://www.fox26houston.com/news/early-lead-fades-texas-am-falls-22-7-tennessee); read Dec 3 |
| 11 | yahoo | Florida St. @ Pittsburgh | Pittsburgh | Florida St. 16-10 | QB-NEWS (y); COACHING (y); TURNOVERS (n) | Pitt started a freshman 3rd-stringer (his 2nd start: Geriner hip, Heintschel out for the season). FSU was 2-0 under its interim coach. A tipped INT set up the only TD | [theScore, game Nov 13 2026](https://www.thescore.com/ncaaf/news/3654650); [Bay News 9 Norvell fired, Nov 1 2026](https://baynews9.com/fl/tampa/news/2026/11/01/mike-norvell-fsu-football-fired) (search title only); read Dec 3 |
| 11 | yahoo | Houston @ Colorado | Houston | Colorado 42-32 | TRAVEL-REST (y: Friday at altitude); MOTIVATION (y: Sanders on the hot seat) | Houston led 20-7, then Colorado scored 28 straight with 4 TDs of 32+ yards. 1 Houston INT | [theScore, game Nov 13 2026](https://www.thescore.com/ncaaf/news/3654723); read Dec 3 |
| 11 | yahoo | Wisconsin @ Maryland | Wisconsin | Maryland 24-21 | QB-NEWS (y, late: favored Wisconsin); COACHING (y); TURNOVERS (n) | Maryland's starter was ruled out the morning of the game, but backup Williams went 21-of-23. Interim coach since Oct 21. Late Wisconsin fumble on a sack; Maryland FG with 29 seconds left. Market liked Wisconsin more than our model did (73% vs 60%) | [Fox Baltimore, Nov 14 2026](https://foxbaltimore.com/sports/sports-unlimited/with-backup-qb-maryland-football-wins-2nd-straight-under-interim-coach); [Heavy, updated Nov 14 2026 1:39pm](https://heavy.com/sports/college-football/why-malik-washington-isnt-playing-today-maryland-qb/); read Dec 3 |
| 11 | yahoo | Wake Forest @ SMU | SMU | Wake 49-7 | NONE-VARIANCE; QB-NEWS (y: Wake's Lopez had a knee injury the week before, then played) | Wake led 42-0 at the half and outgained SMU 535-275. Note: our model gave SMU only 40%, yet SMU was our pick | [WBTV/AP, Nov 14 2026](https://www.wbtv.com/2026/11/15/gio-lopez-leads-no-11-wake-forest-49-7-rout-no-25-smu-7th-straight-win/); read Dec 3 |
| 11 | yahoo | Georgia Tech @ Clemson | Clemson | Georgia Tech 20-6 | QB-NEWS (n: Reynolds hurt on the 1st drive); MATCHUP (y: Clemson last in ACC offense); COACHING (y: GT fired 4 staff the week before) | GT ran for 269 yards. Clemson was down to its 3rd QB and lost 7 fumbles (GT recovered none) | [Live 5/AP, Nov 14 2026](https://www.live5news.com/2026/11/14/haynes-georgia-tech-run-first-win-clemson-since-2008-saturday-20-6/); read Dec 3 |
| 11 | yahoo | Arizona St. @ UCF | UCF | Arizona St. 26-13 | TRAVEL-REST (y, day-of: favored UCF); TURNOVERS (n); MATCHUP (n) | ASU landed about 4 hours before kickoff after a ground stop and still won. UCF ran for 54 yards and lost a strip-sack fumble before the half | [azfamily, Nov 14 2026](https://www.azfamily.com/2026/11/15/asu-overcomes-wild-travel-obstacles-beat-ucf-26-13/); read Dec 3 |
| 11 | yahoo | Florida @ Kentucky | Kentucky | Florida 21-14 | QB-NEWS (Philo back as starter after his Oct 31 benching; whether announced before kickoff: not confirmed); TURNOVERS (n) | Philo ran for 102 yards. A Kentucky fumble at its own 30 set up a TD, a holding call in the end zone gave up a safety, and Kentucky ran for only 61 yards | [Local12/AP, Nov 14 2026](https://local12.com/sports/uk-wildcats/no-13-kentucky-drops-second-straight-game-loses-to-florida-21-14); read Dec 3 |
| 11 | yahoo | Texas @ LSU | LSU | Texas 22-21 | NONE-VARIANCE | LSU led 21-10, picked off Manning (3 INTs per search; 2 in the LSU recap) and missed a 38-yard FG. Texas scored the winning TD with 4 seconds left | [LSUsports.net, Nov 14 2026](https://lsusports.net/news/2026/11/14/late-touchdown-lifts-no-6-texas-over-lsu-22-21); read Dec 3 |
| 11 | yahoo | Texas Tech @ Oklahoma St. | Oklahoma St. | Texas Tech 52-27 | TURNOVERS (n: opening-kickoff return TD, 2 INTs); MOTIVATION (y: letdown after the 51-49 loss) | Down 21-0 early after the 97-yard return. OSU outgained Tech 465-442 but settled for FGs. Note: the market gave OSU 60% against a top-12 team; worth checking that data row | [Fox Sports/AP, Nov 15 2026](https://www.foxsports.com/articles/cfb/no-10-texas-tech-routs-oklahoma-state-5227); read Dec 3 |

#### Patterns

- **QB news touched 12 of 30 losses. In 5 it was public before kickoff and went against our side:** UCF (Baylor game), Ohio St. twice (Sayin was ruled out Oct 20, long before both games, and a freshman started each time), Florida (Jones' 2nd start) and Pitt (freshman 3rd-stringer). In 2 it favored us and we lost anyway (Boise, Wisconsin). 3 are not confirmed, 1 happened during the game (Clemson), and in 1 the injured QB played (Wake).
- **5 of 30 losses came against a team that had just changed coaches, and in all 5 the change was public before kickoff.** Baylor (interim's first game), Florida St. (interim, 2-0, beat our Pitt pick), Maryland (interim), Oklahoma (new play-caller) and Georgia Tech (staff fired). Each time, the team that had just changed beat us. Sharp bettors weigh that "new-coach bump" spot.
- **Turnovers decided about 13 of 30.** Michigan (4), NE (4), Nebraska (pick-six), Clemson (7 fumbles), FSU (3 INTs), Oregon St. twice, and others. None of that is knowable before kickoff: it is the variance share.
- **Option or run-heavy opponents beat us 3 times (Air Force twice, Georgia Tech).** UConn, Army and Clemson each gave up 260+ rushing yards. That style is public, so it is a matchup flag to weigh before kickoff.
- **About 6 of 30 were coin flips or last-play endings with nothing knowable.** Iowa St. (FG at the gun), Kansas (TD with 3 seconds left), Texas-LSU (4 seconds left), Fresno-Utah St., Tennessee-A&M, Penn St.-Washington. Also, 2 data rows look odd and are worth a check: SMU was our pick at a 40% model chance, and Oklahoma St. at 60% market against #10 Texas Tech.

#### Tag counts (a row can carry more than one tag)

QB-NEWS 12 (5 y and against us; 2 y and favored us; 1 y and neutral; 1 n; 3 not confirmed), TURNOVERS 13 (all n), NONE-VARIANCE 12, MATCHUP 8 (4 y), MOTIVATION 7 (all y), COACHING 6 (5 y), TRAVEL-REST 3 (y; one favored us), KEY-INJURY 2 (1 y: Kromah), WEATHER 2 (rain, forecast not confirmed), LINE-MOVE 0 (NOT CHECKED: no dated line history opened).

### Weeks 12-13 (helper read Dec 3)

All pages were read 2026-12-03. "y" means the fact was public before kickoff and "n" means it was not. Note that the pool's "week 13" NFL games are NFL Week 12: DEN@PIT was played Fri Nov 27 and PHI@DAL on Thanksgiving, Nov 26.

| week | pool | game | our pick | final | tags (knowable y/n) | one-line why | source link(s) + date read |
|---|---|---|---|---|---|---|---|
| 12 | yahoo | Clemson @ Duke | Duke (model .89 / mkt .82) | Clemson 20 - Duke 10 | MATCHUP (y), NONE-VARIANCE | Clemson's defense held Duke to a season-low 247 yards. Clemson had the QB problem (Pearman's first career start, team hit by injuries), which should have helped Duke. Clemson lost the turnover battle 2-1 and still won, so luck isn't the explanation. Duke had also lost the week before. | [Fox Carolina, Nov 21](https://www.foxcarolina.com/2026/11/21/pearman-clemson-defense-power-tigers-past-duke-20-10/) read 12-03 |
| 12 | yahoo | Ohio St. @ Nebraska | Ohio St. (.68 / .60) | Nebraska 31 - Ohio St. 28 | QB-NEWS (y), TURNOVERS (n), TRAVEL-REST (y, road night game) | Freshman backup Luke Fahey made his 4th straight start with Julian Sayin out (throwing arm). OSU had 76 rushing yards and lost 2 turnovers, one of which set up Nebraska's winning drive. Our model was 8 pts above the market: the market priced the backup QB and we did not. | [Huskers.com, Nov 21](https://huskers.com/news/2026/11/21/huskers-upset-no-16-buckeyes) read 12-03. Sayin out / Fahey 4th start: search summary only (SI, Fox Sports pages not opened) |
| 12 | yahoo | Memphis @ Navy | Memphis (.57 / .57) | Navy 38 - Memphis 34 | TURNOVERS (n), MATCHUP (y, option defense), NONE-VARIANCE | Memphis led 34-24 with 12:38 left. Missed tackles let Navy QB Gutierrez run for 241 yards, Memphis threw an end-zone INT, and Navy scored on 4th down with 15 seconds left. It was a coin-flip game at the line. | [WJLA (AP), Nov 21](https://wjla.com/sports/football/navy-scores-with-15-seconds-left-knocks-off-no-24-memphis-38-34) read 12-03 |
| 12 | yahoo | NC State @ Florida St. | Florida St. (.71 / .77) | NC State 28 - FSU 10 | COACHING (y), KEY-INJURY (y) | FSU was playing under interim coach Rick Stockstill after Norvell was fired Nov 1, and its top 4 RBs were out (the No. 5 back started). FSU had 208 yards on its last 10 drives. Both facts were public before kickoff, and both models still had FSU above 70%. | [Bay News 9 (AP), Nov 21](https://baynews9.com/fl/tampa/sports/2026/11/22/cj-bailey--davion-gause-lead-nc-state-to-28-10-win-over-florida-state) read 12-03 |
| 12 | yahoo | UCLA @ Michigan | UCLA (.58 / .62) | Michigan 18 - UCLA 16 (3OT) | TURNOVERS (n), TRAVEL-REST (y, road at Big House), NONE-VARIANCE | UCLA QB Dieffenbach had 3 turnovers (minus-2 margin), then was carted off in overtime and the backup lost it on a 2-pt try. The injury happened during the game, so it was not knowable before kickoff. | [Fox 2 Detroit (AP), Nov 21](https://www.fox2detroit.com/sports/bryce-underwood-lifts-michigan-18-16-win-over-no-4-ucla-3-overtimes) read 12-03 |
| 12 | yahoo | Indiana @ Washington | Indiana (.71 / .73) | Washington 27 - Indiana 24 (OT) | QB-NEWS (Not confirmed pre-game), TRAVEL-REST (y, Bloomington to Seattle), NONE-VARIANCE | Grant Wilson started and was benched for Josh Hoover in the 3rd quarter, the 2nd straight game with a QB switch. Indiana had a FG blocked and missed its OT kick. A post-game piece says Cignetti had declined to lock in a starter, but I did not open it. | [KOMO (AP), Nov 21](https://komonews.com/sports/huskies/washington-upsets-no-6-indiana-27-24-in-overtime-on-tyler-robles-field-goal) read 12-03 |
| 13 | bto | USC @ UCLA (star) | UCLA +6.5 ($1,840) | USC 45 - UCLA 10 | QB-NEWS (y), LINE-MOVE (no move found) | Researched elsewhere: UCLA's starting QB was hurt (Dieffenbach was carted off vs Michigan the week before). Marked "priced" only because the line didn't move. | Not re-researched (per brief). Week-12 injury: Fox 2 Detroit above |
| 13 | bto | DEN @ PIT | DEN -0.5 ($3,680) | Steelers 27 - Broncos 5 | QB-NEWS (y, PIT cut Rodgers about Nov 25), MOTIVATION (y, "rally" spot), TRAVEL-REST (y, Friday game, short week), WEATHER (Not confirmed pre-game; steady rain in game), TURNOVERS (n) | Pittsburgh cut Rodgers two days before the game, so Mason Rudolph played. The Steelers defense scored twice: a Nix fumble recovered by Watt in the end zone and a Ramsey pick-six. Denver scored no TD. Most of the margin came from turnover luck. | [Denver7, game Nov 27](https://www.denver7.com/sports/broncos/inspired-steelers-move-on-from-rodgers-exit-with-cathartic-27-5-win-over-sloppy-broncos); [News Tribune (FLM), Nov 28](https://www.newstribune.com/news/2026/nov/28/steelers-crush-broncos-in-first-game-after-rodgers-release/) read 12-03 |
| 13 | bto | PHI @ DAL | DAL -8.5 ($1,840) | Eagles 39 - Cowboys 38 | QB-NEWS (y, Hurts on IR, Joe Milton started), TURNOVERS (n, blocked-punt TD + 55-yd KR), MOTIVATION (y, division rival on Thanksgiving), TRAVEL-REST (y, both on short week) | Dallas led by 21, then the Eagles scored 22 in the 4th: a blocked punt returned for a TD, a long kickoff return, and a 59-yard FG at the gun. Hurts being out was public and is likely why the line was -8.5. The loss came from special-teams swings. | [CP24 (AP), Nov 26](https://www.cp24.com/news/sports/2026/11/27/jake-elliotts-59-yard-field-goal-with-2-seconds-left-gives-eagles-stunning-39-38-win-over-cowboys/) read 12-03. Hurts on IR: search summary only |
| 13 | cfp | Mississippi State @ Ole Miss | MSU +19.5 (11,904) | Ole Miss 41 - MSU 17 | QB-NEWS (y, MSU starter Kamario Taylor out since Week 5), MOTIVATION (y, Egg Bowl), TURNOVERS (n, INT returned to the 1) | MSU led 10-6 at half and trailed only 20-17 in the 4th. Then the Purchase INT return set up a TD, and Ole Miss scored 21 late. The cover was live until about 10 minutes left. | [theScore (AP), game Nov 27](https://www.thescore.com/ncaaf/news/3668112) read 12-03 (Mississippi Today copy returned 403) |
| 13 | cfp | USC @ UCLA | UCLA +7.5 (11,904) | USC 45 - UCLA 10 | QB-NEWS (y) | Same game as the bto row: UCLA QB injury. | Not re-researched (per brief) |
| 13 | yahoo | UCF @ Colorado | UCF dog (.55 / .46) | Colorado 47 - UCF 28 | MOTIVATION (y: Sanders "last call" finale; UCF already bowl-eligible), WEATHER (y, high wind in Boulder), TURNOVERS (n, 2 INT + safety) | Colorado ran for 306 yards and led 45-7. UCF had nothing to play for, and Colorado was playing for its coach. Our model favored the market's underdog (+9 pts) without any motivation input. | [Bay News 13 / Spectrum (AP), Nov 28](https://mynews13.com/fl/orlando/sports/2026/11/29/colorado-runs-through-ucf-in-47-28-win-as-speculation-swirls-around-deion-sanders--future-in-boulder) read 12-03 |
| 13 | yahoo | South Carolina @ Clemson | South Carolina (.61 / .69) | Clemson 21 - South Carolina 17 | MOTIVATION (y, rivalry), NONE-VARIANCE | South Carolina led 17-7, then Clemson's defense got a 4th-down stop and 3 straight punts. Clemson scored the winning TD with 2 seconds left after a pass-interference call extended the drive. | [Fox Carolina, Nov 28](https://www.foxcarolina.com/2026/11/29/pearman-finds-wesco-with-two-seconds-left-lift-clemson-21-17-victory-over-south-carolina/) read 12-03 |
| 13 | yahoo | Virginia @ Virginia Tech | Virginia Tech (.48 / .56) | Virginia 37 - VT 13 | TURNOVERS (n), MOTIVATION (y, rivalry) | Virginia led only 9-7 at half. A fumble-return TD and a pick-six broke it open. Our own model had VT under 50% while the market had them at 56%. | [WDBJ7, Nov 29](https://www.wdbj7.com/2026/11/29/uvas-defense-turns-turnovers-into-points-37-13-win-over-virginia-tech/) read 12-03 |
| 13 | yahoo | Oklahoma @ Missouri | Missouri (.54 / .53) | Oklahoma 34 - Missouri 31 | TURNOVERS (n, 3 Mizzou giveaways), MATCHUP (y, Mizzou run game 17 for 17), NONE-VARIANCE | Missouri led 20-0, then threw 2 INTs (one returned to the 3), fumbled, and settled for FGs on 4 red-zone trips. It was a coin flip. | [News Tribune, Nov 29](https://www.newstribune.com/news/2026/nov/29/missouris-20-point-lead-disappears-in-34-31-loss-to-oklahoma/) read 12-03 |
| 13 | yahoo | Pittsburgh @ California | Pittsburgh (.79 / .75) | Cal 41 - Pitt 17 | QB-NEWS (y, backup Dailey's 3rd start; Heintschel ACL per search only), TRAVEL-REST (y, East to West coast), MOTIVATION (y, Pitt lost every November game), TURNOVERS (n, 2 pick-sixes) | Pitt arrived on a 1-6 slide with a backup QB. Dailey threw 3 INTs, 2 returned for TDs in the 4th. Our model was 4 pts above a market that already looked too high. | [Field Level Media, Nov 28](https://fieldlevelmedia.com/?p=506572); [Post-Gazette, Nov 28](https://www.post-gazette.com/sports/colleges/pitt/pitt-cal-acc-corey-dailey-64IXXXCXANGXLHA3LVS3QTCOQA/) read 12-03 |
| 13 | yahoo | Washington @ Oregon | Oregon (.82 / .83) | Washington 33 - Oregon 27 (2OT) | KEY-INJURY (y, top 2 RBs hurt, Davison game-time decision), MOTIVATION (y, rivalry), NONE-VARIANCE | Oregon missed the tying extra point, had an OT field goal blocked, and failed on 4th-and-7 in 2OT. Kicking errors decided it. | [OPB (AP), Nov 29](https://www.opb.org/article/2026/11/29/washington-beats-no-14-oregon-33-27-in-2ot-to-leave-ducks-out-of-big-ten-title-game/) read 12-03 |
| 13 | yahoo | Auburn @ Alabama | Alabama (.83 / .83) | Auburn 30 - Alabama 23 | QB-NEWS (y per earlier research), MOTIVATION (y, Iron Bowl) | Researched elsewhere: Alabama QB ankle. | Not re-researched (per brief) |

#### Patterns

- **QB news shows up most.** It appears in 9 of 18 rows (OSU, Indiana, both USC-UCLA rows, DEN@PIT, PHI@DAL, MSU, Pitt, Alabama), and in most of them the fact was public before kickoff. The market mostly priced it. In the yahoo pool our model often rated the team with the QB problem higher than the market did: OSU +8 pts, Pitt +4 pts.
- **Turnovers and special-teams returns decided 9 games** (OSU, Memphis, UCLA@Mich, DEN@PIT, PHI@DAL, MSU, UCF, UVA-VT, Mizzou, Pitt). These are not knowable before kickoff. Defensive or return TDs (pick-sixes, fumble returns, a blocked punt) were the turning point in 5 of them.
- **Motivation and situation were knowable and look unmodeled:** a lame-duck interim coach (FSU), a team already bowl-eligible playing a home side for its coach (UCF at Colorado), a team on a 1-6 slide flying cross-country (Pitt), and rivalry week (5 rows).
- **Close-game variance is large:** 6 losses were by 4 points or fewer, including 3 in overtime (UCLA@Mich, Indiana@UW, UW@Oregon). Those are luck, not model errors.
- **Line moves:** I found no line-move data in any recap, so LINE-MOVE is NOT CHECKED on every row except USC-UCLA, which came from the earlier research.

## 3. What Pass 1 says so far

Totals over 48 losses (a game can carry several tags; from the two tag tables above):

| Tag | Weeks 9-11 (30) | Weeks 12-13 (18) | Public before kickoff? |
|---|---|---|---|
| Turnovers / return TDs | 13 | 10 | never |
| QB news (injury, backup, benching) | 12 (5 public and against us) | 9 (7 public) | mostly yes |
| Nothing knowable (coin flip, last play) | 12 | 8 | - |
| Matchup | 8 | 3 | about half |
| Motivation (rivalry, letdown) | 7 | 9 | yes |
| Coaching change / interim | 6 (5 public; the changed team beat us all 5 times) | 1 | yes |
| Travel / rest | 3 | 6 | yes |
| Other key injury | 2 | 2 | mostly yes |
| Weather | 2 | 2 | not confirmed |
| Line moved against us | NOT CHECKED | NOT CHECKED | - |

- About 12 of 48 losses had QB news that was public before kickoff and went against our side (backup or freshman starters: Ohio St. twice, Pitt twice, UCF, Florida, Mississippi State, plus UCLA, Alabama and the Hurts and Rodgers NFL games). This is the clearest thing a sharp would have weighed and our card did not. It matches the Dec 2 UCLA replay: the model treats QB news as priced if the line didn't move. **Lead for Pass 3: a "backup or new QB" rule.**
- Coaching changes: in 5 of 5 knowable cases the team that just changed its coach or play-caller beat us (Baylor's interim, Florida St., Maryland, Oklahoma, Georgia Tech). Tiny sample; worth a base-rate test (first game after a coaching change, 2021-2025 CFBD) before believing it.
- About 23 of 48 were turned by turnovers or return scores and about 20 by nothing knowable: roughly half the misses are variance no model avoids. The fix is in the other half.
- Our model rated several teams with known QB trouble ABOVE the market (Ohio St. +8 pts, UCF +9, Pitt +4): the stats are season-long and don't know who is playing QB now. This joins the Pass 2 finding: the model's own disagreements with the line are worse than the line.
- Gaps: line history not checked (no dated line source used); a few "knowable" calls rest on search summaries and are marked "not confirmed" in the rows.

## 4. Next passes (one question each, 60-minute cap, 3 passes with no signal = dead end)

- Pass 2: done Dec 3 (above). 2023-2025 college backtest not on file; weeks 1-8 used instead.
- Pass 3: QB-news rule: re-rate an offense on the expected starter's own games, and treat "questionable after a game-ending injury" as never priced (lead from the Dec 2 USC-UCLA replay).
- Every conclusion goes to a separate fresh challenger before it counts (challenger prompt v3).

## Pass 3 (Dec 4 2026): does a team starting a different quarterback do worse than the line expects? (NFL)

Why: QB news touched 12 of 30 of our weeks 9-11 losses. Script: `picks/backtest/qb_change_test.py` (cached nflverse games, closing spread; rule and the two periods fixed before results were read).

| Team is starting someone other than its regular QB | Games | Average vs line | Covered |
|---|---|---|---|
| 2006-2019 | 970 | -0.91 (±0.83) | 47.9% |
| 2020-2026 | 585 | -0.49 (±1.01) | 50.8% |

- **Result: don't add a "bet against the backup" spread rule.** Betting against them won 52.1%, then 49.2%; break-even is 52.4%.
- Challenger (Opus, fresh, told to break it): WEAKENED. The rule stays out: 30 more variants, none beat 52.4% in both periods. But "the line already includes the news" was too strong.
- **Lead, not a bet:** when a team is missing a clear starter (75%+ of at least 4 earlier starts), it fell 1.84 points short of the line in 2006-2019 (471 games) and 1.43 short since 2020 (300 games). Betting the opponent's moneyline returned +9.8%, then +7.0%; the second could be zero (range -2.8% to +17.0%). It was found by searching, so past games can't prove it. The definition is frozen in the script and only games after Dec 4 2026 count. Judge it at 60+ new games.
- Not shown: college games (no starter names on disk) and news that breaks after a card is made.

## Pass 4 (Dec 4 2026): does a team that changed coaches mid-season beat or miss the line? (NFL)

Script: `picks/backtest/coach_change_test.py`. First game under the new coach: covered 10 of 25 (1999-2014), then 12 of 18 (2015-2026). Games 2 to 4: 59.4%, then 46.5%. **Dead end: the direction flips between periods and the samples are small.** Not sent to a challenger, because there is no rule to defend.

## Pass 5 (Dec 4 2026): the same question for college teams missing their usual quarterback

Script: `picks/backtest/cfb_qb_out_test.py` (CFBD box scores and lines, FBS vs FBS, 2021-2026). "Usual" = led the team in passes in 75%+ of its 4+ earlier games; "out" = threw none that day.

| Usual quarterback out | Games | Average vs line | Covered |
|---|---|---|---|
| 2021-2023 | 247 | -1.16 (±1.90) | 45.5% |
| 2024-2026 | 280 | -1.22 (±1.61) | 46.4% |
| Still favored, all years | 181 | | 41% (75-106) |

- Challenger (Opus, fresh, told to break it): WEAKENED. The numbers reproduce. Betting against these teams won 54.0% (range 49.7 to 58.3), and against the favorites 58.6% (51.3 to 65.5); both ranges dip below the 52.4% break-even. The "still favored" cut was not part of the rule fixed beforehand, and 2026 losses prompted the question, so 2026 isn't a clean check.
- **What it supports:** caution in spread pools (BTO, CFP) about a favorite missing its usual quarterback, most of all the first game he misses. Not a proven bet.
- **Yahoo (picking winners): change nothing.** Favorites without their quarterback won 67.4% of 178 games; the odds said 68.5%.
- "Out" is read after the game, so this can't show the news was public. Where it probably was public, betting against the favorite won 57.8% (range 48.1 to 67.0).
- Week 14 cards (read Dec 4, 12:58am CT; injury research dated Dec 1 to 3): no pick backs a team missing its quarterback.

## Pass 6 (Dec 4 2026): when the market moves after a pool posts its line, is the moved side worth taking?

Scripts: `picks/backtest/line_move_test.py` (college openers as the stand-in for the pool's line, 2021-2026) and `picks/backtest/pool_line_gap_check.py` (the pools' real lines, weeks 9-14 of 2026). The 1.5-point bar was fixed beforehand: it is the live stale-line alert's bar.

| Line moved 1.5+ points | At the old number | At the new number |
|---|---|---|
| 2021-2023 (769 games) | 57.1% | 51.1% |
| 2024-2026 (992 games) | 57.2% | 50.6% |
| The pools' own lines, 2026 (26 games) | 10-15, 1 push | - |

- Challenger (Opus, fresh, told to break it): WEAKENED, core held. Fair size is **55-57%**, and it comes from the extra points, not from the direction of the move. BTO and CFP are scored at even money in our code, so break-even is 50%.
- **The pools' own lines lean the other way (10-15).** If the true rate were 57%, a record that bad has about a 7% chance: too few games to overturn the history, too many to call it confirmed. The pools also post closer to the close, so there are about a third as many chances as the openers suggest.
- **What it supports:** keep the stale-line alert as it is. Judge it again at 60+ real pool games. No card change.
- Not shown: news the market has not priced yet, pools without spreads (Yahoo), and the NFL (5 decided games).

Next: test news the market has not priced yet (needs injury reports with times, then the line before and after). Re-run the two quarterback scripts after the 2027 season starts; only new games count.

## Pass 7 (Dec 4 2026): after a starting quarterback's status changes, how long until the line moves?

Scripts: `picks/backtest/qb_news_timing.py` (our own hourly player snapshots since Nov 6, against the saved hourly lines) and `picks/backtest/second_alert_replay.py`.

- **Not answerable yet.** The snapshots hold 7 times a starting NFL quarterback was ruled out or doubtful (weeks 10-13), but lines were saved only for the 8 or so NFL games a week on the pool cards. One of the 7 overlaps.
- That one: Brock Purdy, Fri Nov 27. Our snapshot had him out at 4:27pm CT. The market went from SF -2.5 (4:07pm) to SF +1.5 (6:07pm). BTO still had SF -3 and closed at 8pm. San Francisco won by 3, so Seattle +3 pushed: no money either way, and one game proves nothing.
- **What it did find: the stale-line alert stayed quiet.** It sends once per game and once a day, and Thursday's small-gap alert had used that game's one. Over weeks 10-14, a rule for late 3-point swings would have added 7 alerts in 170 pool games. Built on branch `backburner/second-line-alert`, not merged: phone alerts need Michael's OK.
- The every-game log (live since Dec 4) now saves the market chance for every NFL game, so this can be re-run with real numbers.
- No challenger run: there is no betting rule here to defend.

## Pass 8 (Dec 4 2026): is the card right about what BTO's 4 line points are worth?

Script: `picks/backtest/line_points_test.py` (closing spreads, so the gain comes from the points alone; tested on 2,278 college games from 2024-2026 and 1,538 NFL games from 2021-2026). The bar was fixed beforehand.

- **Yes, close enough: no card change.** All 4 points on a fair line covered about 61% of college sides and 65% of NFL sides. The card says about 61% and 62%.
- Refitting the key numbers (3, 7, 10...) on older seasons barely lowered the error (college 0.23333 to 0.23328, NFL 0.22633 to 0.22613). It did not pick better: the best single bet of random 16-game slates covered 69.3% with the card's numbers and 65.4% with the refit, over 40 weeks (error bar 12 points either way, so no real difference). It failed the bar.
- Seen after the fact, so a lead and not a rule: college favorites of 3 or less got the least from the points (55.5% of 348 sides, card said 60.9%).
- No challenger run: nothing is being proposed. Dead end for the refit.

## Pass 9 (Dec 4 2026): is an old pool line worth more in bowl games, where players skip and lines move more?

Script: `picks/backtest/bowl_line_move_test.py` (214 bowl and playoff games, 2021-2025; 126 moved 1.5+ points).

- At the opening number the side the market moved toward covered 67% (82-40). The bar set beforehand needed two separate halves; there are no bowl openers before 2021, so it could not be met.
- Challenger (Opus, fresh, told to break it): WEAKENED. Bowl lines simply move further, and the extra points alone give about 60%; regular-season games with moves that size also covered 60%.
- BTO's own line matched the opener in only 4 of 48 college games this year, and about 64% of a big move was already in it. That leaves about **54%** in bowl weeks (history 59%, range 51-68%).
- **What it supports:** keep the stale-line alert on in bowl weeks. No bigger bets, no special bowl rule, no card change.
- Not checked: BTO's past bowl lines, and moves that come after Friday's lock.

## Pass 10 (Dec 4 2026): does a team whose head coach left or was fired before its bowl do worse than the line expects?

Script: `picks/backtest/bowl_coach_left_test.py` (70 teams, 2013-2025, each with a source, in `bowl_coach_left_2013-2025.csv`). The bar was fixed beforehand: 60+ games, betting against these teams wins more than 52.4% in both halves, and the low end of the range is above 52.4% too.

| Team lost its head coach | Games | Covered | Betting against it (range) |
|---|---|---|---|
| Closing line, 2013-2020 | 28 | 50.0% | 50.0% (33-67%) |
| Closing line, 2021-2025 | 31 | 41.9% | 58.1% (41-74%) |
| Closing line, all | 59 | 45.8% | 54.2% (42-66%) |
| Opening line, 2021-2025 (no earlier openers) | 32 | 31.2% | 68.8% (51-82%) |

- **Dead end as a betting rule.** It missed the bar on every count: one game short, no edge in the first half, and a range that includes a coin flip.
- Left for a better job: covered 18 of 45 at the close. Fired: 8 of 13. Both ranges include a coin flip.
- The opener looks better because the line then moved 1.8 points against these teams on average. That is the same thing pass 9 found, and BTO's line is rarely the opener. Not checked: whether each coach's news came before or after the opener.
- Easy to break: adding back the 6 teams left out (a death, a medical leave, changes that began during the season) drops betting against them to 50.8%. Six games where both teams lost their coach were skipped.
- **What it supports:** no card change. Don't fade a team just because its coach left; the stale-line alert already covers a line that moves. No challenger run: nothing is being proposed.

## Pass 11 (Dec 4 2026): in a winner-take-all Yahoo group, is picking every favorite better than mixing in underdogs?

Files: `backtest/yahoo_group_replay.py` (the group's real picks, weeks 1-13; laptop only, no names) and `backtest/yahoo_dog_plan_sim.py` (simulated seasons).
Method: grade every member's saved picks against ESPN finals (all 325 games matched; 11 of 12 totals equal the group's standings, one is off by 2). Then keep everyone's real picks and replay only the games, at fair odds, 20,000-40,000 times.

- **Yes. All favorites gives roughly a 45-60% chance of 1st, against about 26% for the picks he really made.** The first run said 63%; the independent checker cut it: 55% with closing moneylines, 56% with 2021-2025 results (3,723 games), 43% with this season's upset rate. Favorites stayed ahead in every version it ran.
- **What really happened:** all favorites would have scored 207. He has 202; the leaders have 211. So it would not have led this year: underdogs under 7 points won more than usual.
- **Underdogs getting 3 to 7 points are what cost him.** Three a week cuts the chance to 11-22%. One toss-up underdog a week (spread under 3) costs little, 0-8 points of chance.
- **When behind:** add toss-up underdogs once he is about 1 point back for every week left. (The first wording said 2; the checker broke that number.) With one week left and 2 points back it is 4% with favorites and 8% with underdogs.
- **If one rival also plays every favorite, his chance drops to about 32%** (his real picks: 12%).
- Not checked: Yahoo's line at the moment members picked, Yahoo's season tie rule (ties were split), other seasons of this group.
- **What it supports:** for next season and any straight-up bowl pool, the card starts from the favorite in every game. It joins the waiting plan "stop nudging the Yahoo card off the market". No card change now: the Yahoo season ends Dec 5.
