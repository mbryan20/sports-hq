# Improvement queue

Every improvement that has evidence behind it, waiting for Michael's OK. Nothing here is built until its **Decision**
says approved. IDEAS.md stays the place for raw ideas; an idea moves here once someone has evidence for it.

- **Who adds items:** the nightly improvement pass (`ops/tasks/nightly-improvement-pass.md`) from `docs/data/health.json`
  (the nightly model-health job, `shq/health.py`), FEEDBACK.md, IDEAS.md and the monthly review; any session that finds
  something (one item, same format).
- **Who decides:** Michael. Until an approval channel is chosen (`ops/approvals.md`), say "approve Q-003" or "hold Q-005"
  in the Sports HQ intake chat, or edit the Decision line on github.com.
- **Who builds:** a session started for the item once it is approved. When it ships, set Status to `shipped` with the commit;
  the nightly pass sets `verified` once health.json shows the expected change (or `reopened` if it doesn't).

**Status:** `proposed` (evidence, no design yet) → `designed` (the nightly pass drafted a design) → `approved` / `held` /
`rejected` (Michael) → `building` → `shipped` → `verified` / `reopened`. `measuring` = the health job is collecting the
evidence; decide when it reports.

**Fields** (one block per item, keep the labels exactly; the nightly pass and the site parse them):
`### Q-NNN · title`, then Status, Area, Rank, Added, Evidence, Expected impact, Effort (S/M/L), Risk (Low/Med/High),
Measure (the health.json check that should move), Design, Decision.

## Open


### Q-047 · NBA league tabs contradicted themselves: radar "start him" vs "Drop him", a benched shrinking player "kept in the lineup"
- **Status:** shipped (b9ccfcd); follow-up shipped (f9159e2): a "may fade" riser the Waiver adds drop gets the swap on
  the radar ("rise may fade (no teammate's injury behind it); Waiver adds swaps him for X (+N this week)"), not a start
  verdict (Draymond Green, Ball is Life, Nov 10; Michael's call via Claude Ops: may-fade risers stay droppable);
  follow-up shipped (70976c8): Waiver adds swaps never drop a player today's Lineup moves start
- **Area:** `shq/radar.py` (`fades`, `block`'s `keep` and `shrink_ids`, `agree`, bench riser tag), `shq/nba_swaps.py` (drop
  filter, so also the weekly plan's adds), `shq/categories.py` (`build(skip)`, `_starting`), `shq/nba_lineup.py`
  (`start_key` on a move), `shq/advice.py` (chase rebuilt with the radar's shrinking ids; radar verdicts after Lineup moves)
- **Rank:** —
- **Added:** 2026-11-10 by a Sports HQ build session (via Claude Ops)
- **Evidence:** live site Tue Nov 10 (data 23:27Z): Ball is Life's radar said "Obi Toppin … on your bench: start him" while
  Waiver adds #1 said "Drop Obi Toppin"; the weekly plan said "Drop Draymond Green" while the radar had him rising.
  3-Ball BB's chase said "FG% is close. Keep in the lineup: Jarrett Allen" with Allen on the bench and in the radar's
  shrinking list (minutes 28 → 18); the radar said "start him" for Dosunmu, Podziemski and Giddey with Lineup moves empty.
  Nov 26 (lineups.json 04:55Z): still 0 lines with "day-to-day (ESPN:"; nothing new to check.
  Nov 27 (lineups.json 08:08Z): still 0 lines with "day-to-day (ESPN:"; nothing new to check.
  Nov 29 (lineups.json 08:38Z): the first "day-to-day (ESPN:" line since Nov 22 is a streamer, not a radar or lineup
  verdict (3-Ball BB: "Zach Edey (C, MEM, 40% rostered, day-to-day (ESPN: doubtful), next game counted at 25%"); no
  contradiction to check. Stays shipped.
  Dec 6 (lineups.json 09:01Z): 0 lines with "day-to-day (ESPN:"; nothing new to check. Stays shipped.
  Dec 13 (lineups.json 08:16Z): 0 lines with "day-to-day (ESPN:"; nothing new to check. Stays shipped.
  Dec 20 (lineups.json 09:44Z): 0 lines with "day-to-day (ESPN:"; nothing new to check. Stays shipped.
  Dec 27 (lineups.json 09:35Z): 0 lines with "day-to-day (ESPN:"; nothing new to check. Stays shipped.
- **Expected impact:** one answer per player on an NBA tab. A rising player of mine isn't a drop unless the radar says his
  rise may fade; "Keep in the lineup" names only current starters who aren't shrinking; "start him today" only when Lineup
  moves starts him, otherwise "worth a start on his next game day (no game today)", "worth a start next game (today's game
  has started)", "consider starting him if he plays (Q today)" or "consider starting him (no lineup move today: his season
  value doesn't beat a starter who plays today by 1+ value/g)".
- **Effort:** S
- **Risk:** Low (advice text and drop candidates only; a protected riser can mean one fewer swap shown)
- **Measure:** — (one-off)
- **Design:** the rule is in `shq/radar.py`'s docstring. "May fade" for the drop filter is what the radar text says
  (`fades`: no injury behind a jump of under 4 straight games, or the injured teammate behind it is off the report).
  Tests: `tests/test_nba_one_answer.py` (one class per contradiction, plus the whole tab through `advice.build`);
  `tests/test_categories.py` no longer expects a bench player in "Keep in the lineup". The weekly plan's adds are frozen
  from Tuesday's build (`shq/run.py`, not touched here), so its Draymond line changes at the next weekly rebuild.
- **Decision:** bug fix requested by Michael via Claude Ops, Nov 10

### Q-048 · Weekly plan, Today check and league tiles disagreed with the live league page
- **Status:** shipped (be753c1)
- **Area:** `shq/run.py` (`start_sit_lines(fixes)`, `weekly_section(adv)`, `refresh_weekly`, `live_adds`, `add_key`,
  `refresh_digest`), `shq/leagues.py` (`view`'s `proj` sum only), `shq/guillotine.py` (`team_label`, `labels`, `v2_rows`
  names + `sid`), `shq/wrapup.py` / `shq/wrapup_render.py` (guillotine names, chart label width), `shq/health.py`
  (`rec_outcomes` reads `advice.guillotine.model`, `id_lookup`; `shown_cut_odds` knows the new labels), `docs/lib/core.js`
  (Weekly "Tuesday's plan had" note, Today "updated"), `tests/test_live_sync.py`
- **Rank:** —
- **Added:** 2026-11-10 by a Sports HQ build session (via Claude Ops)
- **Evidence:** live site Tue Nov 10 ~5pm CT: the Weekly plan's adds were the 7:02am list (Domo Boswell vs the league
  page's Zvada; Guillotine Shough vs Jordan Love; Stempak Jordyn Tyson vs A.J. Brown/Davante Adams; 3-Ball BB Quenton
  Jackson vs Isaiah Stewart; Ball is Life drop Draymond vs drop Dunn) and its start/sit left out Domo's QB and K bye
  fixes and Stempak's Malik Willis IR fix. The 8am Today check was never updated (Elliott → "best FA Chris Boswell" vs
  Zvada; Stevenson "Questionable: unconfirmed" vs OUT; "start Carson Wentz (11.8 proj)" vs add a free agent): the
  README's "late runs update the tab" only meant a first build after 1pm. Stempak's tile said 172.7 vs a 156.7 headline
  (Willis on IR, proj 16, counted in `lg.proj`). Guillotine teams were "Off with his head" on the league page,
  "damonhawk1" in War Room v2's rival bids and wrap-up War Room lines, and the wrap-up chart cut names at 16 characters.
  Nov 11 nightly pass (partial check): weekly.json adds equal lineups.json `advice.adds` in all 8 leagues (06:50Z),
  and health.json scores the dashboard model's rows again (`dash_rows` n=16, `gd.dash_price_mae` $10.2). Not checked:
  digest items against league fixes, tile totals against the headline. Stays shipped until those are checked.
  Nov 13 (lineups.json 07:49Z): weekly.json adds still equal lineups.json `advice.adds` in all 8 leagues. Digest items
  and tile totals still not checked.
  Nov 14 (lineups.json and weekly.json both 07:07Z): weekly.json adds still equal lineups.json `advice.adds` in all 8
  leagues. Digest items and tile totals still not checked.
  Nov 15 (lineups.json and weekly.json both 09:12Z): weekly.json adds still equal lineups.json `advice.adds` in all 8
  leagues. Tile `proj` equals the starters' sum in all 6 football leagues, but no starter is Out/IR/bye today, so the
  Willis case isn't tested. digest.json is Saturday's (generated 14:02Z Nov 14): its one urgent line (Bro-vid19, move
  Rashid Shaheed out of IR) is that league's only fix now; a same-day check needs a run after today's 8am digest.
  Nov 18 (lineups.json 09:24Z, weekly.json 13:02Z Nov 17): weekly.json adds still equal lineups.json `advice.adds` in
  all 8 leagues. Digest items and tile totals not checked tonight.
  Nov 19 (lineups.json 09:36Z, weekly.json 13:02Z Nov 17): weekly.json adds still equal lineups.json `advice.adds` in
  all 8 leagues. Digest items and tile totals not checked tonight.
  Nov 20 (lineups.json 08:51Z, weekly.json 13:02Z Nov 17): weekly.json adds still equal lineups.json `advice.adds` in
  all 8 leagues. Digest items and tile totals not checked tonight.
  Nov 22 (lineups.json 05:02Z, weekly.json 13:02Z Nov 17): weekly.json adds still equal lineups.json `advice.adds` in
  all 8 leagues. Digest items and tile totals not checked tonight.
  Nov 23 (lineups.json 08:54Z, weekly.json 13:02Z Nov 17): weekly.json adds still equal lineups.json `advice.adds` in
  all 8 leagues. Digest items and tile totals not checked tonight.
  Nov 25 (lineups.json 05:02Z, weekly.json 13:02Z Nov 24): weekly.json adds equal lineups.json `advice.adds` in all
  8 leagues. Digest items and tile totals not checked tonight.
  Nov 26 (lineups.json 04:55Z, weekly.json 13:02Z Nov 24): weekly.json adds equal lineups.json `advice.adds` in all
  8 leagues (2, 2, 3, 1, 1, 2, 1, 1). Digest items and tile totals not checked tonight.
  Nov 27 (lineups.json 08:08Z, weekly.json 13:02Z Nov 24): weekly.json adds equal lineups.json `advice.adds` in all 8
  leagues (1, 3, 3, 1, 1, 1, 1, 2). Digest items and tile totals not checked tonight.
  Nov 29 (lineups.json 08:38Z, weekly.json 13:02Z Nov 24): weekly.json adds equal lineups.json `advice.adds` in all 8
  leagues (1, 3, 3, 1, 1, 1, 1, 1). Digest (05:02Z) "Today: all clear" with 0 urgent items, matching 0 fixes in all 8
  leagues. Tile totals not checked (needs the rendered page).
  Dec 6 (lineups.json 09:01Z, weekly.json 13:02Z Dec 1): weekly.json adds equal lineups.json `advice.adds` in all 8
  leagues (1, 2, 1, 1, 3, 1, 1, 3). Digest (14:02Z Dec 5, updated 03:02Z Dec 6): its one fix item (Bro-vid19, move RJ
  Harvey out of IR) is that league's only fix; the other urgent line is Guillotine's 21% cut risk, not a fix; 0 fixes
  in the other 7 leagues. Tile totals not checked (needs the rendered page).
- **Expected impact:** the Weekly plan keeps its Tuesday framing, but every run its start/sit is the league page's fixes
  then healthy upgrades (up to 3 lines; fixes never cut) and its adds are the league page's adds; Tuesday's moves the live
  list no longer makes (by added and dropped player, not numbers) show as "Tuesday's plan had: …". After the 8am digest,
  each later run rebuilds today's items in place from the same `digest.league_items` the league pages use (title
  recount, "updated <time>"), never pushing; leagues a run couldn't read keep their items. Tile totals count OUT/IR/
  Doubtful/bye/empty starters as 0, like the headline. Guillotine teams read "Team name (username)" on the league page,
  rival bids, trade offers and the wrap-up (chart labels fit up to 32 characters). Model health scores the old model's
  bids again (they had been v2's own rows since Q-044), matched by Sleeper id, else by a Jr./III-blind name.
- **Effort:** S
- **Risk:** Low (display and plan text; no push added, the digest refresh never pushes)
- **Measure:** — (one-off: weekly.json adds = lineups.json advice.adds per league; digest items = league fixes; tile
  `proj` = headline). Health: `dash_rows` counts the model's rows again.
- **Design:** `run.main` passes this run's `league_views` advice to the Tuesday build and to `refresh_weekly` (stale or
  pending views are skipped, so that league keeps its last list); `plan_adds` is set once (`setdefault`). The digest
  refresh runs only when the digest isn't due and `generated` is today (CT), and only rewrites the file when an item
  changed. NBA weekly start/sit and the swap drop rules are unchanged (Q-047's area).
- **Decision:** bug fix requested by Michael via Claude Ops, Nov 10

### Q-051 · NBA pass-3 review: IR fix first, questionable adds, radar protection, chase isn't a move
- **Status:** shipped (886bddc)
- **Area:** `shq/digest.py` (IR line first + urgent in every league, NBA day-to-day label), `shq/nba_swaps.py` (IR-first
  line + room drop, day-to-day discount + status, radar protection by value, "over keeping", whole-year ages),
  `shq/radar.py` (`keep` = shown bench risers, `agree()` verdicts and wording, % rostered wording), `shq/advice.py`
  (`ir_room`, `dedupe_cat_adds`), `shq/nba_values.py` (`play`, `word`), `shq/status.py` (`espn_word`, `play_chance`),
  `shq/nba_games.py` (streamer status), `shq/run.py` (`ADD_RE` reads the IR-first line), `docs/lib/core.js` (chase kind
  only), `tests/test_nba_pass3.py` (new), `tests/test_nba_one_answer.py`, `tests/test_radar.py`
- **Rank:** —
- **Added:** 2026-11-10 by a Sports HQ build session (via Claude Ops), from the pass-3 review (Tue Nov 10 ~6:20pm)
- **Evidence:** live `docs/data/lineups.json` Nov 10 ~6:20pm. (1) Ball is Life: Austin Reaves (ESPN Active, played Nov 8)
  in an IR slot; Fix now said "Lineup is set, nothing to fix", the only mention was a collapsed note, and Waiver adds said
  "Drop John Collins, add Mo Bamba", which ESPN blocks until he moves; Stempak (football) listed an add/drop fix before
  "Move David Montgomery out of IR". (2) 3-Ball BB: Isaiah Stewart (ESPN 5:13p: questionable for Wednesday) shown as
  "+20.0 this week, 3 games" with no tag. (3) Ball is Life radar `keep` held Ryan Dunn (#230, -5.5/g, a starter whose rise
  the page never shows), LaMelo Ball and Ajay Mitchell, so the swaps dropped Collins/Draymond. (4) chase lines counted
  as moves: KPI "Lineup moves 6", layout B "Move 6", layout C "Do now 16", MOVE chip on "Keep in the lineup: Walker
  Kessler" (no game today). (5) Draymond's "may fade" said twice, "Waiver adds swaps him", "worth a start" for every
  bench riser on a no-game day, "1 straight game of it so far" after a 3-game rise, "+1.7 pts in 3 days" for % rostered.
  (6) Stewart "+20.0" in Waiver adds vs "+11.6" in Streamers; Category adds named Jerami Grant for BLK while Waiver adds
  named Mo Bamba. (7) "De'Andre Hunter is 29" (28.9). (8) Giannis "is Questionable" while ESPN's note said probable.
  Nov 11 nightly pass (lineups.json 06:50Z): Ball is Life's first Fix now line is "Move Austin Reaves out of IR …" and
  its add list starts "First move Austin Reaves out of IR (Fix now)". The 3-Ball BB half can't be checked: Isaiah
  Stewart is no longer in its adds. Stays shipped until both halves pass.
  Nov 13 (lineups.json 07:49Z): no NBA add or drop is day-to-day today (0 lines with "day-to-day (ESPN:"), so the
  status half still can't be checked.
  Nov 15 (lineups.json 09:12Z): still 0 lines with "day-to-day (ESPN:", so the status half can't be checked.
  Nov 18 (lineups.json 09:24Z): still 0 lines with "day-to-day (ESPN:", so the status half can't be checked.
  Nov 19 (lineups.json 09:36Z): still 0 lines with "day-to-day (ESPN:", so the status half can't be checked.
  Nov 20 (lineups.json 08:51Z): still 0 lines with "day-to-day (ESPN:", so the status half can't be checked.
  Nov 22 (lineups.json 05:02Z): still 0 lines with "day-to-day (ESPN:", so the status half can't be checked.
  Nov 23 (lineups.json 08:54Z): still 0 lines with "day-to-day (ESPN:", so the status half can't be checked.
  Nov 25 (lineups.json 05:02Z): still 0 lines with "day-to-day (ESPN:", so the status half can't be checked.
  Nov 26 (lineups.json 04:55Z): still 0 lines with "day-to-day (ESPN:", so the status half can't be checked.
  Nov 27 (lineups.json 08:08Z): still 0 lines with "day-to-day (ESPN:", so the status half can't be checked.
  Nov 29 (lineups.json 08:38Z): 1 line with "day-to-day (ESPN:", a 3-Ball BB streamer (Zach Edey, "doubtful ... next
  game counted at 25%"), so the questionable-add format shows; the Ball is Life Reaves fix and 3-Ball BB Stewart
  lines are not in today's data, so the one-off still can't be closed.
  Dec 6 (lineups.json 09:01Z): 0 lines with "day-to-day (ESPN:"; the Reaves and Stewart lines are not in today's data,
  so the one-off still can't be closed.
  Dec 20 (lineups.json 09:44Z): 0 lines with "day-to-day (ESPN:"; Reaves is in Ball is Life's PG slot, so no Reaves
  fix line; the Stewart line is not in today's data. The one-off still can't be closed.
  Dec 27 (lineups.json 09:35Z): 0 lines with "day-to-day (ESPN:"; the one-off still can't be closed.
- **Expected impact:** one answer per player and per action on the NBA tabs. (1) An IR slot ESPN won't allow is the first,
  urgent Fix now line in every league ("...; do this before any add or drop"), and the NBA add list starts "First move
  Austin Reaves out of IR (Fix now): ...; your roster is full, so that takes a drop too: X; then drop ..."; the Fix now
  line and the radar name the same room drop (the weakest bench player the swaps don't already drop). (2) A day-to-day
  add or drop shows "day-to-day (ESPN: questionable), next game counted at 50%" and his next game counts at ESPN's word:
  probable 0.9, questionable 0.5, doubtful 0.25, no word 0.5 (streamers too). (3) Only bench risers the radar shows, not
  "may fade", are protected, and only while their value isn't more than 1.0/g below the weakest other drop (Toppin
  -4.2 vs Dunn -5.5 stays protected; Dunn is a drop). (4) Chase lines are kind "keep": not in any move count; the NBA
  tile's top line is the fix, move or add. (5) "rise may fade (why); the add list below swaps him for X (+N this week over
  keeping him)" once; no-game verdict "worth a start on his next game day" only when his value beats the weakest
  starter's by 1+/g, else "keep him on the bench for now (...)"; "it hasn't lasted 4 straight games yet"; "rostered 2%
  (+1.7% in 3 days)". (6) "+20.0 this week over keeping De'Andre Hunter"; Category adds for a need a swap already helps
  are left out. (7) Whole years. (8) "day-to-day (ESPN: probable)".
- **Effort:** M
- **Risk:** Low (advice text and drop choice only; nothing is sent). Not confirmed: whether ESPN lets you drop a player
  while an IR slot is blocked (the line says the move "takes a drop", not which screen allows it). The play chances are
  set, not fitted.
- **Measure:** — (one-off: the next live Ball is Life tab shows the Reaves fix first and the IR-first add line; 3-Ball BB's
  Stewart line names his status)
- **Design:** see Area. Tests: `tests/test_nba_pass3.py` (one class per item, fixtures only; the core.js feed/tile check
  runs under Node, a source check runs everywhere). Undo: `git revert` the commit.
- **Decision:** requested by Michael via Claude Ops, Nov 10

### Q-027 · B2: no way to sift NBA players inside HQ (still done on FantasyPros)
- **Status:** shipped (02451dc)
- **Area:** `docs/players/index.html` (new), `docs/lib/core.js` (`SHQ.loadFile`, Players links in the ▦ menu and on NBA league
  pages), header links in `docs/index.html` and `docs/lab/b|c|d/`
- **Rank:** —
- **Added:** 2026-11-05 from the claude-audit proposal (item B2)
- **Evidence:** Nov 5: Michael still sifts players on FantasyPros; HQ had no player list to sort or filter.
  Nov 6 nightly pass: still shipped; its data is in place (see Q-026), the Measure is Michael's feedback and FEEDBACK.md has
  none on the Players page yet. Nov 7: still none (FEEDBACK.md holds only the two Oct 31 layout lines). Nov 8: still none.
  Nov 9: still none.
  Nov 10: still none.
  Nov 11: still none.
  Nov 13: still none (the Inbox holds only the two Oct 31 lines).
  Nov 14: still none.
  Nov 15: still none (the Inbox holds only the two Oct 31 lines).
  Nov 18: still none about the Players page (the one new Inbox line, Nov 17 #6, is Domo's draft pick: Q-069).
  Nov 19: still none about the Players page.
  Nov 20: still none about the Players page (the one new Inbox line, Nov 19 #8, is about 3-Ball FB's add lines: Q-072).
  Nov 22: still none about the Players page (no new Inbox line since Nov 19 #8).
  Nov 23: still none about the Players page (no new Inbox line since Nov 19 #8).
  Nov 25: still none about the Players page (no new Inbox line since Nov 19 #8).
  Nov 26: still none about the Players page (FEEDBACK.md unchanged since Nov 19 #8).
  Nov 27: still none about the Players page (FEEDBACK.md unchanged since Nov 19 #8).
  Nov 29: still none about the Players page (FEEDBACK.md unchanged since Nov 19 #8).
  Dec 6: still none about the Players page (FEEDBACK.md unchanged since Nov 19 #8).
- **Expected impact:** the FantasyPros sift inside HQ for both basketball leagues.
- **Effort:** M
- **Risk:** Low
- **Measure:** — (one-off; Michael's feedback on the page)
- **Design:** one static page over `docs/data/players.json` (Q-026), loaded only on this page through `SHQ.loadFile` so the
  dashboard stays light. League tabs; filters: available / mine / other teams, position, health (healthy / injured), minutes
  rising or falling (last 3 games vs before, ±5, the radar's threshold), games this week ≥ and next week ≥, and "Helps in"
  category buttons. Choices: "Helps in" keeps players whose summed value in the chosen categories is above zero and sorts by
  that (a "Fit" column); requiring +0.3 in every chosen category left 0 free agents for AST + 3PM in Ball is Life. Every
  column sorts. Desktop shows each category's per-game number shaded by its value; on a phone (≤760px) the table drops to
  rank, name (with a category heat strip and the minutes arrow), value, this week and games, and a tap opens the full line
  with an ESPN game-log link. The header "Players" pill is hidden at phone width (it wrapped the header to two rows); phones
  reach the page from the ▦ menu or the league page's Players button. Filters are kept per device (localStorage).
- **Decision:** approved 2026-11-05 (Michael, via Claude Ops)

### Q-032 · B5: no NBA lineup push before tip-off when a move is needed
- **Status:** shipped (3ae3a74)
- **Area:** `shq/nba_lineup.py` (new), `shq/run.py` (send before the injury watch), `shq/advice.py` `_moves` (NBA "Lineup
  moves"), `shq/digest.py` (`_fix` ranks by value; NBA lineup items no longer urgent)
- **Rank:** —
- **Added:** 2026-11-05 from the claude-audit proposal (item B5)
- **Evidence:** the 8am digest flagged "no game today → start X" for NBA, but nothing pushed later in the day when injury
  news lands; the NBA tabs had no lineup moves at all (`_moves` returned [] for NBA); bench picks were by points (0.0).
  Nov 6 nightly pass: still shipped. Today's data has the moves (3-Ball 3 "Start X over Y: no game today", Ball is Life 2),
  but whether the push went out can't be checked: no push log yet (Q-015). Nov 7: same; still no push log. Nov 8: same.
  Nov 9: same; still no push log (Q-015).
  Nov 10: same; still no push log (Q-015), so the push count can't be measured.
  Nov 11: same; still no push log (Q-015).
  Nov 13: `state/alerts.json` shows the lineup push went out on 2 days (`nba-lineup:2026-11-08` 20:07Z,
  `nba-lineup:2026-11-11` 21:07Z); days a move was needed with no push still can't be counted without Q-015's log.
  Nov 14: no `nba-lineup:` key since Nov 11 (none for Nov 12 or 13); whether a move was needed those days still
  can't be told without Q-015's log.
  Nov 15: still no `nba-lineup:` key since Nov 11 (none for Nov 12, 13 or 14); can't tell whether one was due without
  Q-015's log.
  Nov 17: `nba-lineup:2026-11-15` went out (with 3 per-move keys), none for Nov 12-14 or Nov 16; whether one was due
  still can't be told without Q-015's log.
  Nov 18: no `nba-lineup:` key for Nov 16 or 17; whether one was due still can't be told without Q-015's log.
  Nov 19: `nba-lineup:2026-11-18` went out (00:07Z Nov 19, with 1 per-move key); none for Nov 16 or 17. Whether one
  was due still can't be told without Q-015's log.
  Nov 20: no `nba-lineup:` key for Nov 19 (the last is `nba-lineup:2026-11-18`); whether one was due still can't be
  told without Q-015's log.
  Nov 22 (state/alerts.json): `nba-lineup:2026-11-20` went out (with 1 per-move key); none for Nov 19 or 21. Whether
  one was due still can't be told without Q-015's log.
  Nov 23 (state/alerts.json): the last `nba-lineup:` key is still 2026-11-20; none for Nov 21 or 22. Whether one was
  due still can't be told without Q-015's log.
  Nov 25 (state/alerts.json): the last `nba-lineup:` key is still 2026-11-20; none for Nov 21-24. Whether one was
  due still can't be told without Q-015's log.
  Nov 26 (state/alerts.json): the last `nba-lineup:` key is still 2026-11-20; none for Nov 21-25. Whether one was
  due still can't be told without Q-015's log.
  Nov 27 (state/alerts.json): the last `nba-lineup:` key is still 2026-11-20; none for Nov 21-26. Whether one was due
  still can't be told without Q-015's log.
  Nov 29 (state/alerts.json): new `nba-lineup:2026-11-27` keys (the first since Nov 20), so the pre-tip push fired on
  Fri Nov 27. Whether one was due on Nov 21-26 still can't be told without Q-015's log.
  Dec 6 (state/alerts.json): the newest `nba-lineup:` key is still 2026-11-29; none Nov 30-Dec 5. Whether one was due
  still can't be told without Q-015's log.
  Dec 13 (state/alerts.json): `nba-lineup:` keys for Dec 10 (none Nov 30-Dec 9 besides that), so the pre-tip push
  fired at least on Thu Dec 10. Whether one was due on the other days still can't be told without Q-015's log.
  Dec 20 (state/alerts.json): `nba-lineup:` keys for Dec 14, Dec 16 and Dec 18, so the pre-tip push fired on those
  days. Whether one was due on the other days still can't be told without Q-015's log.
  Dec 27 (state/alerts.json): `nba-lineup:` keys for Dec 21, Dec 22 and Dec 23 (none Dec 24-26), so the pre-tip push
  kept firing. Whether one was due on the quiet days still can't be told without Q-015's log.
- **Expected impact:** one phone push on days a basketball lineup change is needed, before it locks; nothing on other days.
- **Effort:** S
- **Risk:** Low (read-only; at most one push a day)
- **Measure:** — (one-off: pushes per week, and days a move was needed with no push)
- **Design:** moves for today: (1) a starter with no game, out (ESPN-confirmed status) or an empty slot, filled by the best
  bench player who plays today and fits the slot (`swap.eligible`), by category value; (2) a playing bench player who beats
  a playing starter by 1+ value per game. Push: one a day for both leagues (`push_once("nba-lineup:<date>")`), on the first
  run within 3 hours of the earliest affected tip-off (the hourly laptop kick and the 2h watch loop both land there), and
  only with a move. Choices: the 8am digest still lists NBA lineup fixes but no longer pushes them (one lineup push a day, and
  the pre-tip one sees the latest injury news); an out starter in the push is marked as sent for the injury watch, so it
  isn't pushed twice. Nov 5 live: no moves (no bench player had a game that night).
- **Decision:** approved 2026-11-05 (Michael, via Claude Ops)

### Q-004 · No rival-specific bidding habits
- **Status:** shipped (4fef2c7, built as part of Q-062, Nov 12)
- **Area:** War Room v2 (`model.js` `threats`; since Q-062 `build.py` `rival_model`, `model.js` `bidsAtLeast`)
- **Rank:** — (built inside Q-062; no longer ranked)
- **Added:** 2026-11-03 (Nov 3 slider audit)
- **Evidence:** A rival's predicted bid uses only his boldest past bid share (`MAXPCT`), his need and the player's quality; the
  ladder then corrects league-wide. Some teams win most big claims (CodyRust $150 McCaffrey and $50 Adams in week 1; Aniasin1
  once bid 93% of the FAAB he had left). The ladder holds 165 priced claims, about 10 per team.
  Nov 13: built inside Q-062 (4fef2c7, Nov 12): `build.py` `rival_model` fits each rival's own habit every build (his
  average bid share vs the league's, half-weighted = `scale`; his biggest share so far = `cap`; rivals with 3+ claims)
  and `model.js` `bidsAtLeast` applies them rival by rival. Its Measure scores the old raw estimate and ladder, not
  this, so it can be verified only once Q-064's check exists.
  Nov 18: Tue Nov 17's claims are in (`wr.price_est_mae` $8.1, n=229, was 212), but `shq/health.py` still scores only
  the old ladder, so this still waits on Q-064.
  Nov 19: unchanged (`wr.price_est_mae` $8.1, n=229); still waits on Q-064.
  Nov 20: unchanged (`wr.price_est_mae` $8.1, n=229); still waits on Q-064.
  Nov 22: unchanged (`wr.price_est_mae` $8.1, n=229); still waits on Q-064.
  Nov 23: unchanged (`wr.price_est_mae` $8.1, n=230); still waits on Q-064.
  Nov 24: `wr.price_est_mae` $8.0 (n=232; baseline $9.3), ok; still waits on Q-064.
  Nov 25: Tue Nov 24's claims are in: `wr.price_est_mae` $7.5 (n=252; was $8.0 n=232; baseline $9.3), ok;
  `wr.ladder_cov50` 0.59 (n=252) on watch. Still waits on Q-064 for the model as built.
  Nov 26: no new claims (next waivers Tue Dec 1); `wr.price_est_mae` $7.5 (n=252), `wr.ladder_cov50` 0.59 on watch.
  Still waits on Q-064.
  Nov 27: no new claims (next waivers Tue Dec 1); `wr.price_est_mae` $7.5 (n=252), `wr.ladder_cov50` 0.59 on watch.
  Still waits on Q-064.
  Nov 29: no new claims (next waivers Tue Dec 1); `wr.price_est_mae` $7.5 (n=252), `wr.ladder_cov50` 0.59 on watch.
  Still waits on Q-064.
  Dec 6 (health run 08:55Z): new claims scored: `wr.price_est_mae` $7.2 (n=271, was $7.5 n=252), `wr.ladder_cov50` 0.62
  on watch (target 0.5), `cov80` 0.80. Still waits on Q-064.
  Dec 13 (health run 08:55Z): `wr.price_est_mae` $7.1 (n=292, was $7.2 n=271), `wr.ladder_cov50` 0.64 on watch,
  `cov80` 0.80. Still waits on Q-064.
  Dec 20 (health run 08:55Z): new claims scored: `wr.price_est_mae` $6.7 (n=302, was $7.1 n=292), `wr.ladder_cov50`
  0.64 on watch (target 0.5), `cov80` 0.80. Still waits on Q-064.
  Dec 27: the Dec 26 health run scored `wr.price_est_mae` $6.4 (n=324, was $6.7 n=302), `wr.ladder_cov50` 0.66 (now
  drift; target 0.5), `cov80` 0.81. Tonight's run (health run 08:55Z) lost all three to a download failure (Q-083).
  Still waits on Q-064.
- **Expected impact:** better price estimates when a known big spender needs the player.
- **Effort:** M
- **Risk:** Med (about 10 claims per rival: easy to overfit)
- **Measure:** `wr.price_est_mae`, `wr.ladder_cov50`; for the model as built, Q-064's `wr.rival_cov50` / `wr.rival_brier`
- **Design:** as built in Q-062: warroom/README.md "Nov 12 revamp" (rival-by-rival prices)
- **Decision:** approved 2026-11-12 as part of Q-062 (Michael approved the War Room revamp plan parts 1-3 through Claude Ops)

### Q-067 · "Fixes now" can't be tapped, and lineup moves and adds have no Skip or comment on the site
- **Status:** shipped (ce39e3f, Tue Nov 17 2:28pm CT; FEEDBACK.md Handled, #5)
- **Area:** `docs/index.html` (KPI strip), `docs/lib/core.js` (`S.detail`, `S.clearLine`, `S.feed`, the click handlers,
  `S.drawer`), `shq/cleared.py` and `.github/workflows/clear.yml` (which lines can be cleared), `shq/digest.py`
  (`cleared.drop`), `shq/decisions.py` (Skip from HQ's cards); layouts B-D in `docs/lab/`
- **Rank:** —
- **Added:** 2026-11-16 by the nightly pass, from FEEDBACK.md Inbox (2026-11-15, issue #5)
- **Evidence:** FEEDBACK.md Inbox, "2026-11-15 👎 Dislike · A · Scoreboard · Domo Arigato detail · 402px, dark: \"No where
  to say skip or comment on what I think about something. Also, on the main part if I click on fixes I'd like to be taken
  to some sort of screen or presented with a pop up that shows what needs to be fixed or addressed so I can quickly
  address that and move on.\"" ([#5](https://github.com/mbryan20/sports-hq/issues/5)). Checked in the code Nov 16:
  (1) the "Fixes now" KPI on the main page (`docs/index.html:75`) is a plain `<div class="kpi">` with no link or click
  handler; the fixes only show inside each league's drawer. (2) On a league page only Fix now lines have a button
  (Clear, Q-063, `core.js:339`); Lineup moves, Waiver adds, the Weekly start/sit and trade ideas have none. Skips exist
  only on HQ's own fantasy cards (`docs/data/decisions.json`, `shq/decisions.py`, Nov 14), which the league page lists
  under "You skipped" but can't create. (3) Comments are per tile or per page (👍/👎 and 💬 Feedback,
  `S.fbButtons`), not per line, so he can't say which advice he disagrees with. Michael's only 👎 since Oct 31.
  Nov 18: built as ce39e3f ("Skip/Comment on each suggested fix, move and add; tapping Fixes opens a fixes pop-up
  (feedback #5)": `docs/index.html`, `docs/lib/core.js`, `docs/lib/core.css`). In the code: the Fixes KPI is tappable
  (`docs/index.html:88`), `core.js:274-282` (`skipBtns`, the Fixes list with Clear / Skip / Comment), `:653-660`. It
  works end to end: FEEDBACK.md #6 (Nov 17) came in with spot "Domo Arigato · comment on: Zach Charbonnet (RB) on BYE →
  start Chris Rodriguez Jr.". Differs from the design: Skip opens a pre-filled feedback issue; whether the skipped line
  also leaves the league page, Today and texts on the next build (the Measure) is not confirmed, and the 375-402px tap
  check needs a browser.
  Nov 20: the per-line Comment works again: FEEDBACK.md #8 (Nov 19) arrived with spot "3-Ball FB · comment on: Add
  Malik Washington (WR, MIA, 9.9/gm, value 1,190) for Treylon Burks ..." (queued as Q-072). The Skip half of the
  Measure and the 375-402px tap check are still not confirmed.
  Nov 22: no new feedback since Nov 19 #8; the Skip half of the Measure and the 375-402px tap check are still not
  confirmed.
  Nov 23: no new feedback since Nov 19 #8; the Skip half of the Measure and the 375-402px tap check are still not
  confirmed.
  Nov 25: no new feedback since Nov 19 #8; the Skip half and the 375-402px tap check still not confirmed.
  Nov 26: no new feedback since Nov 19 #8; the Skip half and the 375-402px tap check still not confirmed.
  Nov 27: the Clear path is in use: Clear #9 (Thu Nov 26 17:54Z, "DEF (DEF) empty slot → start Cincinnati Bengals (8.4
  proj)", reason "Done already") is in docs/data/cleared.json until Dec 3, and the line is not in lineups.json
  (08:08Z). No Skip has come in (no FEEDBACK.md line since Nov 19 #8), so the Skip half of the Measure and the
  375-402px tap check are still not confirmed.
  Nov 29: docs/data/cleared.json unchanged (Clear #9, until Dec 3); no Skip has come in (no FEEDBACK.md line since
  Nov 19 #8), so the Skip half and the 375-402px tap check are still not confirmed.
  Dec 6: cleared.json's only Clear (#9) ran out Dec 3 and nothing new came in; no Skip (FEEDBACK.md unchanged since Nov
  19 #8), so the Skip half and the 375-402px tap check are still not confirmed.
- **Expected impact:** one tap from "Fixes now: N" to a list of every fix across leagues, each with its league, Clear
  and a link to that league; Skip (with a reason) and a comment button on every lineup move, add and trade line, so bad
  or already-handled advice leaves every page and the texts the way Clear does for fixes, and his reasons reach the queue.
- **Effort:** M
- **Risk:** Low (display and the existing Clear pipeline; a skipped line hides the next-best one only if the rule
  matches too broadly: reuse the tested matching rule)
- **Measure:** — (one-off: tapping "Fixes now" opens the list at 375-402px; a Skip on a move removes it from the league
  page, Today and texts on the next build; Michael's next feedback on layout A)
- **Design:** `ops/designs/Q-067.md`
- **Decision:** —

### Q-069 · Domo Arigato is out of the race: its page should play for next year's draft pick, not small weekly gains
- **Status:** shipped (67c7403, Tue Nov 17 7:03pm CT, built from Michael's feedback before this pass queued it)
- **Area:** `shq/draft_race.py` (new), `shq/advice.py`, `shq/config.py` (rule 17), `shq/leagues.py`, `shq/run.py`,
  `tests/test_draft_race.py`
- **Rank:** —
- **Added:** 2026-11-18 by the nightly pass, from FEEDBACK.md Inbox (2026-11-17, issue #6) and commit 67c7403
- **Evidence:** FEEDBACK.md Inbox, "2026-11-17 💡 Idea / want · A · Scoreboard · Domo Arigato · comment on: Zach Charbonnet (RB) on BYE
  → start Chris Rodriguez Jr. (5.9 proj) [ESPN, Nov 15 · 402px, dark: \"Note that this league is a dynasty league and
  there is no prize for getting anything worse than 3rd except a worse draft pick. At the same time outright tanking
  looks bad. We should be considering the next years draft picks as part of what we don’t our team is fully out of
  it.\"" ([#6](https://github.com/mbryan20/sports-hq/issues/6)). Built the same evening (67c7403): "Sunday's Best pays
  only the top 3; its rookie draft goes worst record first ... Domo is 2-8 with 4 games left, so the league page now
  says 'Out of the playoff race: draft pick #2 now', leaves out start/sit swaps under 3 pts and pickups that don't add
  250+ dynasty value, and still fixes OUT/bye/empty starters (never a tank)." Nov 18 (lineups.json 09:24Z): Domo's
  headline ends "Out of the playoff race: draft pick #2 now" and its note reads "Out of the playoff race (2-8, winning
  all 4 left only reaches 6 wins; the last playoff seed already has 6). Draft-pick mode ..."; no fixes, no lineup moves;
  2 adds (Corey Kiner for Jaylen Wright, value 959; Reggie Virgil for Tutu Atwell, value 683). Not confirmed: the
  dynasty-value gain of those adds over their drops (the 250 rule). The Inbox line is the intake chat's to move.
  Nov 19 (lineups.json 09:36Z): Domo's matchup line still ends "Out of the playoff race: draft pick #2 now" (`draft`:
  pick 2 of 12, 2-8, 4 games left); no fixes, no moves, `skipped` empty; 2 adds (Tommy DeVito, value 698, for Jalen
  Nailor; Corey Kiner, value 921, for Jaylen Wright). The drops' dynasty values aren't in lineups.json, so the 250 rule
  is still not confirmed.
  Nov 20 (lineups.json 08:51Z): Domo's matchup line still ends "Out of the playoff race: draft pick #2 now"; no fixes,
  no moves. Weekly.json's adds: Tommy DeVito (value 707) for Jalen Nailor, Corey Kiner (value 829) for Jaylen Wright.
  The drops' values still aren't shown anywhere on the page, so the 250 rule can't be confirmed; Q-072 would show them.
  Nov 22 (lineups.json 05:02Z): Domo's matchup line still ends "Out of the playoff race: draft pick #2 now" (2-8, 4
  games left); no fixes, no moves. Adds: Tommy DeVito (value 847) for Jalen Nailor, Corey Kiner (value 873) for Jaylen
  Wright. The drops' values still aren't shown, so the 250 rule can't be confirmed (Q-072).
  Nov 23 (lineups.json 08:54Z): Domo still "Out of the playoff race: draft pick #2 now"; one lineup move, "Start
  Stefon Diggs (13.2) over Mike Gesicki (9.0) at FLEX, +4.2" (over the 3-pt bar). Adds: Tommy DeVito (value 706) for
  Jalen Nailor (+4.6 pts over 4 weeks), Corey Kiner (value 628) for Jaylen Wright (+0.1 pts); the drops' values still
  aren't shown, so the 250 rule can't be confirmed (Q-072).
  Nov 24 (lineups.json): Domo "Out of the playoff race: draft pick #3 now" (3-8, 3 games left; #2 on Nov 23).
  Nov 25 (lineups.json 05:02Z): Domo still "Out of the playoff race: draft pick #3 now" (3-8).
  Nov 26 (lineups.json 04:55Z): Domo still "Out of the playoff race: draft pick #3 now" (3-8).
  Nov 27 (lineups.json 08:08Z): Domo still "Out of the playoff race: draft pick #3 now" (3-8).
  Nov 29 (lineups.json 08:38Z): Domo still "Out of the playoff race: draft pick #3 now" (3-8, "winning all 3 left
  only reaches 6 wins").
  Dec 6 (lineups.json 09:01Z): Domo "Out of the playoff race: draft pick #2 now" (3-9; was pick #3 at 3-8 on Nov 29).
  Dec 13 (lineups.json 08:16Z): Domo "Out of the playoff race: draft pick #3 now" (4-9; was pick #2 at 3-9 on Dec 6).
  Dec 20 (lineups.json 09:44Z): Domo "Out of the playoff race: draft pick #3 now" (4-10; was pick #3 at 4-9 on Dec
  13).
  Dec 27 (lineups.json 09:35Z): Domo still "Out of the playoff race: draft pick #3 now" (4-10).
- **Expected impact:** Domo's page stops asking for small weekly moves that only cost draft position, and its adds are
  dynasty upgrades, while an OUT, bye or empty starter is still fixed (no tanking).
- **Effort:** S
- **Risk:** Low (one league's advice; the fixes for OUT/bye/empty starters stay)
- **Measure:** — (one-off: every run until Domo's season ends shows the pick held now, no start/sit swap under 3 pts and no
  pickup under +250 dynasty value; after week 14, the shown pick matches Sunday's Best's draft order)
- **Design:** as built in 67c7403 (`shq/draft_race.py`; tests `tests/test_draft_race.py`)
- **Decision:** requested by Michael through site feedback #6, Nov 17 (built the same evening)

### Q-002 · Mid-week, War Room v2 ignores games already played
- **Status:** shipped (2f9eaa20, Dec 12; built outside the queue, no Decision recorded)
- **Area:** War Room v2 (`model.py` / `model.js` `proj`)
- **Rank:** — (shipped)
- **Added:** 2026-11-03 (warroom/README.md "Known limits")
- **Evidence:** From Thursday night to Monday, the coming week's projections ignore games already played; only the dashboard
  (`shq/guillotine.py`) locks started games and uses real points. v2's cut risks on Fri-Mon are pre-kickoff numbers.
  Nov 7 nightly pass (code read for the design): nothing is partly built; `model.py` `build()` never fetches the current
  week's matchups. v2 barely rebuilds on game days: the only Thu-Mon slot (6:10am CT daily) ran 6-9.5h late Nov 1-6
  (started 11:54am-3:40pm CT; Sunday Nov 1's 6 minutes before kickoff). The dashboard's stored snapshots gave week 8's cut
  team 1.9% Thursday, 2.3% Sunday 11:57am CT, 96.1% Monday 7:07pm CT, so the gain shows Sunday night and Monday, not
  Sunday morning. No mid-game v2 history is stored (bids.json versions only since Oct 31).
  Nov 13: unchanged; warroom/README.md "Known limits" still lists it after the Nov 12 revamp. Ranked 18 (was 21).
  Nov 29: no new evidence. Ranked 26 (was 25): Q-076 added at 10.
  Dec 13: built by 2f9eaa20 (Sat Dec 12, "War Room cut odds count games already played this week"; `live_week` in
  `warroom/model.py`, `swingOf` in `model.js`, tests in `tests/test_warroom.py`): a started player keeps his slot and
  real points, benched or unowned players in a started game can't help, and a team's swing shrinks to the share of its
  lineup still to play. Replay weeks 1-13: the real cut team was the top pick 6 of 13 times pregame, 11 of 13 on
  Monday morning. warroom/README.md "Known limits" (line 148) still says mid-week projections ignore games played: a
  stale doc line. The Measure (a Sunday-morning `gd.v2_skill`) isn't built, so it stays shipped.
  Dec 20: no new evidence; the Sunday-morning `gd.v2_skill` still isn't built. Stays shipped.
  Dec 27: no new evidence; the Sunday-morning `gd.v2_skill` still isn't built. Stays shipped.
- **Expected impact:** live cut risk on game days from the same model as the bids; a prerequisite for Q-011 (one model).
- **Effort:** M (lock started players at their real points, zero swing for finished games, like `guillotine.entry`)
- **Risk:** Low
- **Measure:** a Sunday-morning version of `gd.v2_skill` (add when built)
- **Design:** `ops/designs/Q-002.md`
- **Decision:** —

### Q-083 · War Room downloads have no retry or saved copy: one 503 blanked tonight's price checks and can fail a bid build
- **Status:** designed
- **Area:** `warroom/nfl.py` (`fetch`), `shq/health.py` (`warroom_prices` caller), `.github/workflows/war-room-v2.yml`,
  `.github/workflows/model-health.yml`, `tests/test_warroom.py`
- **Rank:** 1
- **Added:** 2026-12-27 by the nightly pass, from health.json flag `wr.prices` (error)
- **Evidence:** health.json (08:55Z Dec 27, `sections.warroom`): `wr.prices` error, "Price ladder check failed:
  HTTPError: 503 Server Error: Backend.max_conn reached for url:
  https://raw.githubusercontent.com/dynastyprocess/data/master/files/db_playerids.csv", n=0; `details.prices` null, so
  `wr.price_est_mae`, `wr.ladder_cov50` and `wr.ladder_cov80` are missing tonight (the Dec 26 run had them: $6.4,
  0.66 drift, 0.81, n=324). Code read tonight: `warroom/nfl.py` `fetch` downloads six files (the DynastyProcess id
  map and five nflverse files) whenever its copy in `.cache/warroom` is over an hour old, with one try, no retry and
  `raise_for_status()`, and no stale-copy fallback; neither workflow restores `.cache`, so every GitHub run downloads
  all six fresh. `warroom.build.main` calls the same `model.build` → `Nfl(SEASON)` → `fetch`, so the same 503 during
  the War Room v2 build stops the build before bids.json is written (the workflow then pushes "War Room v2 build
  failed"). By contrast `shq/pv_data.py` `fetch_text` already falls back to a stale copy. Not confirmed: whether any
  War Room v2 build has failed this way (no failed-run record read; the last bids.json commit is Dec 26). Only one
  health run is affected so far (Dec 26's run had the checks).
- **Expected impact:** a passing hiccup at GitHub's raw file server or nflverse no longer costs a night's price checks
  or a guillotine bid rebuild in the last weeks of the season: three tries with a short wait, then the last good copy
  (with its age printed), and only then a failure.
- **Effort:** S
- **Risk:** Low (a stale copy could be up to a day old on a failed refresh; the build prints that it used one)
- **Measure:** — (one-off: no `wr.prices` error in health.json for two weeks; a test where every download fails once
  still builds)
- **Design:** `ops/designs/Q-083.md`
- **Decision:** —

### Q-082 · The swaps health check can't read the "rest of the season" swap lines, so it has judged none since mid-November
- **Status:** designed
- **Area:** `shq/nba_advice_backtest.py` (`parse_swap`, the swap judging and summary), `shq/health.py` (`swaps_checks`,
  `swaps_notes`), `tests/test_nba_advice_backtest.py`
- **Rank:** 2
- **Added:** 2026-12-20 by the nightly pass, own finding from health.json `sections.swaps` (flag `swap.gain`, weak)
- **Evidence:** health.json (08:55Z Dec 20, `sections.swaps`): `swap.gain` −0.44 z per game (n=21) vs floor 0, weak;
  `swap.est_bias` −8.11, `swap.est_err` 13.32; the same numbers on n=21 since Nov 16. Notes: "Week ending 2026-11-22:
  0 swaps", and the same for the weeks ending Nov 29, Dec 6 and Dec 13; 24 shown swaps or pairs "waiting". Yet the tabs
  showed swaps: morning copies of docs/data/lineups.json (git, checked tonight) for 3-Ball BB and Ball is Life had 2
  "Drop … add …" lines on Nov 12, 2 on Nov 18, 2 on Nov 24, 2 on Nov 30, 4 on Dec 5, 0 on Dec 10 and 2 on Dec 16, every
  one the upgrade form ("Drop Corey Kispert (value -6.4/g, 16 min/g), add Isaiah Joe (SG, DET, value -1.3/g, 26 min/g,
  24% rostered): +5.2/g for the rest of the season (helps STL, PTS, 3PM)."), and `parse_swap` parsed 0 of them: it only
  matches "+N this week" / "+N next week". The upgrade form is `shq/nba_swaps.py` `upgrade_line` (Michael's Nov 12 swap
  rules). So the `swap.gain` flag describes only the 21 old-style swaps of Nov 6-15, and the Measure of Q-073 and Q-065
  can't move. Not confirmed: whether the `sources` replay matches upgrades (its notes say it "reproduces 9% of the swaps
  shown").
  Dec 27 (health run 08:55Z, `sections.swaps`): the week ending Dec 20 is judged and again shows "0 swaps" (18
  streamer pairs, +0.81/g); `swap.gain` is still −0.44 on the same n=21 from Nov 6-15; 24 shown swaps or pairs
  "waiting". Ranked 2 (was 1): Q-083 added at 1.
- **Expected impact:** a real verdict on the swaps the basketball tabs show now (rest-of-season upgrades), in their own
  per-game units, and a working Measure for the value-source switch (Q-073) and the "+N" accuracy item (Q-065).
- **Effort:** S
- **Risk:** Low (health job only; advice and pages unchanged)
- **Measure:** new `up.gain`, `up.hit`, `up.bias` (judged at 20+ upgrades); `swap.*` for Nov 6-15 unchanged
- **Design:** `ops/designs/Q-082.md`
- **Decision:** —

### Q-073 · NBA value switch: both trial sources now pass the rule, which checks swaps only; DARKO minutes loses on streamers
- **Status:** designed
- **Area:** `shq/nba_advice_backtest.py` (`ready_sources`), `shq/health.py` (`trial_notes`), `shq/config.py`
  (`NBA_VALUE_SOURCE`), `tests/test_darko.py`
- **Rank:** 3
- **Added:** 2026-11-23 by the nightly improvement pass (own finding from health.json `sections.sources`, and Q-060's
  Verify line: "when the note says ready, tell Michael, then set the line")
- **Evidence:** health.json 2026-11-23 08:55Z, `sections.sources`: "Ready to switch on: darko_minutes, shrunk" (3
  complete weeks, the week ending Nov 22 new tonight). Gate, pooled by swaps: DARKO minutes +1.73/g vs the site's
  −0.07, miss 11.85 vs 11.95 (n=60); shrunk +2.16/g, miss 11.21 (n=43). The rule has no streamer term; pooled from
  `details.weeks` by n_stream, streamer value per game: site +0.47 (n=58), DARKO minutes −0.45 (n=60), shrunk +0.12
  (n=63). Newest week: DARKO minutes swaps −1.42 vs the site's −1.36 and streamers −2.34 vs +0.51; shrunk swaps
  +3.79 vs −1.36, bias +1.07 vs −11.92, miss 11.20 vs 15.20. Caveats in the same section: the replay reproduces 100%
  of the site's streamers but 25% of its shown swaps; shrunk uses tonight's ESPN projection for past mornings.
  Nov 24 (health run 08:55Z): `sections.sources` unchanged (same 3 complete weeks; the next ends Sun Nov 29). Stays 1.
  Nov 25 (health run 08:55Z): `sections.sources` unchanged (3 complete weeks: DARKO minutes swaps +1.73/g n=60, miss
  11.85; shrunk +2.16/g n=43, miss 11.21; site −0.07/g, miss 11.95); the next week ends Sun Nov 29. Stays 1.
  Nov 26 (health run 08:55Z): `sections.sources` unchanged (DARKO minutes +1.73/g n=60, miss 11.85; shrunk +2.16/g
  n=43, miss 11.21; site −0.07/g, miss 11.95); 40 league mornings with a DARKO reading (was 38). Next week ends Sun
  Nov 29. Stays 1.
  Nov 27 (health run 08:55Z): `sections.sources` unchanged (DARKO minutes +1.73/g n=60, miss 11.85; shrunk +2.16/g
  n=43, miss 11.21; site −0.07/g, miss 11.95); 42 league mornings with a DARKO reading (was 40). Next week ends Sun
  Nov 29. Stays 1.
  Nov 29 (health run 08:55Z): unchanged on swaps (DARKO minutes 3 weeks, 60 swaps +1.73/g, miss 11.85; shrunk 43
  swaps +2.16/g, miss 11.21; site −0.07/g, miss 11.95); 46 league mornings with a DARKO reading (was 42). The week
  ending Sun Nov 29 is judged on the next run. Stays 1.
  Dec 6 (health run 08:55Z, `sections.sources`): week ending Nov 29 judged; 4 complete weeks. Shrunk: 61 swaps, +2.13/g
  vs the site's +0.85, miss 9.64 vs 10.04, and the section now says "Ready to switch on: shrunk". DARKO minutes: 82
  swaps, +1.84/g but miss 10.94 vs 10.04, so it no longer passes the miss half. Week ending Nov 29 alone: site +3.00/g
  (n=21, miss 5.58), DARKO +2.15/g, shrunk +2.05/g. Stays 1.
  Dec 13 (health run 08:55Z, `sections.sources`): week ending Dec 6 judged; 5 complete weeks. Shrunk: 81 swaps,
  +1.38/g vs the site's +0.46, miss 10.05 vs 10.32, still the only source marked ready. DARKO minutes: 102 swaps,
  +1.35/g but miss 11.11 vs 10.32 (fails the miss half). The site showed 0 swaps for the third week running (only
  streamers; week ending Dec 6: 22 pairs, −1.24/g). Stays 1.
  Dec 20 (health run 08:55Z): `sections.sources`, week ending Dec 13 judged; 6 complete weeks. DARKO minutes: 124
  swaps, gain +1.35/g vs the site's +0.33, miss 10.72 vs 10.19 (still fails the miss half). Shrunk: 102 swaps,
  +0.93/g, miss 10.07 vs 10.19, "ready" (passes both halves). Week ending Dec 13 alone: site −0.31/g (n=19), DARKO
  +1.38/g (n=22), shrunk −0.78/g (n=21). This item's own Measure (`swap.gain`) can't move until Q-082: the swaps check
  has judged no swap shown since Nov 15. Ranked 2 (was 1): Q-082 added at 1.
  Dec 27 (health run 08:55Z, `sections.sources`): week ending Dec 20 judged; 7 complete weeks. DARKO minutes: 136
  swaps, gain +1.30/g vs the site's +0.15, miss 11.16 vs 11.16 (a tie, so it still fails the miss half). Shrunk: 111
  swaps, +0.87/g, miss 10.63 vs 11.16, "ready". Week ending Dec 20 alone: site −1.51/g (n=12, miss 20.1), DARKO
  +0.74/g (n=12), shrunk +0.16/g (n=9). Ranked 3 (was 2).
- **Expected impact:** the switch Michael pre-approved on Nov 12 (via Q-060) goes to the source that helps both
  streamers and swaps in both basketball leagues, instead of whichever passes a swaps-only rule first; the "+N"
  over-promise (Q-065, `swap.est_bias` −8.11) likely shrinks with it.
- **Effort:** S
- **Risk:** Low-Med (moves every NBA value on the site; one-line rollback)
- **Measure:** `swap.gain` (≥ 0), `swap.est_bias` (within ±3), `stream.edge` (≥ 0.2), first full week after the switch;
  `src.*` keep scoring all three sources
- **Design:** `ops/designs/Q-073.md`
- **Decision:** —

### Q-077 · Kosmonauts runs on Yahoo's API since Nov 25, but the laptop still reads the website and the docs say "pending"
- **Status:** designed
- **Area:** README.md, ROADMAP.md, the laptop daily-sync prompt, `shq/leagues.py` (`YahooLeague` matchup), `shq/wrapup.py`
  (Kosmonauts scores), `docs/data/status.json` job list
- **Rank:** 4
- **Added:** 2026-12-06 by the nightly pass, from reviews/2026-12.md "Ranked improvements" #1 and IDEAS.md "Proposed by
  monthly review"
- **Evidence:** reviews/2026-12.md (Dec 1) Health summary #2: "the Yahoo API went live Nov 25 (`access-live` alert sent
  05:02Z) … The docs still say 'pending', and the laptop still scrapes Yahoo twice a day." Checked Dec 6: README.md:17
  still says "Yahoo API approval pending"; ROADMAP.md:174-175 and :219 still say pending / no score feed; ROADMAP "Next up"
  #3 waits "once the Yahoo API is approved"; status.json (09:01Z) still lists "Kosmonauts roster (laptop, daily)", last
  22:34Z Dec 5; lineups.json (09:01Z) Kosmonauts has `roster_synced` empty (so the API path is in use) but `opp_proj`
  null.
  Dec 20: no new evidence; the laptop still commits "Kosmonauts roster sync from Yahoo website" (202a9fda, Dec 19).
  Ranked 3 (was 2).
  Dec 27: no new evidence; the laptop still commits "Kosmonauts roster sync from Yahoo website" (0130bd2f, Dec 26).
  Ranked 4 (was 3).
- **Expected impact:** one fewer laptop browser job a day; Kosmonauts gets the opponent's projection and real scores and
  W/L in the wrap-up; the docs match what runs; the way opens for Kosmonauts trade ideas.
- **Effort:** S-M
- **Risk:** Low (the 403 fallback to the saved roster stays)
- **Measure:** — (one-off: Kosmonauts `opp_proj` filled; the wrap-up shows Yahoo's score and W/L; status.json has no
  laptop Yahoo read on days the API answers)
- **Design:** `ops/designs/Q-077.md`
- **Decision:** —

### Q-036 · NBA radar flags now trail the old suggestions (`radar.held` drift, `radar.edge` weak)
- **Status:** designed
- **Area:** `shq/radar.py` (`block`, `fit_score`, `send_alerts`), `shq/radar_backtest.py` (`run`, the comparison list),
  `shq/health.py` `radar_health`
- **Rank:** 5
- **Added:** 2026-11-06 by the nightly pass, from health.json flags `radar.held` and `radar.edge` (both drift since the
  Nov 5 16:53Z run) plus a read-only replay of `radar_backtest.run` tonight
- **Evidence:** health.json (Nov 5 18:19Z): `radar.held` 0.77 (17 of 22 flagged free agents kept the bigger role) vs
  baseline 1.0 (n=5, set Nov 3), tolerance 0.15; `radar.edge` 0.15 z per game (flags −2.51 vs the old suggestions −2.66)
  vs baseline 1.32 (n=5), tolerance 0.5, floor 0.0 (still above the floor, so drift, not weak). The Nov 4 runs had 1.0 and
  1.44 on 5 flags; the jump to 22 flags is new mornings with games after them. Tonight's replay (games through period 17):
  25 free agents flagged on 47 mornings, flags −2.53, the old suggestion −3.62, average free agent −5.43, so the edge
  already swung to +0.91 in a day: at this n the check is noisy. The pattern underneath: the flag is minutes only, and 16
  of the 25 projected under −3 z per game in the league's categories even at their new minutes (Larry Nance Jr. −3.62,
  then −8.78 after); that projected value correlates 0.31 with value after. On the later mornings (periods 13-14), the 14
  flag-mornings projected at −3 or better averaged −0.04 after, the 23 below −3 averaged −3.62 (all 37: −2.27). In-sample:
  the earlier mornings (periods 11-12) had only 2 such flags, too few to pick a cutoff. Two more gaps: the comparison list is still "the 3 most-owned free agents"
  (`radar_backtest.run`), which Q-028 (168a299) replaced on the site with value-ranked swaps; and only 3-Ball is checked.
  Nov 7 (Nov 6 17:43Z run): `radar.held` 0.76 (19 of 25) still drift; `radar.edge` back to ok at 1.16 (flags −2.53 vs the
  comparison list −3.69, n=25), as the Nov 6 replay suggested: the edge check is noisy at this n. The low-value flags
  the design gates are unchanged; ranked one place lower (6) because the headline edge recovered.
  Nov 8 (Nov 7 16:39Z run): `radar.edge` is weak for the first time: −0.98 z per game (flags −3.12 vs the comparison list
  −2.14, n=29), below its 0.0 floor, so the flagged free agents did worse than the site's old suggestions; `radar.held`
  0.79 (23 of 29) still drift; across all flagged player-mornings 59 of 84 held (`any_held`), 1 flag added by someone later.
  The edge has gone +0.15, +1.16, −0.98 over three runs: noisy, but now negative at the largest n so far. Ranked 3 (was 6).
  Nov 9 (Nov 8 16:48Z run): worse again. `radar.edge` −2.98 z per game (flags −4.25 vs the comparison list −1.28,
  n=42), weak for the second run and the lowest yet; `radar.held` 0.71 (30 of 42), the lowest yet; across all flagged
  player-mornings 73 of 115 held; 1 flag added by someone later. Edge by run: +0.15, +1.16, −0.98, −2.98 as n went
  22 → 25 → 29 → 42, so the larger the sample, the worse the flags look. Ranked 2 (was 3): radar flags push to the phone.
  Nov 10 (Nov 10 08:55Z run): no better. `radar.edge` −2.96 z per game (flags −4.48 vs the comparison list −1.52,
  n=48), weak for the third run; `radar.held` 0.71 (34 of 48); across all flagged player-mornings 76 of 126 held; 5
  flags were added by someone later (was 1). Edge by run: +0.15, +1.16, −0.98, −2.98, −2.96 as n went 22 → 25 → 29 →
  42 → 48: it has settled near −3 rather than bounced back. Ranked 1 (was 2).
  Nov 10 (Q-045): most of that was the metric (today's ownership in the comparison list, open-ended "after", every
  player-morning counted). On the fixed metric, before Q-045's model fixes: every flag held 0.64 (n=42), edge −0.29
  (n=29); after: shown 0.70 (n=10), every flag 0.63 (n=38), edge +0.34 (n=25). This item's value gate is still unbuilt.
  Nov 11: re-judged on Q-045's metric, as Q-045 asked: `radar.edge` +0.43 (n=30) and `radar.held` 0.70 (n=10), both
  ok, so the low-value flags this gate targets no longer measure as hurting. Ranked 14 (was 1); the design stays ready
  if the edge check turns weak again on the new metric.
  Nov 13 (health run 08:55Z): weak again, on Q-045's metric: `radar.edge` −0.27 z per game (n=42) vs baseline 0.34,
  floor 0.0 (it was +0.43 on n=30 Nov 11). Every flagged free agent: 34 of 51 held (0.67), value −4.23 vs −4.47 for the
  comparison list and −5.73 for every free agent (6 wire mornings). The flags the site shows look fine so far:
  `radar.held` 0.64 (7 of 11, ok vs 0.70) and a shown-only edge of +2.68 (n=5). So the drag is the flags beyond the 4 a
  morning the site lists, which is what this gate trims; 6 flags were added by someone later (was 5). Ranked 5 (was
  14), as the Nov 11 note planned if the edge turned weak again; the design's later-mornings test (edge ≥ 0.5 with ≥ 10
  flags) still decides.
  Nov 14 (health run 08:55Z): worse, weak for the second night: `radar.edge` −0.70 z per game (n=45; was −0.27 on
  n=42) vs baseline 0.34, floor 0.0. Every flagged free agent: `radar.held_all` 0.65 (n=54). The flags the site shows
  still look better: `radar.held` 0.64 (9 of 14, ok vs 0.70) and a shown-only edge of +0.89 (n=8; was +2.68 on n=5);
  3 shown flags were added by someone later. So the drag is still the flags beyond the 4 a morning the site lists.
  Ranked 3 (was 5): two weak nights in a row at the largest n yet, and the radar pushes daily in both leagues.
  Nov 15 (health run 08:55Z): both checks flagged for the first time since Q-045: `radar.held` 0.62 (8 of 13) is on
  watch vs 0.70 (was 0.64, ok); `radar.edge` −0.68 z per game (n=46) is weak for the third night vs baseline 0.34,
  floor 0.0. Every flagged free agent: `radar.held_all` 0.65 (36 of 55), value −4.31 vs the most-owned trio's −4.11
  (`wire_value`, 7 mornings); shown-only edge still +0.9 (n=8); 3 shown and 9 of all flags were added by someone later.
  Ranked 2 (was 3).
  Nov 16 (health run Nov 15 15:54Z, scheduled; no 08:55Z kick today): unchanged: `radar.edge` −0.68 (n=46, weak, floor
  0.0), `radar.held` 0.62 (n=13, watch vs 0.70); shown flags alone +0.9 (n=8). Stays 2.
  Nov 17 (health run 08:55Z): the worst yet. `radar.held` 0.47 (7 of 15 shown free agents kept the bigger role) is
  drift vs 0.70; `radar.edge` −2.64 z per game (n=55; was −0.68 on n=46 Nov 15, −1.87 n=53 Nov 16) is weak for the
  fifth run, floor 0.0. New tonight: the flags the site shows are negative too: shown-only edge −1.4 (n=12; was +0.9 on
  n=8), value −3.47 vs the most-owned trio's −2.38 (`wire_value`, 9 mornings). Every flag: `radar.held_all` 0.60 (38
  of 63), value −4.51. 4 shown and 13 of all flags were added by someone later. So the drag is no longer only the
  flags beyond the 4 shown. Ranked 1 (was 2): the radar pushes daily in both leagues and its shown picks now trail
  the plain most-owned list.
  Nov 18 (health run 08:55Z): `radar.edge` −2.24 z per game (n=59; was −2.64 on n=55) is weak for the sixth run, floor
  0.0. `radar.held` is back to 0.64 (n=14, ok vs 0.70; was 0.47 drift), `radar.held_all` 0.60 (n=60); the shown flags
  alone −0.63 (n=14; was −1.4 on n=12), so the shown picks still trail the most-owned trio. Stays 1.
  Nov 19 (health run 08:55Z): `radar.edge` −2.67 z per game (n=61; was −2.24 on n=59) is weak for the seventh run,
  floor 0.0; the shown flags alone −1.58 (n=14; was −0.63), every flag's value −4.74 vs the most-owned trio's −2.07
  (`wire_value`, 11 mornings). `radar.held` 0.64 (n=14, ok vs 0.70), `radar.held_all` 0.56 (n=61; was 0.60). Stays 1.
  Nov 20 (health run 08:55Z): `radar.edge` −3.31 z per game (n=61; was −2.67 on the same n) is weak for the eighth
  run, floor 0.0; the shown flags alone −2.09 (n=14; was −1.58), every flag's value −4.91 vs the most-owned trio's
  −1.60 (`wire_value`, 10 mornings). `radar.held` 0.64 (n=14, ok vs 0.70), `radar.held_all` 0.57 (n=61). Stays 1.
  Nov 21 (health run 08:55Z): `radar.edge` −3.79 z per game (n=69; was −3.31 on n=61) is weak for the ninth run,
  floor 0.0; every flag's value −5.56 vs the most-owned trio's −0.92 (`wire_value`, 10 mornings); the shown flags alone
  −2.8 (n=16; was −2.09 on n=14). `radar.held` fell to 0.56 (n=16, 9 held; was 0.64 on n=14), on watch vs 0.70;
  `radar.held_all` 0.55 (n=69). Stays 1.
  Nov 22 (health run 08:55Z): `radar.edge` −3.86 z per game (n=66; was −3.79 on n=69: the 14-morning window rolled) is
  weak for the tenth run, floor 0.0; every flag's value −5.65 vs the most-owned trio's −0.61 (`wire_value`, 9
  mornings); the shown flags alone −3.41 (n=15; was −2.8 on n=16). `radar.held` 0.62 (10 of 16; was 0.56) is on watch
  vs 0.70; `radar.held_all` 0.57 (39 of 69); 6 shown and 19 of all flags were added by someone later. Stays 1.
  Nov 23 (health run 08:55Z): `radar.edge` −4.1 z per game (n=66; was −3.86) is weak for the eleventh run, floor 0.0;
  the shown flags alone −3.32 (n=15). `radar.held` 0.60 (n=15; was 0.62) on watch vs 0.70; `radar.held_all` 0.54
  (n=67). Ranked 3 (was 1): no new kind of evidence tonight, while Q-073/Q-065 got their third week.
  Nov 24 (health run 08:55Z): `radar.edge` −2.91 z per game (n=68; was −4.1 n=66), weak for the twelfth run, floor
  0.0; the shown flags alone −2.13 (n=13). `radar.held` 0.69 (n=13; was 0.60) back to ok vs 0.70; `radar.held_all`
  0.57 (n=68). Ranked 4 (was 3): Q-074 added at 3.
  Nov 25 (health run 08:55Z): `radar.edge` −2.53 z per game (n=65; was −2.91 n=68), weak for the thirteenth run,
  floor 0.0; the shown flags alone −2.37 (n=12). `radar.held` 0.67 (n=12) ok vs 0.70 minus tolerance;
  `radar.held_all` 0.57 (n=65). Stays 4.
  Nov 26 (health run 08:55Z): `radar.held` dropped to 0.50 (6 of 12 shown flags held; was 0.67) and is now drift vs
  baseline 0.70 (tolerance 0.15), so both radar checks flag; `radar.edge` −2.08 z per game (n=66; was −2.53 n=65),
  weak for the fourteenth run, floor 0.0; shown flags alone −2.84 (n=12; value −4.37 vs the wire's −1.52);
  `radar.held_all` 0.55 (n=66). Ranked 3 (was 4): two flags on a daily NBA pickup signal, n=66.
  Nov 27 (health run 08:55Z): unchanged from Nov 26 (`radar.held` 0.50 n=12, drift vs 0.70; `radar.edge` −2.08 z per
  game n=66, weak vs floor 0; shown flags alone −2.84 n=12; `radar.held_all` 0.55 n=66). Stays 3.
  Nov 29 (health run 08:55Z): `radar.held` 0.54 n=13 (was 0.50 n=12), still drift vs 0.70 (tolerance 0.15);
  `radar.edge` −2.2 z per game n=70 (was −2.08 n=66), weak vs floor 0; shown flags alone −1.28 (n=13, was −2.84
  n=12); `radar.held_all` 0.56 n=70. 14 mornings replayed, 11 with ownership data. Stays 3.
  Dec 6 (health run 08:55Z): `radar.held` 0.73 n=11 (was 0.54 n=13) is back to ok; `radar.edge` −4.05 z per game n=60
  (was −2.2 n=70), still weak vs floor 0; shown flags alone −2.1 (n=11); `radar.held_all` 0.65 n=60. reviews/2026-12.md
  "Ranked improvements" #3 (Dec 1): stop the daily radar push while `radar.edge` is weak. Ranked 4 (was 3).
  Dec 13 (health run 08:55Z): `radar.edge` −4.01 z per game (n=59; was −4.05 n=60), weak vs floor 0; shown flags alone
  +0.16 (n=8; was −2.1 n=11); `radar.held` 0.88 (n=8) now waiting (under its minimum n); `radar.held_all` 0.66 (n=59).
  Stays 4.
  Dec 20 (health run 08:55Z): `radar.edge` −3.6 z per game (n=47; was −4.01 n=59), weak vs floor 0; shown flags alone
  −1.78 (n=10); `radar.held` 0.60 (n=10) on watch vs 0.70; every flag held 0.74 (n=47). Ranked 4 (unchanged).
  Dec 27 (health run 08:55Z): `radar.edge` −3.48 z per game (n=62; was −3.6 n=47), weak vs floor 0; shown flags alone
  −4.28 (n=17); `radar.held` 0.59 (n=17) on watch vs 0.70; every flag held 0.58 (n=65; was 0.74 n=47). Ranked 5 (was
  4).
- **Expected impact:** fewer, better radar lines and pushes in both basketball leagues: a rising free agent is shown only
  when his new role is worth a roster spot in this league's categories, and the check compares him with what the site
  actually suggests now.
- **Effort:** S
- **Risk:** Low (ideas and at most one push a day per league; a gate can hide a one-category specialist, see the design)
- **Measure:** `radar.edge` (≥ 0.5 z per game with ≥ 10 flags, out of sample), `radar.held` (≥ 0.75)
- **Design:** `ops/designs/Q-036.md`
- **Decision:** —

### Q-074 · Two run loops at once after a game-day handoff: double data commits and a duplicate push
- **Status:** designed
- **Area:** `.github/workflows/run.yml` (Run step: the "another run is looping" check and the handoff), `state/alerts.json`
- **Rank:** 6
- **Added:** 2026-11-24 by the nightly improvement pass (own finding from git history and the `run.yml` run list)
- **Evidence:** Mon Nov 23 (MNF window): run 447 (laptop dispatch 19:02:06Z) reached its time limit and handed off;
  the handoff, run 449 (`github-actions[bot]`, created 00:37:13Z), looped to 03:07:11Z, and scheduled run 450 (created
  00:38:26Z, 73 s later) also looped, to 03:07:14Z. `git log`: 15 pairs of `data:` commits 1-7 s apart from 00:47Z to
  03:07Z (plus the 00:37Z start), e.g. `0f52c1d` 03:07:07Z and `002730d` 03:07:09Z. Both loops sent the same Ball is
  Life free-agent alert: `state/alerts.json` key `espn:nba:184031:w6:espn4066259:fa` written at 01:37:09Z (`f0cb0f0`)
  and re-stamped 01:37:10Z (`d8f1154`), so one piece of news went out twice (Q-049's rule). Cause traced in `run.yml`:
  a run goes one-pass only if another in-progress run was created more than 600 s ago, so a cron or kick that starts
  within 10 minutes of a loop (here, of the handoff) loops too; dispatches and crons are in separate concurrency groups.
  Seen once so far (n=1); the local history only reaches back to Nov 23 23:27Z.
  Nov 25 (GitHub connector): not repeated Tue night. Run 465 (laptop, 19:02Z) handed off to run 467 at 00:37:14Z;
  no scheduled run started within 10 minutes of it, and scheduled run 468 (02:16:55Z) made one pass. One pair of
  `data:` commits 12 s apart (02:17:06Z/02:17:18Z: run 468's pass beside the loop), no alert key re-stamped. Still
  n=1 overlap; the next NFL game day is Thu Nov 26 (three games). Stays 3.
  Nov 26 (GitHub connector): not repeated Wed. Laptop run 478 (17:02Z) looped to 22:37Z and handed off to run 481
  (`github-actions[bot]`, 22:37:11Z-03:07Z); scheduled runs 479 (22:12Z) and 480 (22:25Z) started beside 478 and
  made one pass each (under a minute), scheduled 482 (02:31Z) beside 481 likewise. No two `data:` commits within
  15 s from 14:02Z Wed to 04:56Z Thu (71 commits). Alert keys not checked. Still n=1 overlap; Thu Nov 26 (three
  NFL games) is next. Ranked 4 (was 3): Q-036's second check flagged.
  Nov 27 (git log): not repeated on Thanksgiving (three NFL games). 88 `data:` commits from 12:00Z Thu to 08:00Z Fri;
  the loop committed every 10 min from 13:07Z to 01:27Z, then hourly. No two within 15 s: the closest pairs were 31 s
  apart (18:37:09Z/18:37:40Z) and 40 s apart (00:17:07Z/00:17:47Z), and neither pair touched state/alerts.json. Run
  list not read tonight. Still n=1 overlap (Nov 23) in four evening windows since. Stays 4.
  Nov 29 (git log): Fri Nov 27 (Black Friday NFL game) evening had two `data:` commit pairs within 15 s:
  02:27:06Z/02:27:14Z (8 s) and 02:37:08Z/02:37:14Z (6 s) on Nov 28 UTC, plus 22 s at 02:17Z; none touched
  state/alerts.json (its commits since Nov 27 09:00Z: 13:02Z, 14:02Z, 23:37Z Nov 27; 13:02Z, 23:27Z Nov 28). Second
  evening with an overlap (n=2, was 1). Stays 4.
  Dec 6 (git log since Dec 5 20:47Z, the clone's depth): data commits 22:07:08Z/22:07:14Z Dec 5 (6 s) and
  01:37:06Z/01:37:29Z Dec 6 (23 s), a third Saturday-evening overlap. reviews/2026-12.md "Ranked improvements" #5 (Dec
  1) asks for the same fix. Ranked 5 (was 4).
  Dec 20: no new evidence. Ranked 5 (unchanged).
  Dec 27: no new evidence. Ranked 6 (was 5).
- **Expected impact:** one loop at a time on game days: no duplicate pushes from overlapping loops, half the API reads
  and data commits in those windows.
- **Effort:** S
- **Risk:** Low-Med (a wrong rule could end the only loop mid-game; the design keeps the oldest run and keeps looping
  when the run list can't be read)
- **Measure:** — (one-off: two NFL game days with no two `data:` commits within 15 s, and no alert key re-stamped by a
  second commit within a minute)
- **Design:** `ops/designs/Q-074.md`
- **Decision:** —

### Q-080 · War Room v2's team-score projections slipped (`wr.proj_mae` and `wr.proj_edge` on watch)
- **Status:** designed
- **Area:** `shq/health.py` (War Room projection checks), `warroom/model.py` (`sleeper_projections`)
- **Rank:** 7
- **Added:** 2026-12-06 by the nightly pass, from health.json flags `wr.proj_mae` and `wr.proj_edge`
- **Evidence:** health.json (08:55Z Dec 6, `sections.warroom`): `wr.proj_mae` 17.9 pts (n=115 team-weeks, weeks 3-12)
  vs baseline 16.6 (set Nov 3), tolerance 2.0, status watch; `wr.proj_edge` (Sleeper's edge over the old season/last-3
  blend) 2.0 pts vs baseline 3.1, tolerance 2.0, watch; `wr.blend_mae` 19.9; Sleeper bias −0.6. Both are inside their
  tolerance, and the details give only the pooled number, so it can't be told whether late weeks got worse or the early
  baseline was lucky. The page's own 1-week-ahead miss is 23.8 (n=34, `swing.by_weeks_ahead`).
  Dec 13 (health run 08:55Z): `wr.proj_mae` 18.6 (n=121, weeks 3-13; was 17.9 n=115), watch vs 16.6; `wr.proj_edge`
  2.7, back to ok (was 2.0); Sleeper bias −1.5 (was −0.6). From the two pooled numbers, week 13's 6 team-weeks missed
  about 32 pts each (±2 from rounding) against about 17 for weeks 3-12. The page's own 1-week-ahead miss is 24.9
  (n=40). Designed tonight. Ranked 17 (was 19).
  Dec 20 (health run 08:55Z): `wr.proj_mae` 19.3 (n=126, weeks 3-14; was 18.6 n=121) is now drift vs 16.6 (tolerance
  2.0); `wr.proj_edge` 2.5, ok; Sleeper bias −1.2. From the two pooled numbers, week 14's 5 team-weeks missed about 36
  pts each (±2 from rounding), after week 13's about 32, against about 17 for weeks 3-12: two bad weeks in a row. The
  page's own 1-week-ahead miss is 27.3 (n=45, was 24.9 n=40). Ranked 6 (was 17): drift, and the guillotine bids run on
  these projections.
  Dec 27 (health run 08:55Z): `wr.proj_mae` 19.3 (n=130, weeks 3-15; was 19.3 n=126), still drift vs 16.6 (tolerance
  2.0); `wr.proj_edge` 2.5 ok vs 3.1; Sleeper bias −1.3 pts; the page's 1-week-ahead miss 26.8 (n=49). Ranked 7 (was
  6).
- **Expected impact:** know whether the projections behind every guillotine bid are getting worse before the last
  weeks, without changing them yet: add a per-week miss and edge to the details (like the experts section's `weeks`).
  If weeks 10-13 alone miss 2+ pts more than weeks 3-9, that becomes a model item.
- **Effort:** S
- **Risk:** Low (health job only)
- **Measure:** `wr.proj_mae`, `wr.proj_edge` (with a by-week split in `sections.warroom.details.projection`)
- **Design:** `ops/designs/Q-080.md`
- **Decision:** —

### Q-005 · Far-week Sleeper projections aren't backtested yet
- **Status:** designed
- **Area:** War Room v2 (`model.py` `SD_GROWTH`, `model.js` `swing`)
- **Rank:** 8
- **Added:** 2026-11-03 (Nov 3 slider audit)
- **Evidence:** The 1.25-pt-per-week swing growth was measured on the old blend (misses 23 → 27 from 1 to 4 weeks ahead);
  Sleeper's stored past projections are its latest, not what it showed weeks earlier. The page has carried Sleeper's projection
  for every remaining week since Nov 3, so the health job now scores what the page showed 2, 3 and 4 weeks before each week.
  First numbers after week 10 (2 weeks ahead), week 11 (3), week 12 (4). Nov 4: `wr.swing_k2`-`k4` still waiting (n=0).
  Nov 5: still n=0; the first 2-weeks-ahead number arrives with the health run after week 10 ends (Tue Nov 17).
  Nov 6: still n=0 (Nov 5 run); enough data for `wr.swing_k2` Nov 17, `k3` Nov 24, `k4` Dec 1.
  Nov 7: still n=0 (Nov 6 run); same dates. Nov 8: still n=0 (Nov 7 run); same dates.
  Nov 9: still n=0 (Nov 8 run); same dates.
  Nov 10: still n=0 for `wr.swing_k2`-`k4` (Nov 10 run); same dates. The section now also notes the 1-week-ahead miss
  as shown on the page: 13.4 pts (n=10).
  Nov 11: still n=0 for `wr.swing_k2`-`k4`; enough data for `k2` with the Nov 17 run, `k3` Nov 24, `k4` Dec 1. Keeps
  its place (6).
  Nov 13: still n=0 (Nov 13 run); same dates. Keeps its place (6).
  Nov 14: still n=0 (Nov 14 run); `k2` with the Nov 17 run, `k3` Nov 24, `k4` Dec 1. Keeps its place (6).
  Nov 15: still n=0 (Nov 15 run); `k2` with the Nov 17 run, `k3` Nov 24, `k4` Dec 1. Keeps its place (6).
  Nov 17 (health run 08:55Z): the first 2-weeks-ahead number: `wr.swing_k2` 23.6 pts (n=9) vs 18.0 one week ahead
  (n=19, as shown on the page) and the measured `wr.swing` 21.7 (n=135). That is +5.6 pts for the extra week against the
  model's 1.25 a week (`SD_GROWTH`), on 9 team-weeks. `k3` with the Nov 24 run, `k4` Dec 1; decide then. Ranked 8.
  Nov 18: unchanged (`wr.swing_k2` 23.6 pts, n=9; `k3`, `k4` waiting n=0). Enough data: `k3` with the Nov 24 run, `k4`
  Dec 1. Ranked 7 (was 8).
  Nov 20: unchanged (`wr.swing_k2` 23.6 pts, n=9; `k3`, `k4` waiting n=0). Enough data: `k3` with the Nov 24 run,
  `k4` Dec 1. Ranked 8 (was 7).
  Nov 21: unchanged (`wr.swing_k2` 23.6 pts, n=9; `k3`, `k4` waiting n=0). Enough data: `k3` with the Nov 24 run,
  `k4` Dec 1. Ranked 9 (was 8).
  Nov 22: unchanged (`wr.swing_k2` 23.6 pts, n=9; `k3`, `k4` waiting n=0). Enough data: `k3` with the Nov 24 run, `k4`
  Dec 1. Stays 9.
  Nov 23: unchanged (`wr.swing_k2` 23.6 pts, n=9; `k3`, `k4` waiting n=0). Enough data: `k3` with the Nov 24 run, `k4`
  a week later. Ranked 10 (was 9).
  Nov 24 (health run 08:55Z): `wr.swing_k3` has its first reading, 25.0 pts (n=8); `wr.swing_k2` 22.6 (n=17; was
  23.6 n=9); 1 week ahead 19.0 (n=27); pooled `wr.swing` 21.4 (n=143). Misses grow about 3 pts per extra week ahead so
  far. `k4` still waiting (n=0); enough data expected with the Dec 1 run. Ranked 11 (was 10).
  Nov 25 (health run 08:55Z): unchanged (`wr.swing_k3` 25.0 n=8, `wr.swing_k2` 22.6 n=17, pooled `wr.swing` 21.4
  n=143); `k4` still waiting (n=0), enough data expected with the Dec 1 run. Ranked 13 (was 11).
  Nov 26 (health run 08:55Z): unchanged (`wr.swing_k3` 25.0 n=8, `wr.swing_k2` 22.6 n=17, `wr.swing` 21.4 n=143);
  `k4` still waiting (n=0), enough data expected with the Dec 1 run. Stays 13.
  Nov 27 (health run 08:55Z): unchanged (`wr.swing_k3` 25.0 n=8, `wr.swing_k2` 22.6 n=17, `wr.swing` 21.4 n=143); `k4`
  still waiting (n=0), enough data expected with the Dec 1 run. Stays 13.
  Nov 29 (health run 08:55Z): unchanged (`wr.swing_k3` 25.0 n=8, `wr.swing_k2` 22.6 n=17, `wr.swing` 21.4 n=143);
  `k4` still waiting (n=0), enough data expected with the Dec 1 run. Ranked 14 (was 13).
  Dec 6 (health run 08:55Z, `swing.by_weeks_ahead`): enough data. 1 week ahead 23.8 pts (n=34), 2 weeks 26.3 (n=24), 3
  weeks 30.4 (n=15), 4 weeks 34.0 (n=7); `wr.swing` 22.4 (n=150). That is +2.5, +6.6, +10.2 over one week ahead, about
  3.4 pts a week against `SD_GROWTH` 1.25 (warroom/model.py:49). Out of measuring; designed tonight. Ranked 6 (was 14).
  Dec 13 (health run 08:55Z, `sections.warroom` note): 1 week ahead 24.9 pts (n=40), 2 weeks 28.3 (n=30), 3 weeks 32.4
  (n=21), 4 weeks 36.8 (n=13): +3.4, +7.5, +11.9 over one week ahead, about 4 pts a week against `SD_GROWTH` 1.25 (was
  about 3.4 a week on Dec 6). Few guillotine weeks are left for it to matter this season. Stays 6.
  Dec 20 (health run 08:55Z): far-week misses as shown on the page: 1 week ahead 27.3 pts (n=45), 2 weeks 30.3 (n=35),
  3 weeks 34.8 (n=26), 4 weeks 38.4 (n=18). Ranked 7 (was 6).
  Dec 27 (health run 08:55Z): far-week misses as shown on the page: 1 week ahead 26.8 pts (n=49), 2 weeks 29.1 (n=39),
  3 weeks 32.9 (n=30), 4 weeks 35.3 (n=22). Ranked 8 (was 7).
- **Expected impact:** the right rest-of-season uncertainty, which drives win odds and so every value.
- **Effort:** S (change `SD_GROWTH` once measured)
- **Risk:** Low
- **Measure:** `wr.swing_k2`, `wr.swing_k3`, `wr.swing_k4` vs `wr.swing`
- **Design:** `ops/designs/Q-005.md`
- **Decision:** —

### Q-078 · Picks jobs keep running after CFP and BTO end, and Tuesday bye fixes are "urgent" five days early
- **Status:** designed
- **Area:** `picks/pp/backup.py`, `.github/workflows/picks-backup.yml`, the laptop Picks task prompts, `shq/digest.py`
- **Rank:** 9
- **Added:** 2026-12-06 by the nightly pass, from reviews/2026-12.md "Ranked improvements" #9 and IDEAS.md "Proposed by
  monthly review"
- **Evidence:** reviews/2026-12.md (Dec 1): "when CFP (wk 14) and BTO (wk 16) end, pause the Picks laptop tasks and the
  `picks-backup.yml` crons. Bye fixes stop being 'urgent' until game day"; "Today's digest has 3 urgent Domo Arigato BYE
  fixes 5 days before Sunday's lock". Checked Dec 6: `picks/pp/pools.py:12` `SEASON_END = {"cfp": 14, "bto": 16}`; the
  newest slate is `picks/slates/2026-w14.json`; picks-backup.yml still has its 4 weekly crons and `picks/pp/backup.py`
  has no season check; `shq/digest.py:203` sets `"urgent": not nba` for every football starter fix, byes included.
  Michael's sports notes (Dec 1-2): the Yahoo pool's season ended Dec 5, and his CFP balance has been 0 since week 13
  ("it is over for me"), so only BTO is still live after this weekend.
  Dec 13: part of it was done outside the queue: `picks/pp/cards.py` `SEASON_OVER` drops the CFP and Yahoo cards
  ("apply tidy" Nov 30; Yahoo's end checked by test 843e69a7, Dec 10). Still open: `picks/pp/backup.py` has no season
  check (the backup built a card Dec 12, 3fa1d2d2, which is right while BTO runs through week 16), and the digest's
  bye-fix urgency was not re-read tonight. The backup check matters from the week after BTO's week 16. Ranked 7 (was
  8).
  Dec 20: the backup half was done outside the queue: ece13e7c (Dec 19, "Picks backup: stand down quietly when there
  is nothing to build from": with no pool week open it exits with no commit and no alert, after three failed runs and
  failure alerts Dec 18-19 while the CFP pool was over). Still open: `shq/digest.py:209` still marks every football
  starter fix urgent, byes included. Ranked 8 (was 7).
  Dec 27: no new evidence. Ranked 9 (was 8).
- **Expected impact:** no backup cards or failure pushes for finished pools; the morning "urgent" count means "act today".
- **Effort:** S
- **Risk:** Low-Med (a wrong end week skips a live pool's backup; the laptop still posts the real card)
- **Measure:** — (one-off: no picks-backup build after a pool's last week; urgent digest items Tue-Fri drop, Sundays same)
- **Design:** `ops/designs/Q-078.md`
- **Decision:** —

### Q-029 · R1: the laptop starts the GitHub jobs on time (builds Q-014)
- **Status:** designed (reopened 2026-11-21: 8 of 10 weekdays passed, fix drafted in `ops/designs/Q-029.md`; first
  build shipped d2bfcb7; logging d5482ef, c590724). Working since Nov 8: Michael saved a one-repo, Actions-only token
  (option A) in his own PowerShell window; test kicks started `model-health.yml` from the laptop at 8:21am and 8:29am CT. The
  first token was replaced the same morning (it showed in a chat screenshot, and the link's 366-day expiry hadn't applied);
  the current one **expires Nov 8, 2027**, after which the kick log says "GitHub rejected the saved token". The cause of the
  earlier silence (the Claude app's private copy of AppData) and the sign-in options stay in `ops/designs/Q-014.md`.
- **Area:** `ops/kick.ps1` (new), Windows Task Scheduler `\SportsHQ\Kick run` and `\SportsHQ\Kick model health` (user level),
  `.github/workflows/run.yml` (concurrency, one-pass rule, `actions: read`), `shq/run.py` (`origin_digest`, `digest_due`,
  digest `push_once`), `ops/designs/Q-014.md` ("As built", exact commands and removal)
- **Rank:** 10
- **Added:** 2026-11-05 from the claude-audit proposal (item R1); evidence in Q-014
- **Evidence:** Q-014: the 8am digest built at 11:06am Nov 4; model health ran 7.5 hours late; manual dispatches dropped.
  Nov 5 evening, while building this: a dispatch made at 5:48pm CT sat "pending" behind a game-day loop that started at
  2:29pm (the old single concurrency group). Nov 6 nightly pass: on Thu Nov 5 (before this was built) no Sports HQ data
  commit landed between 6:11am and 2:30pm CT (12:11Z, then 20:30Z: 8h19m, so no 8am digest on time); model health's 2:50am
  and 4:50am CT slots ran at 10:53am and 12:19pm CT (8h03m and 7h29m late); tonight's 2:50am slot had not run by 3:45am CT,
  so the 2:55am laptop kick still starts nothing (gh not signed in outside the app). The first real test is the first
  weekday 8am after Michael signs gh in outside the app.
  Nov 7 nightly pass: same on Fri Nov 6: data commits at 6:00am, then 11:25am CT (12:00Z, 17:25Z: 5h25m over 8am, so no
  8am digest on time); model health's 2:50am and 4:50am slots ran at 10:20am and 11:42am CT (7h30m and 6h52m late); tonight's
  2:50am slot had not run by 3:52am CT. So the kicks still start nothing. Not confirmed: the kick log (it can only be read
  from outside the Claude app).
  Nov 8 nightly pass: same on Sat Nov 7: data commits at 5:19am, then 10:19am CT (11:19Z, 16:19Z); model health's 2:50am
  and 4:50am slots ran at 9:13am and 10:39am CT (6h23m and 5h49m late); `gh run list --workflow run.yml` shows no
  `workflow_dispatch` run since Nov 6 00:23Z (the Nov 5 build's manual runs), so no laptop kick has started a run; tonight's
  2:50am health slot had not run by 3:52am CT. Still waiting on Michael's gh sign-in outside the app.
  Nov 9 nightly pass: the kicks now start runs. `model-health.yml` ran as a `workflow_dispatch` at 08:55Z (2:55am CT,
  the kick slot; health.json generated 08:55Z, the first nightly health on time); `run.yml` had laptop dispatches at
  04:02Z and 05:02Z (Sun 10:02pm and 11:02pm CT). Sunday's game-day loop committed data every 10 min from 10:07Z, so
  the daytime kicks skipped as designed. The Measure (weekday data commit 8:00-8:15am CT for two weeks) starts today.
  Nov 10 nightly pass: the first weekday of the Measure passed. Mon Nov 9 had a data commit at 8:02am CT (14:02:27Z)
  from the 8:02 kick. 12 laptop dispatches of `run.yml` from Nov 9 04:02Z to Nov 10 05:02Z, all succeeded, none
  cancelled; `model-health.yml` was kicked at 2:55am CT again (08:55Z Nov 10). 1 of 10 weekdays; the two weeks end
  Fri Nov 20.
  Nov 11 nightly pass: Tue Nov 10 had a data commit at 8:02am CT (14:02:36Z), so 2 of 10 weekdays pass; 9 laptop
  dispatches of `run.yml` since Nov 10 05:00Z, all succeeded, none cancelled; model health kicked at 08:55Z Nov 11.
  Nov 13 nightly pass: Wed Nov 11 and Thu Nov 12 had data commits at 8:02 and 8:03am CT (14:02:31Z, 14:03:51Z), so 4 of
  10 weekdays pass; 23 laptop dispatches of `run.yml` since Nov 11 05:00Z, none cancelled, one failed (Nov 12 19:02Z,
  run 43285972190, cause not checked); model health kicked at 08:55Z Nov 12 and Nov 13.
  Nov 14 nightly pass: Fri Nov 13 had a data commit at 8:02am CT (14:02:34Z), so 5 of 10 weekdays pass; 10 laptop
  dispatches of `run.yml` since Nov 13 05:00Z, all succeeded, none cancelled; model health kicked at 08:55Z Nov 14.
  Nov 15 nightly pass: weekend, so still 5 of 10 weekdays (next: Mon Nov 16). 6 laptop dispatches of `run.yml` since
  Nov 14 05:00Z, all succeeded, none cancelled; model health kicked at 08:55Z Nov 15. (Now checked through the GitHub
  connector from the cloud pass; the laptop kick log can't be read from here.)
  Nov 16 nightly pass (ran before 8am CT): Mon Nov 16 not counted yet, still 5 of 10 weekdays. No laptop dispatch of
  any workflow since Sun 12:10Z (War Room kick); the Mon 2:55am model-health kick is missing (Q-037). If the laptop is
  off, today's 8am digest falls back to GitHub's late crons.
  Nov 17 nightly pass: Mon Nov 16 fails the window: the laptop was silent overnight (Q-037) and its first kick came at
  8:27am CT (data commit 14:27:52Z, 12 minutes late), so 5 of 6 weekdays pass. Hourly dispatches since then land at :27
  past (13 since Mon 14:27Z, all succeeded, none cancelled); model health kicked at 08:55Z Nov 17.
  Nov 18 nightly pass: Tue Nov 17 passes (`digest:2026-11-17` 14:02:19Z = 8:02am CT, from the 8:02 laptop kick, run
  340), so 6 of 7 weekdays pass; 10 laptop dispatches of `run.yml` since Tue 07:27Z, all succeeded, none cancelled;
  model health kicked at 08:55Z Nov 18. The two weeks end Fri Nov 20.
  Nov 19 nightly pass: Wed Nov 18 fails the window: the hourly laptop dispatches ran at 13:02Z (run 355) and 15:02Z
  (run 357) but none at 14:02Z (8:02am CT); a scheduled run at 13:48Z (run 356) committed at 13:49Z, and the digest
  went out at 15:02Z (`digest:2026-11-18` = 9:02am CT). So 6 of 8 weekdays pass. All 9 laptop `run.yml` dispatches
  since Wed 13:02Z succeeded, none cancelled; model health kicked at 08:55Z Nov 19. The two weeks end Fri Nov 20.
  Nov 20 nightly pass: Thu Nov 19 passes (laptop dispatch run 371 at 14:02:06Z, data commit 14:02:32Z, digest.json
  generated 14:02:23Z = 8:02am CT; the digest was "Today: all clear", so no `digest:2026-11-19` push key). 7 of 9
  weekdays pass; all 10 laptop `run.yml` dispatches since Thu 14:02Z succeeded, none cancelled. Fri Nov 20 (today) ends
  the two weeks; the next pass decides (Wed Nov 18 already missed, so the strict "every weekday" bar can't be met).
  Nov 21 nightly pass (two weeks over): Fri Nov 20 passes (laptop dispatch run 391 at 14:02:07Z, data commit 79ca6e09
  at 14:02:33Z, `digest:2026-11-20` 14:02:33Z = 8:02am CT). Final: 8 of 10 weekdays pass, so the Measure ("every
  weekday") is not met; zero cancelled `workflow_dispatch` runs (all laptop dispatches Nov 9-21 succeeded, last checked
  runs 371-406). Reopened. Misses: Mon Nov 16 = laptop silent overnight (Q-037's job). Wed Nov 18 = the kick's own
  skip rule: GitHub's `*/20 13-14` digest cron (run 356) committed `status.json` at 13:49:04Z (7:49am CT, before the
  digest is due), so the 8:02 `kick.ps1 -FreshMinutes 20` found data 13 min old and skipped (`ops/kick.ps1` lines
  173-182); the digest waited for the 9:02 kick (15:02Z). Fri Nov 20 nearly repeated it: the same cron slot committed
  at 13:39:08Z, 23 min before the kick. In CST that slot is 7:40am CT, so any weekday it runs 2-21 min late costs the
  8am digest an hour. Ranked 4 (new: S effort, cause traced in the code, recurs on its own).
  Nov 22: Sat Nov 21's 7:02am CT kick started `run.yml` at 13:02:06Z (run 410, which looped to 18:07Z); weekend, so no
  digest timing to judge. The next weekday test is Mon Nov 23. Stays 4.
  Nov 23: weekend, so no weekday 8:00-8:15am slot to read; Mon Nov 23 is the next. origin/main's history restarts at
  Sun 19:57Z (rewritten, see Q-037), so Sunday morning's kicks can't be read from git here. Ranked 5 (was 4).
  Nov 24: Mon Nov 23 passes (laptop dispatch run 442 at 14:02:06Z; data commit and `digest:2026-11-23` at 14:02:28Z
  = 8:02am CT), the first weekday since the reopen (fix not built). 9 laptop dispatches since Mon 05:00Z (441-447, 451,
  453), all succeeded, none cancelled. The Risk line's guard ("a run only loops when no other run has been going 10+
  minutes") let two loops run 00:37Z-03:07Z Tue and send one push twice; that is its own item, Q-074. Ranked 6 (was 5).
  Nov 25: Tue Nov 24 passes (laptop dispatch run 458 at 14:02:07Z; data commit 14:02:37Z = 8:02am CT), the second
  weekday since the reopen (fix not built). 10 laptop dispatches since Tue 05:00Z (457-462, 464, 465, 470, 471),
  all succeeded, none cancelled. Ranked 7 (was 6).
  Nov 26: Wed Nov 25 passes (laptop dispatch run 475 at 14:02:07Z; data commit 14:02:31Z = 8:02am CT), the third
  weekday since the reopen (fix not built). Laptop dispatches since Wed 05:00Z (473, 475-478, 483), all
  succeeded, none cancelled. Stays 7.
  Nov 27 (git log): Thu Nov 26 (Thanksgiving) passes: data commit 14:07:10Z = 8:07am CT, inside the game-day loop that
  began 13:02Z; the fourth weekday since the reopen (fix not built). Dispatch list not read tonight. Stays 7.
  Nov 29 (git log): Fri Nov 27 passes: data commit 14:02:29Z = 8:02am CT, inside the loop that began 13:02Z; the
  fifth weekday since the reopen (fix not built). Dispatch list not read tonight. Stays 7.
  Dec 6: not re-read tonight; the Dec 1 review found no daytime gap since Nov 9 (see Q-014, verified). Ranked 10 (was
  7).
  Dec 20: no new evidence. Ranked 9 (was 8).
  Dec 27: no new evidence. Ranked 10 (was 9).
- **Expected impact:** the digest out by about 8:05am CT and data at most about an hour old whenever the laptop is on.
- **Effort:** S
- **Risk:** Low (two loops at once could double a swap push in the same minute; a run only loops when no other run has
  been going 10+ minutes)
- **Measure:** — (one-off: every weekday a data commit 8:00-8:15am CT for two weeks; zero cancelled `workflow_dispatch` runs;
  `%LOCALAPPDATA%\sports-hq-kick.log` shows the kicks)
- **Design:** reopen fix: `ops/designs/Q-029.md` (Nov 21). First build: `ops/designs/Q-014.md`, "As built". Choices
  against the draft: Task Scheduler instead of a line in the Claude sync prompt (the proposal said "no Claude usage", and it works when a Claude task fails); kicks at 7:02 (Tuesday's 7am
  Weekly) and hourly from 8:02 (the digest needs 8:00 or later, so the draft's 7:35 would not have built it), skipped when
  `status.json` was committed in the last 20 minutes; a dispatched run still loops when no other run is looping, so a
  laptop kick covers a game night GitHub skipped; health kicked at 2:55am.
- **Decision:** — (reopen fix, Nov 21; the first build was approved 2026-11-05 by Michael via Claude Ops)

### Q-065 · NBA waiver swaps promise about 5 more than they deliver ("+N this week")
- **Status:** designed
- **Area:** `shq/nba_swaps.py` (the "+N this week" estimate), `shq/nba_values.py` (per-game values of fringe players);
  health.json sections `swaps` and `sources`
- **Rank:** 11
- **Added:** 2026-11-13 by the nightly pass (own finding from health.json `sections.swaps` and `sections.sources`, and
  `reviews/2026-11-12-nba-swaps-backtest.md` "Findings")
- **Evidence:** Week ending Nov 8, 8 swaps judged: the site showed +4.62 on average and the result came out 5.35 lower
  (`swap.est_bias` −5.35, `swap.est_err` 7.73); the add beat the drop in 4 of 8 (`swap.hit` 0.5) for +0.10 z per add
  game (`swap.gain`). The review: adds valued +1.80 a game produced −0.82 while playing every expected game; drops valued
  −2.74 produced −0.34. That is regression to the mean on fringe players, not missed games. Provisional week through
  Nov 11: −1.64 per add game, 5 of 11 ahead. Streamer order is fine (`stream.order` 0.83, n=12). Q-060's trial
  (`sections.sources`) tests the likeliest fix: DARKO minutes miss 5.87 vs the site's 7.73 (n=9), gain +3.06/g; shrunk
  values miss 9.19 (n=6). All info: one complete week, under 20 judged swaps. Enough data: 20 swaps about Nov 22-29
  (the health note); the trial's switch rule needs 2+ complete weeks. Related: ee072a4 (Nov 12) added rules after
  Michael rejected several swaps (Bey→Reed, Toppin→Goodwin).
  Nov 14 (health run 08:55Z): unchanged; still one complete week (ending Nov 8): `swap.est_bias` −5.35, `swap.est_err`
  7.73, n=8; `src.darko_err` −1.86 (n=9). The week ending Nov 15 adds with the first run after it. Stays 8.
  Nov 15 (health run 08:55Z): unchanged: one complete week (ending Nov 8), `swap.est_bias` −5.35, `swap.est_err` 7.73
  (n=8); `src.darko_err` −1.86 (n=9). The week ending Nov 15 is judged by the first health run after it. Stays 8.
  Nov 16 (health run Nov 15 15:54Z): unchanged (`swap.est_bias` −5.35, n=8); 42 shown swaps or streamer pairs now
  wait for their week to finish (38 the night before). Week ending Nov 15 is judged by the next health run.
  Nov 17 (health run 08:55Z): two complete weeks in, 21 swaps judged: `swap.est_bias` −8.11 (shown +7.63, result
  −0.48), `swap.est_err` 13.32, `swap.gain` −0.44 z per add game (weak, floor 0; baseline set Nov 16), `swap.hit` 0.52.
  Week ending Nov 15 alone: 13 swaps, bias −9.82, −0.78/g. Tonight's read of `details.swaps`: adds played 48 of 49
  expected games, drops 37 of 39, so it isn't missed games; adds were valued +2.40 z/g and produced −0.57, drops −1.03
  and produced +0.21 (about 80% of the miss is the add). By league: 3-Ball BB bias −16.69, 2 of 10 ahead, −4.33/g;
  Ball is Life −0.32, 9 of 11 ahead, +3.09/g (n=10-11 each). The source trial (`sections.sources`, gate): DARKO minutes
  +3.83/g vs the site's +0.89 but misses 10.55 vs 9.52 (n=36, not ready); shrunk +0.45/g (n=21). The measuring
  condition (20 swaps, 2 weeks) is met and Q-060's switch doesn't close the gap, so this moves to designed. Ranked 2
  (was 9).
  Nov 18 (health run 08:55Z): unchanged: 21 swaps, `swap.gain` −0.44 (weak), `swap.est_bias` −8.11, `swap.est_err`
  13.32; 8 shown swaps or streamer pairs wait for the week ending Nov 22. Source trial: DARKO minutes +3.83/g vs the
  site's +0.89 but misses 10.55 vs 9.52 (n=36), still not ready. Stays 2.
  Nov 20 (health run 08:55Z): unchanged: 21 swaps, `swap.gain` −0.44 (weak), `swap.est_bias` −8.11, `swap.est_err`
  13.32; 16 shown swaps or streamer pairs wait for the week ending Nov 22. Source trial unchanged (DARKO minutes +3.83/g
  vs the site's +0.89, miss 10.55 vs 9.52, n=36, not ready). Stays 2.
  Nov 21 (health run 08:55Z): unchanged: 21 swaps, `swap.gain` −0.44 (weak), `swap.est_bias` −8.11, `swap.est_err`
  13.32; 20 shown swaps or streamer pairs wait for the week ending Nov 22 (was 16), so the Nov 23 health run adds a
  third week. Source trial unchanged (DARKO minutes +3.83/g vs the site's +0.89, miss 10.55 vs 9.52, n=36). Stays 2.
  Nov 22 (health run 08:55Z): unchanged: 21 swaps, `swap.gain` −0.44 (weak), `swap.est_bias` −8.11, `swap.est_err`
  13.32; 24 shown swaps or streamer pairs wait for the week ending Nov 22 (was 20), judged by the Nov 23 health run.
  Source trial unchanged (DARKO minutes +3.83/g vs the site's +0.89, miss 10.55 vs 9.52, n=36). Stays 2.
  Nov 23 (health run 08:55Z): the week ending Nov 22 judged 0 of the site's shown swaps (the 24 waiting were 26
  streamer pairs), so `swap.gain` −0.44, `swap.est_bias` −8.11 and `swap.est_err` 13.32 stay on n=21. The source trial
  (`sections.sources`) added that week, out of sample for this design: replayed site swaps −1.36/g, bias −11.92, miss
  15.20 (n=21); shrunk values +3.79/g, bias +1.07, miss 11.20 (n=22). That is the shrink this design proposes for adds,
  and on the held-out week it met the design's bias bar (within ±3) and came close on the miss (11.20 vs under 11). Both trial sources now pass
  the switch rule; which one to switch to is Q-073, which may make this item's add-only shrink unnecessary. Stays 2.
  Nov 24 (health run 08:55Z): unchanged (`swap.gain` −0.44, `swap.est_bias` −8.11, `swap.est_err` 13.32, n=21);
  4 shown swaps or streamer pairs wait for the week ending Nov 29. Stays 2.
  Nov 25 (health run 08:55Z): unchanged (`swap.gain` −0.44, `swap.est_bias` −8.11, `swap.est_err` 13.32, n=21; the
  week ending Nov 22 judged 0 swaps and 26 streamer pairs, +0.77/g); 8 shown swaps or pairs wait for Nov 29. Stays 2.
  Nov 26 (health run 08:55Z): unchanged (`swap.gain` −0.44 weak vs floor 0, `swap.est_bias` −8.11, `swap.est_err`
  13.32, n=21); 12 shown swaps or pairs now wait for the week ending Nov 29 (was 8). Stays 2.
  Nov 27 (health run 08:55Z): unchanged (`swap.gain` −0.44 weak vs floor 0, `swap.est_bias` −8.11, `swap.est_err`
  13.32, n=21); 16 shown swaps or pairs now wait for the week ending Nov 29 (was 12). Stays 2.
  Nov 29 (health run 08:55Z): unchanged (`swap.gain` −0.44 weak vs floor 0, `swap.est_bias` −8.11, `swap.est_err`
  13.32, n=21); 24 shown swaps or pairs wait for the week ending Nov 29 (was 16). Stays 2.
  Dec 6 (health run 08:55Z): unchanged (`swap.gain` −0.44 weak vs floor 0, `swap.est_bias` −8.11, `swap.est_err` 13.32,
  n=21): the weeks ending Nov 22 and Nov 29 judged 0 swaps (only streamer pairs: +0.77/g, −0.53/g). reviews/2026-12.md
  "Ranked improvements" #3 (Dec 1): label the swaps "experimental" on the page while `swap.gain` is weak. Ranked 3 (was
  2): Q-077 added at 2.
  Dec 13 (health run 08:55Z): `swap.gain` −0.44, `swap.est_bias` −8.11, `swap.est_err` 13.32 unchanged (n=21): the
  week ending Dec 6 judged 0 swaps again (third week with none). Streamers: `stream.edge` −0.10 z per game (n=112),
  weak vs floor 0; that week's 22 pairs −1.24/g; over all pairs the list promised +1.12 over the week and it came out
  −0.27. Stays 3.
  Dec 20 (health run 08:55Z): `swap.gain` −0.44, `swap.est_bias` −8.11, `swap.est_err` 13.32 unchanged (n=21); the
  week ending Dec 13 judged 0 swaps (fourth week with none). Cause found tonight (Q-082): since Michael's Nov 12 rules
  most swaps shown are upgrades, "+N/g for the rest of the season", which the check can't read; morning copies of
  lineups.json Nov 12-Dec 16 had 2, 2, 2, 2, 4, 0 and 2 such lines and no "+N this week" swap. So the "+N this week"
  overpromise this item is about now shows only on stream and dead-spot swaps, and whether the "+N/g" lines
  overpromise isn't measured yet. Re-judge after Q-082. Ranked 10 (was 3).
  Dec 27 (health run 08:55Z): `swap.est_bias` −8.11 and `swap.est_err` 13.32 unchanged (n=21, Nov 6-15 only);
  streamers: the list promised +1.33 over the week and it came out +0.18 (n=151). Still re-judge after Q-082. Ranked
  11 (was 10).
- **Expected impact:** a "+N this week" that means what it says, so a swap shown as +5 is worth the roster move, and
  fewer churn moves between fringe players.
- **Effort:** S (if Q-060's switch closes the gap, one config line; otherwise shrink the shown estimate by the
  measured bias)
- **Risk:** Low
- **Measure:** `swap.est_bias` (toward 0), `swap.est_err`, `swap.gain`; `src.darko_err`, `src.shrunk_err`
- **Design:** `ops/designs/Q-065.md`
- **Decision:** —

### Q-064 · Model health still scores the old price ladder, not the rival-by-rival chances behind every bid since Nov 12
- **Status:** designed
- **Area:** `shq/health.py` (`ladder_backtest`, `warroom_prices`, checks `wr.*`), `warroom/build.py` (`rival_model`),
  `warroom/export.js` (a scoring mode), `warroom/model.js` (`rivalWin`, `priceFor`)
- **Rank:** 12
- **Added:** 2026-11-13 by the nightly pass (own finding from health.json `sections.warroom` and `sections.recs`, the
  code, and Q-062's replay numbers in warroom/README.md "Nov 12 revamp")
- **Evidence:** Since 4fef2c7 (Nov 12) War Room v2 prices every claim rival by rival (`winChance` uses `rivalWin`
  whenever `D.rival_model` is fitted); the old ladder is only a fallback. `shq/health.py` never mentions `rival_model`
  (last changed 5f6a437, before the revamp), so the nightly checks still score the ladder: `wr.ladder_cov50` 0.56 and
  `wr.ladder_cov80` 0.81 (n=212), both ok, while Q-062's own time-forward replay found that ladder's 10-30% chances won
  1 in 79 in weeks 6-9 (Nacua, Javonte Williams, Taylor, Pickens, Warren 0 for 5), and the new model's 20% bids won
  17-26%, a little cautious in the middle (said 60%, won about 70%). That replay was a one-off in the build session:
  nothing re-runs it as claims arrive or splits it by position (the ladder missed RBs: 33% at its 50% price, n=40). The
  one live check of stated chances, `rec.win_brier`, is on watch: 0.17 (n=9) vs 0.125; week 9's $1 "Bid" calls at
  57-66% lost Fannin (a $1 tie; Michael is last in waiver order) and Barkley ($2), both priced by the old ladder. It
  gets 2-5 bids a run, too few to judge a model soon. From Tue Nov 17's build every recommended bid uses the new chances.
  Nov 14 (health run 08:55Z): unchanged: `shq/health.py` still has no `rival_model` or `rival_cov` (last changed
  5f6a437); `rec.win_brier` 0.17 (n=9), on watch for the third night; `wr.ladder_cov50` 0.56 / `cov80` 0.81 (n=212).
  Ranked 4 (was 3): Q-036's check worsened tonight, while this one waits on Tue Nov 17's claims either way.
  Nov 15 (health run 08:55Z): unchanged: `shq/health.py` still has no `rival_model` or `rival_cov` (last changed
  5f6a437, Nov 12); `rec.win_brier` 0.17 (n=9) on watch for the fourth night. Stays 4.
  Nov 16 (health run Nov 15 15:54Z): `rec.win_brier` 0.17 (n=9) vs 0.125, on watch for the fifth night; nothing new to
  score until the Tue Nov 17 run. Moves to 5 (Q-067 added at 3).
  Nov 18 (health run 08:55Z): Tue Nov 17's claims, the first priced by `rivalWin`, are scored, but only against the old
  ladder: `wr.ladder_cov50` 0.59 (n=229; was 0.56 on n=212) is now on watch vs its 0.50 target (RB 0.37 n=43, K 0.92
  n=24, legs 1-5 0.53 vs 6-10 0.66); `rec.win_brier` 0.154 (n=11; was 0.17 on n=9) on watch vs 0.125; `rec.would_win`
  0.18. `shq/health.py` still has no `rival_model` check. Ranked 3 (was 6): the outcomes it needs now exist, and every
  Tuesday bid, claim order and backup rides on the chances nothing scores.
  Nov 20 (health run 08:55Z): unchanged (`wr.ladder_cov50` 0.59 n=229 on watch, `rec.win_brier` 0.154 n=11 on watch
  vs 0.125); `shq/health.py` still has no rival-by-rival check. Ranked 4 (was 3): Q-072 goes ahead as an S-size answer
  to Michael's own feedback.
  Nov 21 (health run 08:55Z): unchanged (`wr.ladder_cov50` 0.59 n=229 on watch; RB 0.40 n=43, WR 0.49 n=75, K
  0.92 n=24; `rec.win_brier` 0.154 n=11 on watch vs 0.125); still no rival-by-rival check. Ranked 5 (was 4) (Q-029
  reopened at 4).
  Nov 22 (health run 08:55Z): unchanged (`wr.ladder_cov50` 0.59 n=229 on watch; RB 0.37 n=43, WR 0.51 n=75, K 0.92
  n=24; `rec.win_brier` 0.154 n=11 on watch vs 0.125); still no rival-by-rival check. Tue Nov 24's claims add the next
  data. Stays 5.
  Nov 23 (health run 08:55Z): unchanged (`wr.ladder_cov50` 0.59 n=230 on watch; RB 0.40 n=43, WR 0.49 n=75, K 0.92
  n=24; `rec.win_brier` 0.154 n=11 on watch vs 0.125). Tue Nov 24's claims add the next data. Ranked 6 (was 5).
  Nov 24 (health run 08:55Z): `wr.ladder_cov50` 0.58 (n=232; was 0.59 n=230) on watch vs target 0.5; RB 0.35
  (n=46), WR 0.51 (n=75), K 0.92 (n=24); `rec.win_brier` 0.154 n=11 unchanged. Ranked 7 (was 6).
  Nov 25 (health run 08:55Z, Tue Nov 24's claims in): `wr.ladder_cov50` 0.59 (n=252; was 0.58 n=232) on watch vs
  target 0.5; `wr.ladder_cov80` 0.81. RB 0.39 / 0.71 (n=51, estimate miss $13.9), WR 0.51 / 0.73 (n=82), K 0.92
  (n=26). `rec.win_brier` 0.145 (n=13; was 0.154 n=11) back to ok; `rec.would_win` 0.15 (n=13). Still no
  rival-by-rival check. Ranked 8 (was 7).
  Nov 26: no new claims (next waivers Tue Dec 1); `wr.ladder_cov50` 0.59 (n=252) still on watch, `rec.win_brier`
  0.145 (n=13) ok. Stays 8.
  Nov 27: no new claims (next waivers Tue Dec 1); `wr.ladder_cov50` 0.59 (n=252) still on watch, `rec.win_brier` 0.145
  (n=13) ok. Stays 8.
  Nov 29: no new claims (next waivers Tue Dec 1); `wr.ladder_cov50` 0.59 (n=252) still on watch, `rec.win_brier`
  0.145 (n=13) ok. Stays 8.
  Dec 6 (health run 08:55Z): new claims scored: `rec.win_brier` 0.164 (n=15, was 0.145 n=13) is back on watch vs 0.125;
  `wr.ladder_cov50` 0.62 (n=271) still on watch. Ranked 11 (was 8).
  Dec 13 (health run 08:55Z): new claims scored: `wr.ladder_cov50` 0.64 (n=292, was 0.62 n=271) on watch vs target
  0.5; `wr.ladder_cov80` 0.80; `wr.price_est_mae` $7.1; `rec.win_brier` 0.17 (n=17, was 0.164 n=15) on watch vs 0.125.
  Ranked 9 (was 11).
  Dec 20 (health run 08:55Z): `wr.ladder_cov50` 0.64 (n=302, was 0.64 n=292) on watch vs target 0.5; `rec.win_brier`
  0.173 (n=22, was 0.17 n=17) on watch vs 0.125. Ranked 11 (was 9).
  Dec 27 (health run 08:55Z): `rec.win_brier` 0.186 (n=23, was 0.173 n=22) is now drift vs 0.125 (tolerance 0.05);
  `wr.ladder_cov50` 0.66 (n=324) turned drift on the Dec 26 run; tonight's run lost the ladder checks to a download
  failure (Q-083), so health scored no bid prices tonight. Ranked 12 (was 11).
- **Expected impact:** a nightly, out-of-sample answer to "when War Room says 50%, do we win half?" for the model that
  sets every Tuesday bid, claim order and backup, split by position and season stage, so a miscalibration shows within a
  week or two. FAAB is $10 ($5 spendable), so this season's stakes are mostly $0-5 claims and which backups fire.
- **Effort:** S-M
- **Risk:** Low (health job only; the old ladder checks stay as info)
- **Measure:** — (one-off: health.json has `wr.rival_cov25`, `wr.rival_cov50`, `wr.rival_cov80` and `wr.rival_brier`,
  scored time-forward with `by` splits; from then those checks are the measure for Q-004, Q-008 and the revamp)
- **Design:** `ops/designs/Q-064.md`
- **Decision:** —

### Q-079 · Two test files fail or hang outside CI (live origin/main and ESPN reads), and numpy isn't in a requirements file
- **Status:** designed
- **Area:** `tests/test_push_dedupe.py`, `shq/notify.py` (`origin_state`), `tests/test_nba_one_answer.py`, `requirements.txt` /
  a new dev requirements file, `.github/workflows/test.yml`
- **Rank:** 13
- **Added:** 2026-12-06 by the nightly pass, from reviews/2026-12.md "Ranked improvements" #7 and IDEAS.md "Proposed by
  monthly review"
- **Evidence:** reviews/2026-12.md (Dec 1, Reliability): in a clean cloud checkout "774 tests run … two modules aren't
  hermetic": `test_push_dedupe.py` fails 8 tests because `shq/notify.py` runs `git fetch origin main` and reads the real
  `state/alerts.json` (live keys like `radar:2026-12-01` leak in); `test_nba_one_answer.py` "hangs past 120s calling
  site.api.espn.com live". "numpy is not in requirements.txt, so a bare pip install … gives 8 import errors". Checked
  Dec 6: `shq/notify.py:64-75` `origin_state` still fetches origin/main; requirements.txt has no numpy; test.yml:17
  installs `numpy==2.5.4` by hand. Not re-run tonight (this job doesn't run tests).
  Dec 13 (run tonight in a fresh cloud checkout with ESPN and Sleeper blocked): `tests/test_push_dedupe.py` now passes
  (26 tests OK in 0.9 s; its setUp patches `notify.origin_state`), so that half is fixed.
  `tests/test_nba_one_answer.py` made 20 calls to site.api.espn.com team rosters (`shq/nba_ages.birth_dates`, which
  `tests/test_nba_swaps.py` stubs and this file doesn't) and was cut off at 170 s; run as `python -m unittest
  tests.test_nba_one_answer` it fails at import (`test_categories`). requirements.txt still has no numpy. Designed
  tonight. Ranked 10 (was 14).
  Dec 20: no new evidence. Ranked 12 (was 10).
  Dec 27: no new evidence. Ranked 13 (was 12).
- **Expected impact:** any session (cloud or laptop) can trust a red test; fewer false alarms before a ship.
- **Effort:** S
- **Risk:** Low (tests and a requirements file only)
- **Measure:** — (one-off: `python -m unittest discover -s tests` passes in a fresh cloud checkout with no network)
- **Design:** `ops/designs/Q-079.md`
- **Decision:** —

### Q-017 · Four git steps still rebase (rule: merge, never rebase)
- **Status:** designed
- **Area:** `.github/commit_data.sh`, `.github/workflows/picks-backup.yml`, `war-room-v2.yml`, `yahoo-reauth.yml`
- **Rank:** 14
- **Added:** 2026-11-04 by the nightly pass, from `reviews/2026-11.md` "Rule breaks" #1 and "Ranked improvements" #6
- **Evidence:** The review listed 5 rebase spots. On Nov 4 `git grep rebase` still finds 4: `commit_data.sh:8`
  (`git pull -q --rebase -X theirs`), `picks-backup.yml:67` (`git pull --rebase`), `war-room-v2.yml:48` (`--rebase -X theirs`),
  `yahoo-reauth.yml:41` (`--rebase`). `picks/pp/publish.py:72` is fixed (`--no-rebase --no-edit`). `feedback.yml` and
  `model-health.yml` already merge. Nov 5: same 4 lines. Note for the build: under a merge `-X theirs` means the remote, so
  the like-for-like swap is `-X ours` (see the design).
  Nov 10: the same 4 lines (`git grep -- --rebase .github`).
  Nov 11: the same 4 lines (`commit_data.sh:10`, `picks-backup.yml:67`, `war-room-v2.yml:50`, `yahoo-reauth.yml:41`);
  Q-049 added a merge driver for the state files but kept `--rebase -X theirs` in `commit_data.sh`. Ranked 15 (was 7).
  Nov 13: the same 4 lines (`commit_data.sh:10`, `picks-backup.yml:62`, `war-room-v2.yml:50`, `yahoo-reauth.yml:41`).
  Ranked 12 (was 15).
  Nov 14: the same 4 lines (`commit_data.sh:10`, `picks-backup.yml:62`, `war-room-v2.yml:50`, `yahoo-reauth.yml:41`).
  Stays 12.
  Nov 29: `git grep -- --rebase .github` still finds 3 (`.github/commit_data.sh:10`, `picks-backup.yml:62`,
  `war-room-v2.yml:50`). Ranked 21 (was 20).
  Dec 6 (`git grep rebase .github tests`): still `git pull --rebase` in picks-backup.yml:62, `--rebase -X theirs` in
  war-room-v2.yml:73 and yahoo-reauth.yml:41, and tests/test_decisions.py:141 asserts "git pull -q --rebase".
  reviews/2026-12.md "Rule breaks" #1 and "Ranked improvements" #4 (Dec 1). Ranked 15 (was 21).
  Dec 20: no new evidence. Ranked 13 (was 11).
  Dec 27: no new evidence (`.github/workflows/war-room-v2.yml` still pulls with `--rebase -X theirs`). Ranked 14 (was
  13).
- **Expected impact:** the repo follows its own rule; no rewritten history when the data loop and a session push at once.
- **Effort:** S
- **Risk:** Low (the data loops keep this pass's data on a conflict, as today, via `-X ours`)
- **Measure:** — (one-off: `git grep -- --rebase .github` finds nothing)
- **Design:** `ops/designs/Q-017.md`
- **Decision:** —

### Q-020 · Laptop jobs that fail still show "succeeded"
- **Status:** designed
- **Area:** laptop task prompts (daily sync, picks, guillotine checks), `shq/run.py` `job_health`, `docs/lib/core.js` `footHTML`
- **Rank:** 15
- **Added:** 2026-11-04 by the nightly pass, from `reviews/2026-11.md` "Ranked improvements" #9 and IDEAS.md "Proposed by monthly review"
- **Evidence:** `reviews/2026-11.md` (Freshness): 4 of 17 laptop daily syncs did nothing but are marked "succeeded" (Oct 25 and
  Oct 30: Chrome not connected; Oct 26 and Oct 28 7:30am: signed out of the built-in browser). The site only sees the last
  delivery (`job_health`, `shq/run.py:201`) and greys a job after 30 hours (`core.js:283`), with no reason. Still open Nov 4:
  no `FAILED:` line in any `ops/tasks/*.md` and no laptop result file in `state/`. The claude-audit plan (`plan.md` Phase 3 #3)
  covers the prompt half.
  Nov 9: worth more now. The cloud "Football pools picks" task was turned off Nov 8 (claude-audit `changes.md`), so a
  laptop picks run that fails but shows "succeeded" has no cloud twin behind it, and the backup can't build a card (Q-019).
  Nov 10: three more laptop tasks went live Nov 9 (the fantasy guards that replaced the cloud helpers, claude-audit
  `changes.md` "Overhaul 17"). Those push on a failure themselves; the daily sync and the picks tasks still don't.
  Nov 11: unchanged; the only `FAILED:` line in `ops/tasks/` is in `pool-picks-thu-bto-check.md`. Ranked 1 (was 3):
  Q-036 lost most of its evidence to Q-045's metric fix, and the daily sync and picks tasks are still the jobs that
  can fail without anyone hearing.
  Nov 13: unchanged (`FAILED:` still only in `pool-picks-thu-bto-check.md`). Stays 1.
  Nov 14: unchanged (`FAILED:` still only in `pool-picks-thu-bto-check.md`). Stays 1.
  Nov 15: unchanged (`FAILED:` still only in `pool-picks-thu-bto-check.md`). Stays 1.
  Nov 17: unchanged (`FAILED:` still only in `pool-picks-thu-bto-check.md`). Ranked 3 (was 1): Q-036 and Q-065 now
  have fresh out-of-sample numbers that change advice Michael acts on daily; this one has no new evidence since Nov 11.
  Nov 18: unchanged (`FAILED:` still only in `pool-picks-thu-bto-check.md`). Ranked 4 (was 3): Q-064 moved ahead.
  Nov 25: no change seen (no `FAILED:` handling added since Nov 18). Ranked 10 (was 8).
  Nov 29: no new evidence. Ranked 11 (was 10): Q-076 added at 10.
  Dec 6: no new evidence. Ranked 16 (was 11).
  Dec 20: no new evidence. Ranked 14 (was 12).
  Dec 27: no new evidence. Ranked 15 (was 14).
- **Expected impact:** a failed morning sync is visible (and pushed) within one cloud pass, with its reason, instead of a stale
  roster being used for lineups until the next day's alert.
- **Effort:** S
- **Risk:** Low
- **Measure:** — (one-off: 2 weeks with no "succeeded" run that delivered nothing)
- **Design:** `ops/designs/Q-020.md`
- **Decision:** —

### Q-015 · No record of which pushes went out
- **Status:** designed
- **Area:** `shq/notify.py` `push`, `picks/pp/publish.py`, `shq/run.py` (status.json), `docs/lib/core.js` (footer)
- **Rank:** 16
- **Added:** 2026-11-04 by the nightly pass, from `reviews/2026-11.md` "Ranked improvements" #4 and IDEAS.md "Proposed by monthly review"
- **Evidence:** `reviews/2026-11.md` (Usefulness): only `push_once` keys reach `state/alerts.json`, pruned after 21 days
  (`shq/notify.py:36`); digest, "lineup fixed" and weekly pushes use plain `push()` (`shq/run.py:120`, `:308`, `:321`) and leave
  no record, so the review couldn't say which injured starters were caught before lock in October. Still open Nov 4: no
  `state/pushes.json`, no "pushes" reference in `shq/` or `docs/`.
  Nov 11: still no `state/pushes.json`. Q-049 (1af7a32) added dedupe keys (`state/alerts.json`,
  `pick_lines_sent.json`), which keep a key per push, not its title or text. Q-032's and Q-049's Measures both need
  this log. Ranked 3 (was 4).
  Nov 13: still no `state/pushes.json`. `state/alerts.json` shows lineup pushes on Nov 8 and Nov 11 (Q-032) and one
  radar push a day since Nov 11 (Q-049), but not their text, and not the days nothing went out. Ranked 2 (was 3):
  Q-032's, Q-049's and Q-016's Measures all wait on it.
  Nov 14: still no `state/pushes.json`; `state/alerts.json` has no `nba-lineup:` key for Nov 12-13, and nothing can
  say whether a lineup push was due. Stays 2.
  Nov 15: still no `state/pushes.json`; no `nba-lineup:` key for Nov 12-14. Ranked 3 (was 2): Q-036 now has both of
  its checks flagged.
  Nov 16: still no `state/pushes.json`. Moves to 4 (Q-067 added at 3); whether `run.py` sent today's missed-kick push
  (Q-037) can't be told without it.
  Nov 18: still no `state/pushes.json`; no `nba-lineup:` key for Nov 16-17 and nothing says whether one was due (Q-032).
  Stays 5 (Q-067 shipped, Q-064 moved up).
  Nov 25: still no `state/pushes.json`; no `nba-lineup:` key since Nov 20 and nothing says whether one was due
  (Q-032). Ranked 11 (was 9).
  Nov 29: no new evidence. Ranked 12 (was 11): Q-076 added at 10.
  Dec 6: reviews/2026-12.md "Ranked improvements" #8 (Dec 1): "the only way to answer 'were injured starters caught
  before lock?' (0 football swap keys recorded since Nov 10)". Ranked 17 (was 12).
  Dec 20: no new evidence. Ranked 15 (was 13).
  Dec 27: no new evidence. Ranked 16 (was 15).
- **Expected impact:** "did we catch it before lock?" becomes answerable; a "Recent alerts" list on the site.
- **Effort:** S
- **Risk:** Low (the test must prove the ntfy topic never lands in the log; the repo is public)
- **Measure:** — (one-off: every `state/alerts.json` key from a week has a log entry)
- **Design:** `ops/designs/Q-015.md`
- **Decision:** —

### Q-075 · Pool picks: BTO and CFP cards swap picks on 1-2 point cover gaps, so the CHANGE alerts get tuned out
- **Status:** designed
- **Area:** `picks/pp/cards.py` (`build_cfp_slate`, `build_bto_slate`, `mark_changes`, `saved_vs_card`),
  `picks/pp/push.py` (the CHANGE line text), `picks/data/published/*.json` (what was last posted)
- **Rank:** 17
- **Added:** 2026-11-25 by the nightly improvement pass (docs/picks/history.md "Week 12", Lesson and "Differences";
  `picks/data/card_versions.json`)
- **Evidence:** docs/picks/history.md, Week 12 (graded Tue Nov 24): "the CFP card changed its pair in all four runs
  (UCLA + Arizona State Wed; Tennessee + Texas Tech Thu; Arizona State + Ohio State Fri; Texas Tech + Arizona State
  Sat), mostly on 1-2 point cover gaps", and "for the first time in three weeks Michael didn't act on the CHANGE alerts
  (Thursday BTO, Saturday CFP, Yahoo UNC all week)". Its Lesson: "when the card flips a pick on a 1-2 point cover gain,
  it's close to a coin flip, and four flips in four runs make the alerts easy to tune out. Proposal (planned, not
  built): keep a posted pick unless the new one is clearly better, and have each CHANGE line say whether it's a
  must-switch or a marginal one." `card_versions.json` week 12 cover chances: CFP Wed UCLA −3.5 54.2% + Arizona State
  +3.5 53.3%; Thu Tennessee +1.5 58.5% + Texas Tech −3.5 55.2%; Fri Arizona State 55.6% + Ohio State −3.5 55.2%. BTO's
  third bet moved from UCLA −3 (54.9%) to Texas Tech −3.5 (55.2%), a 0.3-point gain. The model is less calibrated than
  the market (`picks.brier_gap` +0.028: Brier 0.195 vs 0.168, n=444), so gaps this small are inside its error. The
  ignored alerts cost a lot this time (BTO $3,080, CFP 23,808 pts, which would have been 3rd): the later card was
  right, so the fix must keep the must-switch alerts loud, not just switch less. Overlaps Q-061 (Done: Yahoo-only
  keep rule) and Q-071 (scores his changes); neither touches BTO/CFP churn.
  Nov 26: the Wed Nov 25 draft card is out (`Pool picks: draft`, 21:26 CT); the week 13 card changes can't be
  counted until Saturday's final. Stays 5.
  Nov 27 (picks/data/card_versions.json): week 13 has 8 card versions from Wed 21:26 to Thu 13:20 CT, and the BTO bets
  (DEN −0.5, BUF −0.5, Ohio State −10.5, UCLA +6.5) and CFP pair (Mississippi State +19.5, UCLA +7.5) are the same in
  all 8, so no churn so far this week. f937446e (Thu 13:08 CT) also stopped status and CHANGE lines asking Michael to
  change picks he had already changed. The week's count waits for Saturday's final. Stays 5.
  Nov 29: week 13 cards: final Thu 21:15 CT (359cf2e6), refresh Sat 08:09 CT (fc4a036b); d0e3316f (Sat 18:50 CT)
  changed how the Yahoo card picks season flips (see Q-076). Change counts per version not tallied tonight. Stays 5.
  Dec 6: not re-read tonight. Ranked 7 (was 5): Q-077 and Q-005 ahead.
  Dec 13: the CFP and Yahoo cards are no longer built (`picks/pp/cards.py` `SEASON_OVER`); BTO runs to week 16
  (`picks/pp/pools.py` `SEASON_END`), so about two more cards this season. Not re-read tonight. Ranked 14 (was 7):
  little of this season left; worth deciding before next season.
  Dec 20: CFP is over; BTO runs through week 16, so its card changes are the only ones left this season. Ranked 16
  (was 14).
  Dec 27: no new evidence. Ranked 17 (was 16).
- **Expected impact:** fewer, clearer CHANGE pushes in BTO and CFP: a card only moves off its posted pick (or his saved
  one) for a clear gain, and each CHANGE line says "must switch" or "marginal", so the ones that matter get acted on.
- **Effort:** S-M
- **Risk:** Med (a keep margin set too wide keeps a worse pick, as week 12's UCLA would have been; test on weeks 9-12
  before choosing it)
- **Measure:** — (one-off: replay of weeks 9-12 card versions shows fewer pick changes per week at no loss in summed
  cover chance; then, after shipping, card changes per week and the share of "must switch" lines Michael acts on)
- **Design:** `ops/designs/Q-075.md`
- **Decision:** —

### Q-071 · Picks: nothing scores the picks Michael changed from the card (7 so far: card's side 6-1, his 2-5)
- **Status:** designed
- **Area:** `shq/health.py` `picks_health` (reads `picks/data/postmortem/*.json` `pools.*.differences`, written by
  `picks/pp/grade.py`); `shq/wrapup.py` shows only the count of differences
- **Rank:** 18
- **Added:** 2026-11-19 by the nightly improvement pass (own finding from health.json `sections.picks.details` and the
  postmortems)
- **Evidence:** health.json (08:55Z Nov 19) `sections.picks.details`: card 57-30 (`picks.card_ats` 0.655, n=87, weeks
  9-11) vs entered 67-49 (`entered_rate` 0.578, n=116, graded weeks 8-11). Week 8 had no posted card (entered 14-15),
  so the two rates don't cover the same picks; weeks 9-11 only, entered 53-34 (0.609) vs the card's 57-30 on the same
  87 games. The whole gap is the picks he changed: the postmortems' `differences` hold 7 (weeks 9-10; none in week 11),
  where the card's side went 6-1 and the entered side 2-5 (BTO: card 2-0, entered 1-1; Yahoo straight-up: card 4-1,
  entered 1-4). No health check or page reports how changed picks turn out. n=7 is far too few to conclude anything;
  this item only starts the count.
  Nov 22 (health run 08:55Z): unchanged: card 57-30 (0.655, n=87) vs entered 67-49 (0.578, n=116); week 12's
  differences arrive with the Tue Nov 24 postmortem. Stays 19.
  Nov 25 (week 12 postmortem, `picks/data/postmortem/2026-w12.json` and docs/picks/history.md "Week 12"): the
  `differences` list this design reads holds only 1 (Yahoo N. Carolina@Virginia: card Virginia won, entered UNC
  lost), but Michael's BTO and CFP entries also differed: BTO entered UCLA −3 (lost) where the card had Texas Tech
  −3.5 (won); CFP entered UCLA −3.5 (lost) where the card had Texas Tech −3.5 (won). `grade.py` only lists a
  difference when both sides picked the same game, so a pick moved to another game (the usual BTO/CFP case) is
  missed. Counting those, weeks 9-12: card's side 9-1, entered 2-8 (n=10; was 6-1 vs 2-5 on n=7). Week 12 card
  19-6 vs entered 18-7 in Yahoo, BTO card +$6,140 vs entered +$3,060, CFP card +23,808 vs 0. The design must
  count pick-level differences by pool slot, not by game. Ranked 9 (was 21): the count already shows a pattern
  worth checking each week, and it is Low risk.
  Nov 26: no new graded week (week 13 grades Tue Dec 1). Stays 9.
  Nov 27: no new graded week (week 13 grades Tue Dec 1). Stays 9.
  Nov 29 (health run 08:55Z): no new graded week (week 13 grades Tue Dec 1); card 81-36 (`picks.card_ats` 0.692,
  n=117) vs entered 88-58 (0.603, n=146). Stays 9.
  Dec 6 (health run 08:55Z): week 13 graded: card 100-48 (`picks.card_ats` 0.676, n=148; week 13 alone 19-12) vs
  entered 107-70 (0.605, n=177). Override picks not split out yet. Ranked 12 (was 9).
  Dec 13 (health run 08:55Z): week 14 graded: `picks.card_ats` 0.686 (n=159), so the card is 109-50 (was 100-48), 9-2
  for the newly graded picks. Entered picks not re-read tonight. With Yahoo and CFP finished (`SEASON_OVER`), few
  overrides are left to score this season. Ranked 15 (was 12).
  Dec 20 (health run 08:55Z): graded weeks now 8-15, but the card is still 109-50 (`picks.card_ats` 0.686, n=159), so
  week 15 added no graded card picks. Ranked 17 (was 15).
  Dec 27 (health run 08:55Z): graded weeks now 8-16; the card is 111-51 (`picks.card_ats` 0.685, n=162; week 16 added
  2-1), the entered picks 116-73 (0.614). Ranked 18 (was 17).
- **Expected impact:** Michael sees, week by week, whether his changes to the card win more or less than the card's
  side, before deciding to override it again; `entered_rate` stops mixing in weeks with no card.
- **Effort:** S
- **Risk:** Low (two info rows and a note in health.json; no card, page or push change)
- **Measure:** — (one-off: health.json shows `picks.override_card` 6-1 and `picks.override_entered` 2-5 on n=7, and
  entered 53-34 on card weeks; then the rows grow each graded week)
- **Design:** `ops/designs/Q-071.md`
- **Decision:** —

### Q-076 · Picks: nothing scores the Yahoo card's own season flips (the Nov 27 rule moved 3 picks, all lost)
- **Status:** designed
- **Area:** `picks/pp/cards.py` (`season_adopt`, `keep_saved_picks`, the card row's `why`), `picks/pp/grade.py`
  (postmortem), `shq/health.py` `picks_health`
- **Rank:** 19
- **Added:** 2026-11-29 by the nightly improvement pass (own finding from commit d0e3316f and the week 13 card files)
- **Evidence:** d0e3316f (Sat Nov 28 18:50 CT, "Yahoo picks: score switches by chance of 1st (only 1st pays), not
  finishing place"): Michael, Nov 28: "Only 1st place in yahoo pool wins anything." The commit says the Nov 27
  place-protecting rule (adc5eb75) "moved him off Colorado, Virginia and Oklahoma (all won)". The week 13 Yahoo card
  as published (`picks/data/published/2026-w13-yahoo.json`, stage refresh) has UCF, Virginia Tech and Missouri, and
  picks/data/cards.json still carries the Nov 27 reason on one of them ("Season: 74% of Yahoo on UCF; matching protects
  your #4"). The season-sim rule has been rewritten twice in two days (Nov 27, Nov 28) on the strength of single-week
  results, and nothing records which card picks were season flips or how they did: the postmortem's `card.picks` keep
  pick, wager and result but no `why`, card_versions.json has 0 "Season:" rows, and `picks.card_ats` (0.692, n=117)
  mixes them in with every other pick. n=3 (one week, one rule) is far too few to judge the rule; the point is to
  count it before it is changed again.
  Dec 6 (health run 08:55Z): week 13 graded (card 19-12 for the week, all pools mixed); the 3 season flips are still
  not counted anywhere. Ranked 13 (was 10).
  Dec 13: Yahoo's season ended Dec 5 (`picks/pp/cards.py` `SEASON_OVER`), so the season-flip rule makes no more Yahoo
  picks this year; the 3 flips are still not counted anywhere. Worth building before next season, not now. Ranked 16
  (was 13).
  Dec 20: no new evidence (Yahoo's season ended Dec 5). Ranked 18 (was 16).
  Dec 27: no new evidence. Ranked 19 (was 18).
- **Expected impact:** each week Michael and any session see "season flips: W-L, and the chance of 1st they were
  worth", so a rule change rests on a running record rather than the last Saturday.
- **Effort:** S
- **Risk:** Low (one field on the published card, two info rows in health.json; no pick changes)
- **Measure:** — (one-off: after week 14 grades, health.json shows `picks.season_flips` with week 13's 3 counted, 0-3,
  or the corrected tally if the week 13 postmortem disagrees with the commit message)
- **Design:** `ops/designs/Q-076.md`
- **Decision:** —

### Q-024 · The picks health check scores Yahoo straight-up picks against a spread break-even
- **Status:** designed
- **Area:** `shq/health.py` `picks_health` and the `picks.card_ats` floor (line 71); `picks/data/postmortem/*.json`
- **Rank:** 20
- **Added:** 2026-11-05 by the nightly pass (own finding from health.json `sections.picks` and
  `picks/data/postmortem/2026-w09.json`)
- **Evidence:** `picks.card_ats` = 0.733 (22-8, n=30, baseline set Nov 4) is labelled "Posted card picks that won against the
  spread" and judged against a 52.4% floor (the -110 break-even). But 25 of the 30 graded picks are Yahoo pick'em winners,
  picked straight up (week 9: Yahoo 18-7, BTO 3-0, CFP 1-1; week 8's postmortem has no card picks). Straight-up winners are
  much easier to hit than spreads, so the check reads "ok" almost regardless of skill, and it is the Measure for Q-023. The
  same files grade the entries (32-27); in week 9 the entry differed from the card on 5 picks, card 5-0, entry 1-4
  (`differences` in the postmortem; the saved-picks check built Nov 4 now flags such differences before lock).
  Nov 10: unchanged (`graded_weeks` still 8 and 9); week 10's postmortem lands Tue Nov 10 8pm CT.
  Nov 11 (health run 08:55Z): `picks.card_ats` is now a flag: 0.678 (40-19, n=59) against its 0.733 baseline, watch
  (tolerance 0.08). Week 10's postmortem: Yahoo straight-up 16-9, BTO spreads 1-2, CFP 1-0. Over weeks 9-10 the card's
  spread picks (BTO + CFP) went 6-3 and its Yahoo straight-up picks 34-16; one number mixes the two, so the watch
  can't say which slipped. Entries 50-38 (0.568). Ranked 4 (was 9).
  Nov 13 (health run 08:55Z): unchanged: `picks.card_ats` 0.678 (n=59), on watch for the third night; `picks.brier_gap`
  0.028 and `picks.stale_cover` 0.616 still equal their baselines (the backtest file is still `2026_w1-8.json`). Stays 4.
  Nov 14 (health run 08:55Z): unchanged: `picks.card_ats` 0.678 (40-19, n=59, `graded_weeks` 8-10), on watch for the
  fourth night; entries 50-38. Ranked 5 (was 4).
  Nov 15 (health run 08:55Z): unchanged: `picks.card_ats` 0.678 (40-19, n=59, graded weeks 8-10), on watch for the
  fifth night; entries 50-38 (0.568). Stays 5.
  Nov 16 (health run Nov 15 15:54Z): unchanged: `picks.card_ats` 0.678 (n=59) on watch vs 0.733. Moves to 6.
  Nov 17 (health run 08:55Z): unchanged: `picks.card_ats` 0.678 (n=59) on watch vs 0.733; backtest file still
  `2026_w1-8.json`. Ranked 7 (was 6).
  Nov 18 (health run 08:55Z): week 11 is graded: `picks.card_ats` 0.655 (n=87; was 0.678 on n=59), on watch for the
  eighth night vs 0.733, still Yahoo straight-up and spread picks in one number against a spread break-even. Ranked 6
  (was 7).
  Nov 20 (health run 08:55Z): unchanged (`picks.card_ats` 0.655, n=87, on watch vs 0.733). Ranked 7 (was 6).
  Nov 21 (health run 08:55Z): unchanged (`picks.card_ats` 0.655, 57-30, n=87, watch vs 0.733; entries 67-49).
  Ranked 8 (was 7).
  Nov 22 (health run 08:55Z): unchanged (`picks.card_ats` 0.655, 57-30, n=87, watch vs 0.733; graded weeks 8-11;
  entries 67-49); week 12 grades at the Tue Nov 24 postmortem. Stays 8.
  Nov 23 (health run 08:55Z): unchanged (`picks.card_ats` 0.655, 57-30, n=87, watch vs 0.733; entries 67-49); week
  12 grades at the Tue Nov 24 postmortem. Ranked 9 (was 8).
  Nov 24 (health run 08:55Z): unchanged (`picks.card_ats` 0.655, 57-30, n=87, watch vs 0.733; graded weeks 8-11);
  week 12 grades at today's postmortem. Ranked 10 (was 9).
  Nov 25 (health run 08:55Z): week 12 graded: `picks.card_ats` 0.692 (81-36, n=117; was 0.655 n=87), still on watch
  vs 0.733; graded weeks 8-12; entries 88-58 (`entered_rate` 0.603). Still Yahoo straight-up and spread picks in one
  number. Ranked 12 (was 10).
  Nov 26: unchanged (`picks.card_ats` 0.692, n=117, on watch vs 0.733; still Yahoo straight-up and spread in one
  number). Stays 12.
  Nov 27: unchanged (`picks.card_ats` 0.692, n=117, on watch vs 0.733; still Yahoo straight-up and spread in one
  number). Stays 12.
  Nov 29: unchanged (`picks.card_ats` 0.692, n=117, on watch vs 0.733; still Yahoo straight-up and spread in one
  number). Ranked 13 (was 12): Q-076 added at 10.
  Dec 6 (health run 08:55Z): `picks.card_ats` 0.676 (n=148, was 0.692 n=117), on watch vs 0.733; still Yahoo
  straight-up and spread in one number. Ranked 18 (was 13).
  Dec 13 (health run 08:55Z): `picks.card_ats` 0.686 (n=159, was 0.676 n=148), on watch vs 0.733; still Yahoo
  straight-up and spread in one number. Yahoo and CFP are finished for Michael (`SEASON_OVER`), so only BTO adds picks
  until week 16. Stays 18.
  Dec 20 (health run 08:55Z): `picks.card_ats` 0.686 (n=159) unchanged, on watch vs 0.733. Ranked 19 (was 18).
  Dec 27 (health run 08:55Z): `picks.card_ats` 0.685 (n=162, was 0.686 n=159), on watch vs 0.733. Ranked 20 (was 19).
- **Expected impact:** a picks score that means something: BTO and CFP spread picks against 52.4%, Yahoo against the
  market favourite's straight-up record on the same games. Feeds Q-013's scorecard and Q-023's decision.
- **Effort:** S
- **Risk:** Low (health job only; the `picks.card_ats` baseline resets)
- **Measure:** — (one-off: separate spread and straight-up checks, each with its own floor)
- **Design:** `ops/designs/Q-024.md`
- **Decision:** —

### Q-018 · The What to do card contradicts itself
- **Status:** designed
- **Area:** `shq/waivers.py` (drop protection), `shq/advice.py` (What to do card), IR-slot lines
- **Rank:** 21
- **Added:** 2026-11-04 by the nightly pass, from `reviews/2026-11.md` "Ranked improvements" #7 and IDEAS.md "Proposed by monthly review"
- **Evidence:** `reviews/2026-11.md` (Usefulness, Nov 1, Guillotine page at 375px): Bids said "No free agent adds a point to your
  lineup" while Waiver adds said "Add Bryce Young … lineup +2.0/gm"; that add dropped J.K. Dobbins, whom Lineup moves said to
  start this week. Stempak and Bro-vid19 both cited a 9-day-old "ruled out" note (Oct 23) on an IR-slot line. Likely cause
  (not confirmed): `waivers.py:116` protects the best lineup on rest-of-season points, not this week's starters. No commits to
  `waivers.py` or `advice.py` since Nov 3 08:38 CT.
  Nov 7 nightly pass (replay of all 327 committed `lineups.json` snapshots, Oct 31-Nov 7 04:38Z, football leagues): a waiver
  drop was this week's start in 114 snapshots, 4 players: Kimani Vidal, Bro-vid19 (92, Nov 4-6: "Montgomery OUT → start
  Kimani Vidal" next to "Add Bryce Young … for Kimani Vidal"), J.K. Dobbins (11, Nov 1), Tre Tucker (6) and Zach Charbonnet
  (5), Guillotine, Nov 3-4. Cause confirmed: `waivers.adds()` protects the best lineup on rest-of-season ppg only
  (`waivers.py:116`). Guillotine add lines claiming "lineup +X/gm" that Bids didn't list: Bryce Young 208, Juwan Johnson 85,
  Brenton Strange 15, Jayden Daniels 4 (two horizons, neither labelled). IR lines citing a 3+ day old note: Montgomery
  (Oct 23 note, Stempak and Bro-vid19, 104 each, to Nov 1), Shaheed (2, Nov 3); `run.better_news()` (`run.py:68`) only
  refreshes notes under 30 characters. Also: Bro-vid19 lists Waiver adds while its IR line says ESPN blocks adds and drops
  (233 snapshots, incl. today). Today's snapshot has 0 cases, but `waivers.py` is unchanged since Oct 31: dormant, not
  fixed. Ranked 2 (was 13): it touches lineup decisions every week, with exact cases.
  Nov 9: ranked 3 (Q-036 moved above it); `waivers.py` still unchanged since Oct 31 (46076da), so the drop-protection
  cause stands; snapshots not replayed tonight.
  Nov 10: no change (no commit to `shq/` in 36 hours; `waivers.py` last changed Oct 31, 46076da). Ranked 2.
  Nov 11 (lineups.json 06:50Z): no football waiver drop is this week's start except same-position K/DEF upgrades (drop
  the starter, start the add), so the cause is dormant, not fixed: `waivers.py` still unchanged since Oct 31
  (46076da). Bro-vid19 still lists Waiver adds under two IR lines that say ESPN blocks adds and drops (Q-051 gave the
  NBA add lists an "IR first" line; football didn't get one), and Garrett Wilson's IR line cites a Nov 6 note. Several
  sibling contradictions were fixed Nov 10 (Q-047, Q-048, Q-050, Q-051). Ranked 5 (was 2).
  Nov 13: `waivers.py` still unchanged since Oct 31 (46076da); snapshots not replayed tonight. Ranked 7 (was 5): Q-064
  and Q-036 now have fresher, measured evidence.
  Nov 14: `waivers.py` still unchanged since Oct 31 (46076da); snapshots not replayed tonight. Stays 7.
  Nov 15: `waivers.py` changed Nov 14 (db6712f) for the handcuff rule only (`cuff_check`); `adds` still protects the
  rest-of-season best lineup (`lineup(slots, roster)`, waivers.py:217), not this week's lineup-move starts. Stays 7.
  Nov 29: no new evidence. Ranked 15 (was 14): Q-076 added at 10.
  Dec 20: no new evidence. Ranked 20 (was 19).
  Dec 27: no new evidence. Ranked 21 (was 20).
- **Expected impact:** one consistent set of moves per league; no drop of a player the card says to start.
- **Effort:** S-M
- **Risk:** Low
- **Measure:** — (one-off: no league page where a waiver drop is also a lineup-move start)
- **Design:** `ops/designs/Q-018.md`
- **Decision:** —

### Q-013 · Model health scorecard on the site
- **Status:** designed
- **Area:** site (`docs/lib/`, owned by the dashboard redesign session)
- **Rank:** 22
- **Added:** 2026-11-03
- **Evidence:** health.json is published at `/data/health.json` but nothing shows it. Michael only learned about the Nov 3
  War Room findings because he asked. Nov 5: `docs/lib/core.js` still loads only lineups, weekly, status, digest and
  pick_lines (`FILES`, line 9); the Nov 4 health run (13 ok, 1 weak, 5 waiting, 4 info) is visible nowhere on the site.
  Nov 6: the Nov 5 run turned two NBA radar checks to drift (11 ok, 2 drift, 1 weak, 5 waiting, 4 info; Q-036), and
  nothing on the site or in a push says so; the new Players page (Q-027) is loaded through `SHQ.loadFile`, which this
  card could reuse for `health.json`. Nov 7: the Nov 6 run (12 ok, 1 drift, 1 weak, 5 waiting, 4 info) is still shown
  nowhere on the site. Nov 8: the Nov 7 run (11 ok, 1 drift, 2 weak, 5 waiting, 4 info) turned `radar.edge` weak
  (Q-036), and the site still shows none of it.
  Nov 9: the Nov 8 run (11 ok, 1 drift, 2 weak, 5 waiting, 4 info) is still shown nowhere on the site.
  Nov 10: the Nov 10 run (12 ok, 1 drift, 1 weak, 5 waiting, 4 info) cleared the cut-odds flag (`wr.cut_skill` ok,
  Q-012) and kept both radar flags (Q-036); the site shows none of it.
  Nov 11: the Nov 11 run (12 ok, 2 watch, 7 waiting, 9 info, 0 errors) put `rec.win_brier` and `picks.card_ats` on
  watch; `docs/lib/` and `docs/index.html` still never load health.json.
  Nov 13: the Nov 13 run (14 ok, 2 watch, 1 weak, 7 waiting, 21 info, 0 errors) turned `radar.edge` weak again
  (Q-036); `docs/lib/core.js` and `docs/index.html` still never load health.json. Ranked 9 (was 10).
  Nov 14: the Nov 14 run (14 ok, 2 watch, 1 weak, 7 waiting, 21 info, 0 errors) kept `radar.edge` weak (Q-036);
  `docs/lib/core.js` and `docs/index.html` still never load health.json. Stays 9.
  Nov 15: the Nov 15 run (13 ok, 3 watch, 1 weak, 7 waiting, 21 info, 0 errors) added `radar.held` to the watch list
  (Q-036); `docs/lib/core.js` and `docs/index.html` still never load health.json. Stays 9.
  Nov 21: the Nov 21 run (13 ok, 5 watch, 4 weak, 7 waiting, 18 info, 0 errors) added `radar.held` to the watch
  list again and a new `values` section (`pv.in_QB`, `pv.in_WR`, waiting); `docs/lib/core.js` and `docs/index.html`
  still never load health.json.
  Nov 22: the run (13 ok, 5 watch, 4 weak, 7 waiting, 18 info, 0 errors) is unchanged in counts from Nov 21;
  `docs/lib/core.js` and `docs/index.html` still never load health.json. Stays 11.
  Nov 23: the run (13 ok, 5 watch, 4 weak, 7 waiting, 18 info, 0 errors) is unchanged in counts from Nov 22.
  Ranked 12 (was 11).
  Nov 24: the run is 16 ok, 4 watch, 3 weak, 5 waiting, 19 info, 0 errors (Nov 23: 13 ok, 5 watch, 4 weak, 7
  waiting, 18 info). Ranked 13 (was 12).
  Nov 25: the run is 18 ok, 2 watch, 0 drift, 3 weak, 5 waiting, 19 info, 0 errors (Nov 24: 16 ok, 4 watch);
  `docs/lib/core.js` and `docs/index.html` still never load health.json. Ranked 15 (was 13).
  Nov 26: the run is 17 ok, 2 watch, 1 drift, 3 weak, 5 waiting, 19 info, 0 errors (Nov 25: 18 ok, 0 drift; the
  change is `radar.held`). `docs/lib/core.js` and `docs/index.html` still never load health.json. Stays 15.
  Nov 29: no new evidence. Ranked 16 (was 15): Q-076 added at 10.
  Dec 20: no new evidence. Ranked 21 (was 20).
  Dec 27: no new evidence. Ranked 22 (was 21).
- **Expected impact:** a glance at which models are trustworthy this week (ok / watch / drift / weak per model, tap for the checks).
- **Effort:** S
- **Risk:** Low
- **Measure:** —
- **Design:** `ops/designs/Q-013.md`
- **Decision:** —

### Q-011 · One guillotine model: the dashboard and War Room v2 still give different numbers
- **Status:** designed
- **Area:** `shq/guillotine.py` (dashboard, Today tab, cut-risk push) vs `warroom/` (War Room v2, bids.json, Tuesday checks)
- **Rank:** 23
- **Added:** 2026-11-03 (claude-audit item 1, option 4)
- **Evidence:** On Nov 3 the two models disagree for the same week 9: MoneyManChas cut risk 17.0% (dashboard) vs 21.5% (v2),
  robert8063 14.3% vs 12.6%, my projection 119.1 vs 118.8. They use different swings (dashboard per-player position SDs,
  about 27 per team; v2 measured 22), different price models (dashboard: boldest past bid share, $10 reserve per bid; v2:
  calibrated ladder, $5 reserve across all bids) and different values (dashboard: points gained; v2: win odds). The site shows
  the dashboard's bids, the Tuesday push uses v2's. Audit item 1 ("three models give three sets of numbers") recommended folding
  them into one after the redesign. Nov 4 health run, first scored waiver run (week 8): the dashboard's likely prices missed
  by $12.4 (`gd.dash_price_mae`, n=8) vs v2's $8.3 (`rec.est_mae`, n=6); the dashboard put Puka Nacua, Javonte Williams and
  Jonathan Taylor all at $43 (winners paid $57, $34, $27), v2 at $27, $33, $33.
  Nov 10 (health run of 08:55Z): the first same-week score as shown before kickoff. Week 9 (MoneyManChas cut): v2 gave
  him 32.1% and ranked him 1st (`gd.v2_skill` +0.507, n=1); the dashboard ranked him 2nd (`gd.dash_skill` −0.142 over
  weeks 8-9, n=2). Log-loss 1.136 vs 2.683, coin toss 2.35. Prices unchanged ($12.4 vs $8.3, one run). Tonight they
  also disagree on what I can do: the tab's week 10 Bids list Harold Fannin Jr., Pat Freiermuth, Brenton Strange and
  T.J. Hockenson as "priced out" (rivals $3-4, my max $0), while bids.json calls Strange, Freiermuth and Tyler Higbee
  "Add free" (waivers closed until Wed Nov 11). And v2 was still on week 9 at 3:55am CT Tue while the dashboard was on
  week 10 (late build, Q-037). Samples are 1-2 weeks. Ranked 11 (was 20).
  Nov 11: the Guillotine league page's bids, fix and adds now follow v2 (Q-044 and Q-050, verified tonight); the
  cut-risk numbers (Today tab, cut-risk push) still come from the dashboard model. Prices: dashboard $10.2
  (`gd.dash_price_mae`, n=16) vs v2 $7.6 (`rec.est_mae`, n=7); cut odds still n=1-2. Ranked 18 (was 11).
  Nov 13: unchanged in the Nov 13 run (`gd.v2_skill` +0.507 n=1, `gd.dash_skill` −0.142 n=2; prices $10.2 vs $7.6).
  Ranked 15 (was 18).
  Nov 14: unchanged in the Nov 14 run (`gd.v2_skill` +0.507 n=1, `gd.dash_skill` −0.142 n=2; prices $10.2 vs $7.6).
  Stays 15.
  Nov 15: unchanged in the Nov 15 run (`gd.v2_skill` +0.507 n=1, `gd.dash_skill` −0.142 n=2; prices $10.2 vs $7.6).
  Stays 15.
  Nov 17 (health run 08:55Z): week 10's cut is in for both, as shown before kickoff. `gd.dash_skill` −0.183 (n=3,
  weeks 8-10) is weak for the first time (baseline set tonight, floor 0.0): the dashboard ranked the cut teams 10th, 2nd
  and 6th. `gd.v2_skill` +0.068 (n=2, still waiting): v2 ranked them 1st and 6th. Same weeks: log-loss v2 2.097 vs
  dashboard 2.721 (coin toss 2.299). Prices unchanged ($10.2 vs $7.6). The dashboard model, which still feeds the Today
  tab and the cut-risk push, is now below a coin toss while v2 is above it. Ranked 11 (was 16).
  Nov 18 (health run 08:55Z): unchanged (`gd.dash_skill` −0.183 n=3, weak; `gd.v2_skill` +0.068 n=2, waiting; log-loss
  v2 2.097 vs dashboard 2.721, coin toss 2.299); week 11's cut adds with the Nov 24 run. Ranked 10 (was 11).
  Nov 20 (health run 08:55Z): unchanged (`gd.dash_skill` −0.183 n=3, weak; `gd.v2_skill` +0.068 n=2, waiting);
  week 11's cut adds with the Nov 24 run. Ranked 11 (was 10).
  Nov 21: unchanged (`gd.dash_skill` −0.183 n=3, weak; `gd.v2_skill` +0.068 n=2, waiting; log-loss v2 2.097 vs
  dashboard 2.721). Ranked 12 (was 11).
  Nov 22: unchanged (`gd.dash_skill` −0.183 n=3, weak; `gd.v2_skill` +0.068 n=2, waiting; log-loss v2 2.097 vs
  dashboard 2.721); week 11's cut adds with the Nov 24 run. Stays 12.
  Nov 23: unchanged (`gd.dash_skill` −0.183 n=3, weak; `gd.v2_skill` +0.068 n=2, waiting; log-loss v2 2.097 vs
  dashboard 2.721, coin toss 2.299). Ranked 13 (was 12).
  Nov 24 (week 11 added): `gd.dash_skill` −0.04 (n=4; was −0.183 n=3), still weak vs floor 0; `gd.v2_skill` +0.201
  (n=3; was +0.068 n=2), now ok. Same weeks: log-loss v2 1.752 vs dashboard 2.333 (coin toss 2.244); the cut team's
  rank in v2 [1, 6, 1] vs the dashboard [10, 2, 6, 1]. Three weeks now favor building the one model on v2. Ranked 14
  (was 13).
  Nov 25: unchanged (`gd.dash_skill` −0.04 n=4 weak vs floor 0; `gd.v2_skill` +0.201 n=3 ok; log-loss v2 1.752 vs
  dashboard 2.333, coin toss 2.244); week 12's cut adds after Sunday. Ranked 16 (was 14).
  Nov 26: unchanged (`gd.dash_skill` −0.04 n=4 weak vs floor 0; `gd.v2_skill` +0.201 n=3); week 12's cut adds after
  Sunday's games. Stays 16.
  Nov 27: unchanged (`gd.dash_skill` −0.04 n=4 weak vs floor 0; `gd.v2_skill` +0.201 n=3); the next cut is scored
  after Sunday Nov 29's games. Stays 16.
  Nov 29: unchanged (`gd.dash_skill` −0.04 n=4 weak vs floor 0; `gd.v2_skill` +0.201 n=3); the next cut is scored
  after Sunday Nov 29's games. Ranked 17 (was 16).
  Dec 13 (health run 08:55Z, `sections.guillotine`): same weeks, War Room v2 log-loss 1.534 vs the dashboard's 1.984
  (coin toss 2.119); `gd.v2_skill` 0.257 (n=5), `gd.dash_skill` 0.064 (n=6). Since Dec 12 (2f9eaa20) v2 counts games
  already played (Q-002), the prerequisite this item named. Ranked 21 (was 22).
  Dec 20 (health run 08:55Z): `sections.guillotine`, same weeks: War Room v2 log-loss 1.527 vs the dashboard's 1.925
  (coin toss 2.046); `gd.v2_skill` 0.232 (n=6), `gd.dash_skill` 0.059 (n=7). Ranked 22 (was 21).
  Dec 27 (health run 08:55Z): `sections.guillotine`, same weeks: War Room v2 log-loss 1.48 vs the dashboard's 1.82
  (coin toss 1.964); `gd.v2_skill` 0.222 (n=7), `gd.dash_skill` 0.073 (n=8). Ranked 23 (was 22).
- **Expected impact:** one answer everywhere (site, push, AI write-up); fixes found in one model reach every screen.
- **Effort:** M (dashboard reads bids.json for odds and bids; keeps its live Sunday locking until Q-002 lands)
- **Risk:** Med (the cut-risk push and Today tab change source)
- **Measure:** `gd.v2_skill` vs `gd.dash_skill` (which predicted cuts better as shown), `gd.dash_price_mae` vs `rec.est_mae`
- **Design:** `ops/designs/Q-011.md`
- **Decision:** —

### Q-012 · Cut odds are no better than a coin toss
- **Status:** designed
- **Area:** War Room v2 (`warroom/model.js` `simulate`), dashboard (`shq/guillotine.py`)
- **Rank:** 24
- **Added:** 2026-11-03 by the first model-health run
- **Evidence:** Rebuilding each of the 8 past weeks from Sleeper's projections, the team actually cut ranked 14th, 11th, 9th,
  1st, 1st, 11th, 1st and 10th by predicted risk (average 7th). At the measured 22-pt swing the cut odds score a log-loss of
  2.71 vs 2.66 for treating every team as equally likely (skill −1.7%); wider swings score better (27: +0.7%, 36: +2.3%), and
  the measured swing can't fix the ordering. The dashboard gave week 8's cut team 1.9% before kickoff (10th of 11). 8 cuts is
  a small sample, and the 22-pt swing is measured on the same weeks (in-sample). Nov 4: still the only health flag
  (`wr.cut_skill` −0.017, floor 0.0, n=8, status weak); week 9's cut (after Mon Nov 9's game) adds a 9th case.
  Nov 5: unchanged (same run); `gd.v2_skill` still waiting (n=0), `gd.dash_skill` −0.653 (n=1).
  Nov 6: unchanged in the Nov 5 run (−0.017, n=8, best swing 36); the 9th cut lands after Mon Nov 9's game.
  Nov 7 nightly pass (read-only replay of weeks 1-8 for the design): 36 is only the edge of the health grid (14-36); in
  sample, skill keeps rising to +2.7% at a 45-55 swing. Chosen out of sample (leave one week out), every fix loses to a coin
  toss: one wider swing −5.8%, odds shrunk toward equal −3.6%, heavier tails −2.9%, per-team swing −5.7%; the chosen swing
  jumps between 27 and 120 by left-out week. If the 22-pt model were right, a log-loss of 2.71 or worse over 8 cuts happens
  about 9% of the time. Week 9's two models agree on order (bottom two 29.5%/29.5% v2 vs 26.6%/23.0% dashboard). And my FAAB
  is $10 ($5 spendable, bids.json Fri 8:51am CT: 9 Add free, 5 Skip), so the bid impact is small now. Ranked 12 (was 11).
  Nov 8: unchanged in the Nov 7 run (−0.017, n=8, best swing 36).
  Nov 9: unchanged in the Nov 8 run (−0.017, n=8, best swing 36); the 9th cut lands after Mon Nov 9's game.
  Nov 10 (Nov 10 run): week 9's cut is in (n=9) and the flag cleared. The cut team was ranked 1st by predicted risk
  (ranks now 14, 11, 9, 1, 1, 11, 1, 10, 1; average 6.6); `wr.cut_skill` +0.032 at the 22-pt swing (was −0.017), ok
  against its baseline; a 36-pt swing still scores best (+5.4%), all in-sample. As shown before kickoff, v2 gave the
  week 9 cut team 32.1% (`gd.v2_skill` +0.507, n=1; `gd.dash_skill` −0.142, n=2). One good week doesn't settle it:
  the Nov 7 replay found every fix lost out of sample. Ranked 15 (was 13).
  Nov 11: unchanged in the Nov 11 run (`wr.cut_skill` +0.032, n=9; best swing 36, +5.4%, in-sample).
  Nov 13: unchanged in the Nov 13 run (`wr.cut_skill` +0.032, n=9; `wr.best_sd` 36). Week 10's cut adds a 10th case
  with the Nov 17 run. Ranked 20 (was 24).
  Nov 14: unchanged in the Nov 14 run (`wr.cut_skill` +0.032, n=9; `wr.best_sd` 36). Stays 20.
  Nov 15: unchanged in the Nov 15 run (`wr.cut_skill` +0.032, n=9; `wr.best_sd` 36). Stays 20.
  Nov 17 (health run 08:55Z): week 10's cut (10th case) was ranked 8th by predicted risk; ranks now 14, 11, 9, 1, 1,
  11, 1, 10, 1, 8 (average 6.7). `wr.cut_skill` −0.009 at the 22-pt swing is weak again (floor 0.0; was +0.032, n=9);
  in-sample by swing (`cuts_by_swing`): 27 +1.4%, 32 +2.5%, 36 +2.9% (`wr.best_sd` 36), still in-sample. Both models as
  shown also missed week 10 (6th of the field each, see Q-011). The Nov 7 leave-one-week-out replay found no fix that
  beat a coin toss; rerun it with 10 weeks before any change. Ranked 12 (was 21).
  Nov 18: unchanged (`wr.cut_skill` −0.009 n=10, weak; `wr.best_sd` 36, in-sample). Ranked 11 (was 12).
  Nov 20: unchanged (`wr.cut_skill` −0.009 n=10, weak; best swing 36 pts at +0.029, in-sample). Ranked 12 (was 11).
  Nov 21: unchanged (`wr.cut_skill` −0.009 n=10, weak; real cut ranks 14, 11, 9, 1, 1, 11, 1, 10, 1, 8; best
  swing 36 pts, in-sample). Ranked 13 (was 12).
  Nov 22: unchanged (`wr.cut_skill` −0.009 n=10, weak; best swing 36 pts, in-sample). Stays 13.
  Nov 23: unchanged (`wr.cut_skill` −0.009 n=10, weak; best swing 36 pts, in-sample). Ranked 14 (was 13).
  Nov 24: `wr.cut_skill` +0.026 (n=11; was −0.009 n=10) now ok vs baseline −0.017; week 11's cut team was v2's #1.
  The 36-pt swing scores +0.054 in-sample (`cuts_by_swing`), the shipped 21-pt one +0.026. Still small n. Ranked 15
  (was 14).
  Nov 25: unchanged (`wr.cut_skill` +0.026 n=11 ok; best swing 36 pts in-sample). Ranked 17 (was 15).
  Nov 27: unchanged (`wr.cut_skill` +0.026 n=11 ok; `wr.best_sd` 36 in-sample). Stays 17.
  Nov 29: unchanged (`wr.cut_skill` +0.026 n=11 ok; `wr.best_sd` 36 in-sample). Ranked 18 (was 17).
  Dec 13 (health run 08:55Z): `wr.cut_skill` +0.051 (n=13; was +0.026 n=11), ok vs −0.017; `wr.best_sd` 32
  (in-sample). 2f9eaa20 (Dec 12) replayed weeks 1-13: the team really cut was v2's top pick 6 of 13 times before
  kickoff and 11 of 13 on Monday morning; pregame log loss 2.28 vs 2.43 for a blind guess (warroom/README.md). Ranked
  22 (was 23).
  Dec 20 (health run 08:55Z): `wr.cut_skill` +0.05 (n=14; was +0.051 n=13), ok vs −0.017; `wr.best_sd` 32. Ranked 23
  (was 22).
  Dec 27 (health run 08:55Z): `wr.cut_skill` +0.06 (n=15; was +0.05 n=14), ok vs −0.017; `wr.best_sd` 32. Ranked 24
  (was 23).
- **Expected impact:** cut risk and win odds drive every bid value. If cuts are mostly upsets, both models are too sure who is
  safe, so win-odds gains (and bids) are spread too wide between players. Better-calibrated odds = better $ values.
- **Effort:** S to test, M to change
- **Risk:** Med (moves every bid value)
- **Measure:** `wr.cut_skill`, `gd.v2_skill`, `gd.dash_skill`, `wr.best_sd` in health.json
- **Design:** `ops/designs/Q-012.md`
- **Decision:** —

### Q-019 · The picks backup has never worked for real
- **Status:** designed
- **Area:** `.github/workflows/picks-backup.yml`, `.github/workflows/run.yml`, `picks/pp/http.py`, GitHub secret `CFBD_API_KEY`
- **Rank:** 25
- **Added:** 2026-11-04 by the nightly pass, from `reviews/2026-11.md` "Ranked improvements" #8 and IDEAS.md "Proposed by monthly review"
- **Evidence:** `reviews/2026-11.md` (Reliability): the backup's crons ran 4-7h late every time (Wed 9:45pm slot at 5:25am Thu;
  Sat 8:45am at 1:45pm, after CFP's 11am lock), and `pp/http.py:48` raises on any uncached CFBD call without a key. Nov 4:
  `gh secret list` still has no `CFBD_API_KEY` (NTFY_TOPIC, TOKEN_KEY and 3 Yahoo secrets only). Not confirmed: whether it
  could build a card at all. Nov 5: secret still absent.
  Nov 9 nightly pass: worth more, and confirmed broken. (1) Since Nov 8 the laptop is the only pool picker: the cloud
  "Football pools picks" task is off (claude-audit `changes.md`, "Pools cutover check (Nov 8)"). (2) In a clean clone
  with no key, `BACKUP=1 python -m pp.cards --stage draft` failed in 6 seconds: `RuntimeError: CFBD /lines not cached
  and no key/budget` (`pp/market.py:38` → `pp/http.py:48`); `gh secret list` still has no `CFBD_API_KEY`. (3) Its
  last 4 runs started 4-8h after the slot: Wed 9:45pm slot at Thu 5:31am CT (Nov 5), Thu 8:45pm at Fri 3:52am,
  Fri 9:45pm at Sat 4:40am, Sat 8:45am at 1:02pm (Nov 7, after CFP's 11am lock). All 8 runs "succeeded" only because
  the laptop had posted and the build was skipped. Ranked 6 (was 19).
  Nov 10: no backup run since Sat Nov 7; `gh secret list` still shows 5 secrets and no `CFBD_API_KEY`. This week's
  first slot is Wed Nov 11 9:45pm CT.
  Nov 11: `gh secret list` still shows 5 secrets and no `CFBD_API_KEY`; this week's first backup slot is tonight, Wed
  Nov 11 9:45pm CT. Ranked 9 (was 5): M effort plus a step for Michael.
  Nov 13: the first real backup build: the Wed Nov 11 9:45pm CT slot started Thu Nov 12 5:51am CT (8h late) and failed
  on the same `RuntimeError: CFBD /lines not cached and no key/budget` (run 43212798455, `CFBD_API_KEY` empty). Q-055
  (39dcb9e, 7:28am that morning) now builds the card without a key (saved CFBD lines plus ESPN's scoreboard); no backup
  run since, so not proven. Left here: the late crons (the backup still runs on its own schedule, 4-8h late) and the
  secret (`gh secret list`: 6 secrets, no `CFBD_API_KEY`). Ranked 10 (was 9).
  Nov 14: the Thu Nov 12 8:45pm CT slot ran at Fri 3:58am CT (7h late, run 43405469878, "succeeded") and committed no
  backup card (none since Oct 30), so it skipped behind the laptop's card (posted Nov 12 8:19pm CT); Q-055's keyless
  build is still unproven. `gh secret list`: 6 secrets, no `CFBD_API_KEY`. Stays 10.
  Nov 29: no new evidence. Ranked 19 (was 18): Q-076 added at 10.
  Dec 20: 74e9b2b4 (Dec 19) saved the bowl games copy so the GitHub backup can build cards, and ece13e7c makes it
  stand down when there is nothing to build. Not confirmed: a forced backup run building a card (this item's one-off).
  Ranked 24 (was 23).
  Dec 27: no new evidence. Ranked 25 (was 24).
- **Expected impact:** a real fallback card when a laptop picks run is missed.
- **Effort:** M (plus one manual step for Michael: add the secret)
- **Risk:** Low
- **Measure:** — (one-off: a forced backup run builds a card)
- **Design:** `ops/designs/Q-019.md`
- **Decision:** —

### Q-021 · Hygiene pass: line endings, public CFBD files, worktrees, browser rule
- **Status:** designed
- **Area:** `picks/pp/grade.py`, `picks/pp/model.py`, `picks/cache/cfbd/`, `.claude/worktrees/`, ROADMAP.md, laptop prompts
- **Rank:** 26
- **Added:** 2026-11-04 by the nightly pass, from `reviews/2026-11.md` "Rule breaks" #2-4 and "Ranked improvements" #10, and
  IDEAS.md "Proposed by monthly review" (last two lines)
- **Evidence:** Still true Nov 4: `git ls-files --eol` shows `i/crlf` for `picks/pp/grade.py` and `picks/pp/model.py`; 17 files
  under `picks/cache/cfbd/` are tracked (raw CFBD responses in a public repo, against `.gitignore:13-16`); `.claude/worktrees/`
  holds 5 folders (analytics-sources, friendly-tu-4f1575, nice-hamilton-b16e8b, sweet-euler-ce89af, vigilant-dewdney-33aa4d;
  not confirmed which are merged); ROADMAP.md:207 still says "use Chrome" with no exception for the public-site 375px check
  that needs the built-in browser's viewport emulation. The review also found the daily-sync prompt hard-codes the ntfy
  topic and that laptop prompts lack copies in `ops/tasks/`; not re-checked tonight. Nov 5: the first three checks are
  unchanged (2 CRLF files, 17 tracked CFBD files, the same 5 worktrees); `ops/tasks/` still has no daily-sync copy.
  Nov 8 nightly pass (for the design): still 2 `i/crlf` files and 17 tracked CFBD files; 6 extra worktrees now (adds
  improvements-nov5-6ed372), all 6 clean and every HEAD already in `main`; ROADMAP's rule is at lines 126 and 220; the live
  daily-sync prompt still writes the ntfy topic inline (0 references to `picks/.ntfy_topic`) and has no `ops/tasks/` copy.
  Nov 11: still 2 `i/crlf` files and 17 tracked CFBD files. `git worktree list` now shows 17 extra worktrees (11
  `agent-*` from the Nov 10 build sessions, 6 of them locked), and tonight's `git pull` printed "failed to delete
  '.git/worktrees/nice-hamilton-b16e8b': Permission denied". Ranked 13 (was 16).
  Nov 13: still 2 `i/crlf` files and 17 tracked CFBD files; `git worktree list` shows 23 extra worktrees (was 17), and
  tonight's `git pull` printed the same "Permission denied" line twice. Ranked 11 (was 13).
  Nov 14: still 2 `i/crlf` files and 17 tracked CFBD files; `git worktree list` shows 23 extra worktrees; tonight's
  `git pull` printed the same "Permission denied" line for `nice-hamilton-b16e8b` twice. Stays 11.
  Nov 29: no new evidence. Ranked 20 (was 19): Q-076 added at 10.
  Dec 6: reviews/2026-12.md "Ranked improvements" #10 (Dec 1) adds two parts: move the two Oct 31 FEEDBACK.md Inbox
  lines to Handled (still in Inbox tonight) and refresh the known-open list in `ops/tasks/monthly-review.md`. Ranked 25
  (was 20).
  Dec 20: no new evidence. Ranked 25 (was 24).
  Dec 27: no new evidence. Ranked 26 (was 25).
- **Expected impact:** the repo follows its own rules; nothing raw from CFBD stays public; less clutter.
- **Effort:** S
- **Risk:** Low
- **Measure:** — (one-off: the four checks above come back clean)
- **Design:** `ops/designs/Q-021.md`
- **Decision:** —

### Q-009 · The 0.3-point win-odds noise floor is a guess
- **Status:** designed
- **Area:** War Room v2 (`model.js` `MIN_WIN`)
- **Rank:** 27
- **Added:** 2026-11-03 (Nov 3 slider audit)
- **Evidence:** Moves adding under 0.3 points of win odds are skipped as noise, but the real noise of `gains()` (10,000 seasons,
  same seed for both sides) has not been measured.
  Nov 8 nightly pass: with my win odds at 5% the calls now sit on the floor. bids.json (Nov 7 17:43Z): Pat Freiermuth and
  Tyler Higbee "Add free" at +0.003 (the floor itself, as stored), Dominic Zvada "Skip" at +0.002, three more at +0.001;
  9 of 14 rows are free adds. The page compares at 3,000 seasons, bids.json at 10,000 (`S.sims / 2`), so near the floor
  the two can differ (Q-006). Ranked 15, one above Q-007, whose replay needs this floor first.
  Nov 9: bids.json (Nov 8 17:53Z, 14 rows): Pat Freiermuth and Tyler Higbee "Add free" at +0.004, BAL DEF "Skip" at
  +0.003 (rounded), NE DEF, BUF DEF and Dominic Zvada "Skip" at +0.002: 6 calls within 0.002 of the floor.
  Nov 11: bids.json `d8b4c87`: IND DEF "Add free" at +0.003 (the floor itself), GB DEF at +0.004.
  Nov 13: `MIN_WIN` still 0.003 (`model.js:30`). Since Q-062, K, DEF and marginal adds go in at $0, so the floor now
  mostly decides Add free vs Skip and whether a claim is made at all. bids.json has no rows between runs (next waiver
  run Wed Nov 18). Ranked 13 (was 16).
  Nov 14: `MIN_WIN` still 0.003 (`model.js:30`; last `model.js` change e5b703c, the reserve rule). Stays 13.
  Nov 29: no new evidence. Ranked 22 (was 21): Q-076 added at 10.
  Dec 20: no new evidence. Ranked 26 (was 25).
  Dec 27: no new evidence. Ranked 27 (was 26).
- **Expected impact:** small free adds stop being dropped (or noise stops being recommended).
- **Effort:** S (rerun `gains` with several seeds, set the floor at about 2 standard errors)
- **Risk:** Low
- **Measure:** one-off (share of rows whose call flips across 20 seeds, under 5%); then fixed
- **Design:** `ops/designs/Q-009.md`
- **Decision:** —

### Q-022 · Old claude.ai helpers still give lineup and bid advice (and auto-swap) alongside Sports HQ
- **Status:** proposed
- **Area:** outside the repo: claude.ai routines "Fantasy football helper", "Fantasy basketball helper", "Guillotine strategy
  review", "Football pools picks"; Sports HQ rules (ROADMAP "Rules that must not break", `status.confirm`)
- **Rank:** 28
- **Added:** 2026-11-04 by the nightly pass, from `reviews/2026-11.md` "Ranked improvements" #2 and IDEAS.md "Open decisions"
- **Evidence:** `reviews/2026-11.md` (Coverage vs goals): the football helper (Sun/Mon/Tue/Thu/Sat, 4×/day) and basketball
  helper (9am/5pm) still auto-swap lineups through Chrome, outside `status.confirm`; "Guillotine strategy review" (daily
  6:19am) runs alongside War Room v2; "Football pools picks" runs alongside Sports HQ Picks. Two systems give lineup and bid
  advice, with possible duplicate pushes. Open in IDEAS.md since Oct 28. ROADMAP "Where things stand" (Nov 4): the cloud pools
  task retires after the Nov 4-7 side-by-side; the rest is "Michael to decide". The claude-audit plan (`plan.md` Phase 2
  "One owner per job") holds the proposed owners; not yet executed per its `changes.md`. Nov 5: still no Decision.
  Nov 7: one of the four is settled: claude-audit `changes.md` (Nov 5) records the old cloud "Guillotine strategy review"
  turned OFF with Michael's approval (it had failed Nov 3-4 and pushed errors; War Room v2 replaces it). Still running:
  the football helper and basketball helper (auto-swaps outside `status.confirm`), and the "Football pools picks" task, whose
  side-by-side with Sports HQ Picks ends today (Nov 7). Still no Decision on the rest.
  Nov 8: the pools side-by-side is over; the one-time Claude Ops task `claude-ops-pools-cutover-auto` runs today 9:00am CT
  and turns the cloud "Football pools picks" task off only if Sports HQ covered everything. claude-audit `changes.md` has
  no entry since Nov 5, so both helpers (and their auto-swaps) still run.
  Nov 9: two of four settled. claude-audit `changes.md` "Pools cutover check (Nov 8)": the cloud "Football pools
  picks" task is OFF (confirmed `enabled=false`; Sports HQ covered every item, the cloud-only calls were judgment calls).
  Still running: the football and basketball helpers with their Chrome auto-swaps. `changes.md` also records that
  editing those laptop-bound routines is blocked for Claude ("Only Michael can make those edits"), so this needs his
  decision and his hands.
  Nov 10: all four are now off. claude-audit `changes.md` "Overhaul 17" (Nov 9, 8:40pm): Michael said "Cut over
  helpers"; the cloud football and basketball helpers were turned OFF and replaced by three laptop tasks ("Fantasy
  football: Sunday guard", "Fantasy football: prep + night guard", "Fantasy basketball guard"). Tuesday's pickups run
  no longer carries a guillotine bid plan, so Sports HQ is the only source of bid advice. What is left of this item:
  the guards keep the "same lineup-only zero-score swap rules as before", so lineup swaps through Chrome still happen
  outside `status.confirm`, and ROADMAP's "Rules that must not break" and its "Older claude.ai routines" row don't say
  so. The decision was made in claude-audit, not on this Decision line. Ranked 12 (was 1).
  Nov 11: ranked 17 (was 12): what is left is ROADMAP wording about the laptop guards' swaps.
  Nov 13: unchanged. Ranked 14 (was 17).
  Nov 29: no new evidence. Ranked 23 (was 22): Q-076 added at 10.
  Dec 20: no new evidence. Ranked 27 (was 26).
  Dec 27: no new evidence. Ranked 28 (was 27).
- **Expected impact:** one source of lineup and bid advice; no auto-swap that skips Sports HQ's injury confirmation; fewer pushes.
- **Effort:** S (a decision; the routine changes are a claude-audit batch)
- **Risk:** Med (turning off auto-swaps means Sports HQ's pushes are the only safety net for inactive starters; see Q-016)
- **Measure:** — (one-off: one owner per job in the claude-audit plan)
- **Design:** claude-audit `plan.md` Phase 2 (a decision, outside this repo)
- **Decision:** —

### Q-007 · Free-agent candidates are capped (3 per position, 24 total)
- **Status:** designed
- **Area:** War Room v2 (`model.js` `candidates`)
- **Rank:** 29
- **Added:** 2026-11-03 (Nov 3 slider audit)
- **Evidence:** Only the top 60 free agents by projected points are tried, then at most 3 per position and 24 overall. The old
  cap of 2 per position hid Bo Nix (audit). A bye-week fill-in or a K/DEF stream can rank 4th at its position and vanish.
  Nov 8 nightly pass: bids.json (built Nov 7 17:43Z) has 14 rows, QB 3, DEF 3, TE 3, K 3, WR 2: the per-position cap
  binds at four positions (the 24 total doesn't). With $5 spendable, free adds (9 of 14 rows) are most of what v2 can
  still do for me, so the cap decides which ones I see. Not confirmed: whether a 4th-ranked player would have cleared
  the floor (Node isn't on the laptop; the design's replay runs in GitHub Actions).
  Nov 13: caps unchanged after the revamp (`model.js:252` top 60 by projection, `:266` at most 3 free agents per
  position, 24 total). Ranked 16 (was 19).
  Nov 29: no new evidence. Ranked 24 (was 23): Q-076 added at 10.
  Dec 20: no new evidence. Ranked 28 (was 27).
  Dec 27: no new evidence. Ranked 29 (was 28).
- **Expected impact:** no useful free add silently missing.
- **Effort:** S (raise the caps; check build time)
- **Risk:** Low (slower build)
- **Measure:** one-off: free agents beyond the cap that would add more than the noise floor
- **Design:** `ops/designs/Q-007.md`
- **Decision:** —

### Q-016 · "Likely out" news doesn't trigger a push while ESPN still says Questionable
- **Status:** designed
- **Area:** injury watch (`shq/run.py` swap pushes, `status.confirm`), ROADMAP injury rule
- **Rank:** 30
- **Added:** 2026-11-04 by the nightly pass, from `reviews/2026-11.md` "Ranked improvements" #5 and IDEAS.md "Proposed by monthly review"
- **Evidence:** `reviews/2026-11.md` (Usefulness, Sun Nov 1): Breece Hall (Guillotine FLEX) was still Questionable on ESPN while
  its 8:07am note said he "isn't expected to play"; the rule keeps him at Q, so no push. The site did show "Start J.K. Dobbins
  (7.7) over Breece Hall (0)" as a lineup move. Still open Nov 4: no "expected to play" / "likely out" handling in `shq/`.
  One case so far.
  Nov 11: still one case. Ranked 20 (was 10): Med risk and it needs Michael's call on the injury rule, while the S
  items above it have fresher evidence.
  Nov 13: still one case; still no "not expected to play" / "likely out" handling in `shq/`. Ranked 17 (was 20).
  Nov 29: no new evidence. Ranked 25 (was 24): Q-076 added at 10.
  Dec 6: reviews/2026-12.md (Dec 1) "Ranked improvements" #6: the Dec 1 digest listed Tee Higgins (Guillotine FLEX) as
  "Sleeper: Out, but ESPN says Questionable: unconfirmed" while ESPN's note said he wasn't expected to practice (second
  case after Breece Hall). The review adds: rewrite the written injury rule to cover the NBA official report too ("Rule
  breaks" #4: `shq/nba_status.py:291-292` trusts it when newer than ESPN, per Q-058). Ranked 29 (was 25).
  Dec 20: no new evidence. Ranked 29 (was 28).
  Dec 27: no new evidence. Ranked 30 (was 29).
- **Expected impact:** in the guillotine league a likely zero is the alert that matters most; a labelled "likely out
  (unconfirmed)" swap push with the citation, when a starter's note says "not expected to play" / "won't play" or his
  projection drops to 0 within 90 minutes of lock.
- **Effort:** M
- **Risk:** Med (changes the injury rule; needs Michael's call; false alarms if the note is speculative)
- **Measure:** — (one-off, once Q-015's push log exists: likely-out pushes vs who actually played)
- **Design:** `ops/designs/Q-016.md`
- **Decision:** —

### Q-023 · College ATS cards still tilt 10% toward a stats model the backtest says to drop
- **Status:** designed
- **Area:** Pool Picks (`picks/pp/cards.py` `MODEL_W`, `fair_margins`)
- **Rank:** 31
- **Added:** 2026-11-04 by the nightly pass (own finding from health.json `sections.picks` and `picks/backtest/2026_w1-8.json`)
- **Evidence:** health.json `picks.brier_gap` = 0.028 (model Brier 0.195 vs market 0.168, n=444 college games). In the backtest
  file's `model_weight` report, the walk-forward choice was weight 0 in all 6 weeks scored (3-8): total RMSE 14.059 at 0
  (= market only) vs 14.099 at the fixed 0.1. Over weeks 1-8, ATS picks where the model disagrees with the market by 3+ pts
  hit 48.9% (n=274). Against: weeks 6-8 alone lean slightly the other way (best weight 0.087 ± 0.236; disagreements hit 54.5%,
  n=77). NFL already went to 0 (`picks/pp/nfl.py:76`); college stays at 0.1 (`cards.py:105`, ROADMAP "MODEL_W stays 0.1").
  Nov 5: `picks.card_ats` now reports 0.733 (n=30), but 25 of those 30 are Yahoo straight-up picks (Q-024), so it can't
  judge this yet. Nov 6: unchanged (Nov 5 run). Nov 7: unchanged (Nov 6 run: `picks.brier_gap` 0.028, n=444). Nov 8: same.
  Nov 9 (for the design): weeks 9 and 10 have been played since the backtest (weeks 1-8), so they can serve as the
  out-of-sample test; in the walk-forward, 0.1 beat the market in weeks 6 and 7 (14.330 vs 14.378, 13.345 vs 13.361)
  and lost in 3-5. `pp.backtest --through N` writes `2026_w1-N.json`; `cards.py:763` and `health.py:532` read
  `2026_w1-8.json` by name.
  Nov 10: unchanged, and it can't change: the backtest file is still `2026_w1-8.json` (written Oct 31), so
  `picks.brier_gap` (0.028) and `picks.stale_cover` (0.616) have matched their baselines exactly since Nov 3. Weeks 9
  and 10 are played; the design's first step (re-run through week 10 on the laptop) would refresh both.
  Nov 11: the backtest file is still `2026_w1-8.json`; `picks.brier_gap` 0.028 and `picks.stale_cover` 0.616 again
  equal their baselines.
  Nov 13: same file, same numbers; `picks.card_ats` still on watch (0.678, n=59; Q-024 splits it). Ranked 19 (was 23).
  Nov 14: the backtest file is still `2026_w1-8.json`; `picks.brier_gap` 0.028 and `picks.stale_cover` 0.616 still
  equal their baselines. Stays 19.
  Nov 15: the backtest file is still `2026_w1-8.json`; `picks.brier_gap` 0.028 and `picks.stale_cover` 0.616 still
  equal their baselines. Stays 19.
  Nov 25: the backtest file is still `2026_w1-8.json` (`picks.brier_gap` 0.028: model Brier 0.195 vs market 0.168,
  n=444); `picks.card_ats` 0.692 (n=117) still mixes Yahoo and spread picks (Q-024). Ranked 26 (was 25).
  Nov 29: backtest file still `2026_w1-8.json` (`picks.brier_gap` 0.028, n=444); `picks.card_ats` 0.692 (n=117).
  Ranked 27 (was 26).
  Dec 20: no new evidence. Ranked 30 (was 29).
  Dec 27: no new evidence. Ranked 31 (was 30).
- **Expected impact:** small: college card centers move by a tenth of the model-market gap (a 5-pt gap = 0.5 pt), which
  only matters near a pool line's half point.
- **Effort:** S
- **Risk:** Low
- **Measure:** `picks.card_ats` (spread picks only, once Q-024 splits it) and the next backtest's walk-forward RMSE
- **Design:** `ops/designs/Q-023.md`
- **Decision:** —

### Q-025 · War Room v2's budget step drops a claim instead of fitting it
- **Status:** designed
- **Area:** War Room v2 (`warroom/model.js` `decideAll`, lines 222-233; `bidOptions`)
- **Rank:** 32
- **Added:** 2026-11-05 by the nightly pass (own finding from health.json `sections.recs` and bids.json as committed
  before the Nov 4 waiver run, `dd398c1`)
- **Evidence:** health.json `recs.notes`: "Week 8: Parker Washington went for $21 (JHED1979) although his value to you was $31
  and the call was Skip." The committed bids.json gives the reason: "your other bids use the budget". Spendable $54 ($59 FAAB
  − $5 reserve); claims took money in order of expected surplus: Puka Nacua $14 (stated win chance 42%), Javonte Williams $15
  (40%), Jonathan Taylor $15 (40%) = $44, so Washington's best bid no longer fit the $10 left and the claim was dropped outright
  (`model.js:231` sets Skip when `used + r.bid > spend`, without trying a smaller bid or swapping out a weaker claim); then
  George Pickens $2 and AJ Barner $1. All three coin flips would have lost (winners paid $57, $34, $27); `rec.would_win` 0.2
  (1 of 5, the uncontested Barner), `rec.win_brier` 0.125. Michael bid $34, $34, $34 and $30 himself and won Javonte Williams.
  One waiver run (n=5 bids): a pattern to test, not a proven loss; a $10 bid would not have won Washington either.
  Nov 7: worth little for the rest of this season: my FAAB is $10 ($5 spendable, bids.json Fri 8:51am CT), so there is
  no budget left to share between claims. Ranked 21 (was 14).
  Nov 10: unchanged (still the one run; the next is Wed Nov 11 with $5 spendable). Designed tonight: the fix is
  small, and the lost coin flips came from low price estimates (Q-003, Q-004), not from this step.
  Nov 13 (health run 08:55Z): `rec.win_brier` is on watch: 0.17 (n=9) vs baseline 0.125, tolerance 0.05;
  `rec.would_win` 0.22 (2 of 9). Week 9's claims: Harold Fannin $1 "Bid" at 64.5% lost a $1 tie, Saquon Barkley $1 at
  57.2% lost to $2, Jaylen Warren $2 at 21.2% lost to $16, Spencer Shrader $1 won. Those misses came from the old
  ladder's chances (now Q-064), not this step. The step itself survived the revamp: `model.js:388` still sets Skip
  when a claim's bid doesn't fit ("your other bids use the budget") without trying a lower bid; `addBackups` can now
  pick such a claim up as a backup on a drop already in use. FAAB $10 ($5 spendable). Ranked 21 (was 25).
  Nov 15: `rec.win_brier` 0.17 (n=9) still on watch; `rec.would_win` 0.22; no new claims until Tue Nov 17. Stays 21.
  Nov 17 (health run 08:55Z): `rec.win_brier` 0.17 (n=9) still on watch vs 0.125; `rec.would_win` 0.22, `rec.est_mae`
  7.6 (n=7), all unchanged since the week 9 run. Stays 22.
  Nov 18 (health run 08:55Z): with Tue Nov 17's claims, `rec.win_brier` 0.154 (n=11) still on watch vs 0.125;
  `rec.would_win` 0.18; `rec.est_mae` $6.0 (n=17; was 7.6 on n=7); `bargains_skipped` still only week 8's Parker
  Washington (Skip, value $31, went for $21). Stays 22.
  Nov 20: unchanged (`rec.win_brier` 0.154 n=11 watch; `rec.est_mae` $6.0 n=17). Ranked 24 (was 23).
  Nov 21: unchanged (`rec.win_brier` 0.154 n=11 watch; `rec.would_win` 0.18; `bargains_skipped` still only week
  8's Parker Washington). Ranked 25 (was 24).
  Nov 23: unchanged (`rec.win_brier` 0.154 n=11, watch vs 0.125; `rec.would_win` 0.18). Ranked 26 (was 25).
  Nov 24: unchanged (`rec.win_brier` 0.154 n=11, watch vs 0.125; `rec.would_win` 0.18; runs 8-10). Ranked 27 (was 26).
  Nov 25: `rec.win_brier` 0.145 (n=13; was 0.154 n=11) back to ok; `rec.would_win` 0.15; `bargains_skipped`
  still only week 8's Parker Washington. Stays 27.
  Nov 29: no new evidence. Ranked 28 (was 27): Q-076 added at 10.
  Dec 6: `rec.win_brier` 0.164 (n=15) back on watch; `bargains_skipped` still only week 8's Parker Washington. Ranked
  32 (was 28).
  Dec 13: `rec.win_brier` 0.17 (n=17) on watch vs 0.125; `bargains_skipped` still only week 8's Parker Washington.
  Ranked 30 (was 32).
  Dec 20 (health run 08:55Z): `rec.win_brier` 0.173 (n=22) on watch vs 0.125; `rec.would_win` 0.14 (n=22);
  `bargains_skipped` still only week 8's Parker Washington. Ranked 31 (was 30).
  Dec 27 (health run 08:55Z): `rec.win_brier` 0.186 (n=23) is now drift vs 0.125; `rec.would_win` 0.13 (n=23);
  `bargains_skipped` still only week 8's Parker Washington. Ranked 32 (was 31).
- **Expected impact:** the claims that share the budget are chosen together for the best total expected surplus, instead of
  first-come; fewer budgets spread thin over 40% coin flips.
- **Effort:** S (a small knapsack over each claim's bid options, which `bidOptions` already lists)
- **Risk:** Med (changes which claims get money each week)
- **Measure:** `rec.would_win`, `rec.win_brier`, and `bargains_skipped` in `sections.recs.details`
- **Design:** `ops/designs/Q-025.md`
- **Decision:** —

### Q-010 · Automatic $ per win-point assumes every future crop looks like this week's
- **Status:** designed
- **Area:** War Room v2 (`model.js` `autoDpp`)
- **Rank:** 33
- **Added:** 2026-11-03 (Nov 3 slider audit)
- **Evidence:** `autoDpp` lines up this week's freed players by win odds per $, assumes a similar crop at every waiver run you're
  expected to see, and takes the rate where FAAB runs out. Crops vary a lot: the top winning bids per run were $150 (wk 1),
  $156 (wk 2), $80 (wk 3) (health.json `recs.details.winners_paid`). The audit called $ per extra week "the biggest lever, and
  a guess"; this replaced the guess with one week's sample.
  Nov 10 (for the design): crops also shrink as the league's money drains. The six biggest winning bids per run
  added up to $342, $310, $301, $248, $154, $223, $167, $174 over weeks 1-8 (same source); top bid per run $150, $156,
  $80, $65, $57, $103, $56, $57. Between runs the rate is empty: bids.json (Nov 9 22:15Z) has
  `dollars_per_win_point: null`.
  Nov 11: bids.json `d8b4c87` (before the Wed run) set `dollars_per_win_point` 2.4 with $5 spendable.
  Nov 13: Q-062 now sets the rate at the 50% price (at the 80% price the honest prices inflated it and the replay spent
  $205); the one-crop assumption in `autoDpp` (`model.js:303`) is unchanged. Ranked 22 (was 26).
  Nov 29: no new evidence. Ranked 29 (was 28): Q-076 added at 10.
  Dec 20: no new evidence. Ranked 32 (was 31).
  Dec 27: no new evidence. Ranked 33 (was 32).
- **Expected impact:** steadier bid values week to week; less risk of overspending on a weak crop or hoarding before a strong one.
- **Effort:** M (estimate future crops from the remaining rosters: who is likely cut next and what they hold)
- **Risk:** Med (changes every value)
- **Measure:** `rec.would_win`, spending pace vs weeks survived (to add to health once bids have outcomes)
- **Design:** `ops/designs/Q-010.md`
- **Decision:** —

### Q-003 · Price ladder isn't split by position or season stage
- **Status:** designed
- **Area:** War Room v2 (`warroom/build.py` `ladder`, `model.js` `winChance`)
- **Rank:** 34
- **Added:** 2026-11-03 (Nov 3 slider audit); evidence from the first model-health run the same day
- **Evidence:** The ladder splits past claims only by estimate size ($10+ vs under). Overall it is well calibrated
  (leave one waiver run out, 165 claims: a bid at its 50% price would have won 55%, at its 80% price 82%), but not by position:
  RBs won only 37% at the 50% price and 67% at the 80% price (n=30; raw estimate missed by $20.4), while kickers won 94% and
  100% (n=16: we'd overpay) and DEF 95% at the 80% price (n=22). Weeks 1-3 vs 4-7: 77% vs 86% at the 80% price; estimate miss
  $13.1 vs $6.6. Source: health.json `sections.warroom.details.prices.by`. Per-position samples are 16-54 claims.
  Nov 4 health run (week 8 added, n=187): RB got worse, 34% at the 50% price and 63% at the 80% price (n=35, estimate miss
  $19.1); K 90% at the 50% price (n=20); DEF 96% at the 80% price (n=24); WR 75% at the 80% price (n=61). Legs 1-4 vs 5-8:
  80% vs 81% at the 80% price, estimate miss $12.5 vs $5.6, so the season-stage gap is now in the estimate, not the coverage.
  Overall still on target (`wr.ladder_cov50` 0.56, `wr.ladder_cov80` 0.81).
  Nov 5 health run (same 187 claims, no new waiver run): RB 34% at the 50% price and 66% at the 80% price (n=35, estimate
  miss $18.9); WR 48% / 75% (n=61); K 90% / 95% (n=20); DEF 58% / 96% (n=24); legs 5-8 estimate miss $5.5 vs $12.5 for 1-4.
  The week 9 waiver run (after Mon Nov 9's game) adds the next claims.
  Nov 6 health run (17:43Z, same 187 claims): RB 37% / 69% (n=35, estimate miss $18.8); WR 49% / 75% (n=61); QB 70% / 87%
  (n=23); K 90% / 95% (n=20); DEF 58% / 96% (n=24). The miss sits in the big claims: estimate $10+ won 51% at the 50% price
  (n=55, miss $18.4) vs 59% under $10 (n=132, miss $5.0); overall `wr.ladder_cov50` 0.57, `wr.ladder_cov80` 0.82.
  Nov 7: worth less for the rest of this season: bids.json (Fri 8:51am CT) shows my FAAB at $10 ($5 spendable), waivers
  closed until Wed Nov 11, week 9 rows 9 Add free and 5 Skip. The ladder now matters mostly for reading rivals' prices and
  for next season. Ranked 11 (was 2).
  Nov 8 (Nov 7 run): same 187 claims and the same splits (RB 37% / 69%, n=35); next claims after the Wed Nov 11 run.
  Nov 9 (Nov 8 run): same 187 claims; RB 34% at the 50% price, 69% at the 80% (n=35, estimate miss $18.7); next
  claims after the Wed Nov 11 run.
  Nov 10 (Nov 10 run, 190 claims, 3 more): RB 31% at the 50% price and 67% at the 80% (n=36, estimate miss $18.1);
  WR 48% / 73% (n=63); QB 70% / 87% (n=23); K 90% / 95% (n=20); DEF 58% / 96% (n=24); overall `wr.ladder_cov50` 0.55,
  `wr.ladder_cov80` 0.81. Next claims after the Wed Nov 11 run.
  Nov 11 (Nov 11 run, 212 claims, 22 more): RB 33% at the 50% price and 68% at the 80% (n=40, estimate miss $16.4); WR
  48% / 77% (n=69); QB 68% / 84% (n=25); TE 66% / 90% (n=29); K 91% / 95% (n=22); DEF 63% / 96% (n=27); overall
  `wr.ladder_cov50` 0.56, `wr.ladder_cov80` 0.82; estimate miss $12.2 for legs 1-4 vs $5.3 for 5-9.
  Nov 13 (Nov 13 run, same 212 claims): RB 33% / 68% (n=40, estimate miss $16.5), WR 48% / 74% (n=69), K 91% / 95%
  (n=22), DEF 63% / 96% (n=27). But since the War Room revamp (Q-062, 4fef2c7, Nov 12) the ladder prices a row only
  when no rival-by-rival model is fitted (`model.js` `winChance` uses `D.ladder` only as a fallback); every bid from
  Tue Nov 17 uses `rivalWin`. This design now targets a fallback: a candidate to reject. Ranked 23 (was 12). The
  question it raised (are the stated chances right by position?) moves to Q-064.
  Nov 14 (Nov 14 run, same 212 claims): RB 33% / 68% (n=40, estimate miss $16.4), WR 48% / 74% (n=69); still a
  fallback since Q-062. Stays 23.
  Nov 15 (Nov 15 run, same 212 claims): RB 35% / 68% (n=40, estimate miss $16.6), WR 48% / 74% (n=69); still a
  fallback since Q-062. Stays 23.
  Nov 18 (Nov 18 run, 229 claims, 17 more): RB 37% at the 50% price / 70% at the 80% (n=43, estimate miss $16.0), WR 51%
  / 75% (n=75), K 92% / 96% (n=24); overall `wr.ladder_cov50` 0.59, now on watch vs 0.50 (`cov80` 0.82 ok). Still a
  fallback since Q-062; whether the live chances are right is Q-064's check. Stays 24.
  Nov 21 (same 229 claims): RB 40% at the 50% price / 70% at the 80% (n=43, estimate miss $16.0), WR 49% / 75%
  (n=75), estimates $10+ 49% / 79% (n=63, miss $16.6); legs 1-5 53% vs 6-10 65%. Still a fallback. Ranked 27 (was 26).
  Nov 24 (232 claims): RB 35% at the 50% price / 74% at the 80% (n=46, estimate miss $15.1); WR 51% / 77% (n=75);
  K 92% / 96% (n=24); DEF 66% / 97% (n=29). Ranked 29 (was 28).
  Nov 25 (252 claims): RB 39% at the 50% price / 71% at the 80% (n=51, estimate miss $13.9); WR 51% / 73% (n=82);
  K 92% / 96% (n=26); DEF 69% / 88% (n=32); legs 1-5 52% vs 6-11 65%; estimates $10+ 50% / 80% (n=64, miss
  $16.5). RB still the furthest from target. Stays 29.
  Nov 29 (health run 08:55Z, `sections.warroom.details.prices.by`, n=252): RB cov50 0.39 / cov80 0.75 (n=51, miss
  $13.9), the only position below 0.5 at the 50% price; WR 0.51 / 0.74 (n=82); K 0.92 / 0.96 (n=26); DEF 0.69 / 0.94
  (n=32); legs 1-5 0.52 vs 6-11 0.65; estimates $10+ 0.49 / 0.79 (n=63, miss $16.8). Ranked 30 (was 29).
  Dec 6 (health run 08:55Z, `prices.by`, n=271): RB cov50 0.42 / cov80 0.74 (n=53, miss $13.5) is still the only
  position under 0.5 at the 50% price; WR 0.55 / 0.71 (n=89); legs 1-6 0.53 / 0.74 (n=141) vs 7-12 0.71 / 0.88 (n=130);
  estimates $10+ 0.48 / 0.81 (n=64, miss $16.7). Ranked 34 (was 30).
  Dec 13 (health run 08:55Z, `prices.by`, n=292): RB cov50 0.40 / cov80 0.72 (n=57, miss $13.5) is still the only
  position under 0.5 at the 50% price; WR 0.59 / 0.69 (n=93); legs 1-6 0.54 / 0.71 (n=140) vs 7-13 0.74 / 0.88
  (n=152); estimates $10+ 0.51 / 0.79 (n=67, miss $17.9). Ranked 32 (was 34).
  Dec 20 (health run 08:55Z): `prices.by`, n=302: WR cov80 0.69 (n=96, miss $6.8) is now the furthest below 0.8 at the
  80% price; RB cov50 0.41 / cov80 0.76 (n=59, miss $12.2) is still the only position under 0.5 at the 50% price; legs
  1-7 0.55 / 0.72 (n=161) vs 8-14 0.74 / 0.89 (n=141). Ranked 33 (was 32).
  Dec 27: tonight's run has no `prices.by` (download failure, Q-083). The Dec 26 run (n=324): RB cov50 0.49 / cov80
  0.78 (n=68, miss $10.8) still the only position under 0.5; WR cov80 0.69 (n=100, miss $6.7) furthest below 0.8; legs
  1-7 0.55 / 0.71 (n=164) vs 8-15 0.78 / 0.90 (n=160). Ranked 34 (was 33).
- **Expected impact:** RB claims (the most expensive position) won at the stated odds instead of lost; no overbidding on K/DEF.
- **Effort:** S
- **Risk:** Low-Med (splits get thin: keep the "at least 12 claims or merge" rule; test leave-one-run-out before shipping)
- **Measure:** `wr.ladder_cov50`, `wr.ladder_cov80` and their `by` splits (RB at 80% should reach about 0.8)
- **Design:** `ops/designs/Q-003.md`
- **Decision:** —

### Q-006 · The page runs 6,000 seasons, bids.json 20,000
- **Status:** designed
- **Area:** War Room v2 (`model.js` `S.sims`, `export.js`)
- **Rank:** 35
- **Added:** 2026-11-03 (Nov 3 slider audit)
- **Evidence:** The page uses 6,000 so the sliders respond quickly; bids.json, the Tuesday push and the AI write-up use 20,000.
  The audit measured ±0.3-0.7 pts of noise at 2,000. Near a call boundary (0.3-pt noise floor, Bid vs Coin flip at 50%)
  the page can show a different call than the push.
  Nov 9 nightly pass (code read for the design): the page compares each add at 3,000 seasons (`S.sims / 2` of 6,000,
  `model.js:166`, `:184`), bids.json at 10,000 (`export.js:12` sets 20,000); both use the same seed
  (`rng(20261027)`, `model.js:74`), so at equal sizes they would agree exactly. bids.json (Nov 8 17:53Z): 6 of 14 calls
  sit within 0.002 of the 0.003 floor (Q-009). Not confirmed: how many differ on the page today (needs Node).
  Nov 13: mostly delivered by Q-062 (4fef2c7): at default settings the page's "Your moves" box now shows bids.json's
  `claim_list` (the 20,000-season build) and says when it shows the page's own numbers. Left: the per-player rows and
  Try a move still compare at 3,000 seasons (`model.js:255`, `:283`, `:555`). Ranked 24 (was 22).
  Nov 29: no new evidence. Ranked 31 (was 30): Q-076 added at 10.
  Dec 20: no new evidence. Ranked 34 (was 33).
  Dec 27: no new evidence. Ranked 35 (was 34).
- **Expected impact:** the page always matches the push at default settings.
- **Effort:** S (inline bids.json's default-setting results in the page and recompute only when a slider moves)
- **Risk:** Low
- **Measure:** rows whose call differs page vs bids.json (one-off check)
- **Design:** `ops/designs/Q-006.md`
- **Decision:** —

### Q-008 · Rivals' adds ignore their drops
- **Status:** designed
- **Area:** War Room v2 (`model.js` `rivalGain`, `threats`, `rivalInputs`; `build.py` `rival_model`)
- **Rank:** 36
- **Added:** 2026-11-03 (Nov 3 slider audit)
- **Evidence:** My adds are valued net of my best drop, but a rival's gain (which sets his predicted bid) assumes he adds without
  dropping anyone. Rosters are full, so a rival with no bench to spare gains less than modeled.
  Nov 13 (for the design): since Q-062 the same `rivalGain` (`model.js:125`, added without a drop) also sets the
  rival-by-rival model's need tiers (`rivalInputs`; `build.py` `need_tier`: under 1, 1-3, 3-6, 6+ lineup points a week),
  and the claim chances are fitted on those same inputs, so a bias that is the same every run is partly learned away.
  Size not measured; the design measures it first. Ranked 25 (was 27).
  Nov 29: no new evidence. Ranked 32 (was 31): Q-076 added at 10.
  Dec 20 (health run 08:55Z): `wr.price_est_mae` $6.7 (n=302). Ranked 35 (was 34).
  Dec 27: the Dec 26 run scored `wr.price_est_mae` $6.4 (n=324); tonight's run has none (Q-083). Ranked 36 (was 35).
- **Expected impact:** small: slightly lower price estimates for players only thin-benched rivals need.
- **Effort:** S
- **Risk:** Low
- **Measure:** `wr.price_est_mae`; with Q-064, `wr.rival_brier`
- **Design:** `ops/designs/Q-008.md`
- **Decision:** —

### Q-001 · Simulation doesn't hand freed stars to rivals (denial value)
- **Status:** designed
- **Area:** War Room v2 (`model.js` `simulate`, `gains`)
- **Rank:** 37
- **Added:** 2026-11-03 (Nov 3 slider audit; warroom/README.md "Known limits")
- **Evidence:** The sim keeps current rosters, so a freed star you don't claim never strengthens a rival. In a winner-take-all
  league, a star going to the strongest rival lowers your win odds even if you survive. Not yet measured.
  Nov 13: still in warroom/README.md "Known limits" after the Nov 12 revamp. Designed tonight as measure-first (a
  one-off what-if on weeks 1-9's top freed players), build only if the drops clear the noise floor. Ranked 26 (was 29).
  Nov 29: no new evidence. Ranked 33 (was 32): Q-076 added at 10.
  Dec 20: no new evidence. Ranked 36 (was 35).
  Dec 27: no new evidence. Ranked 37 (was 36).
- **Expected impact:** higher values for stars the top rivals need; possibly worth bidding on players who add little to your
  own lineup. Size unknown: first step is to measure how much a rival's win odds move when he wins the top freed player.
- **Effort:** M-L (in each sim, give each unclaimed freed player to his likeliest winner at the estimated price)
- **Risk:** Med (can inflate bids; slower build)
- **Measure:** `rec.would_win`; a one-off what-if on past runs before building
- **Design:** `ops/designs/Q-001.md`
- **Decision:** —

### Q-068 · The moved-players check is on watch from one 30-point game, and it reports n=134 for an average over 52
- **Status:** designed
- **Area:** `shq/health.py` (`moved_week`'s `err` and `mae_n`, `moved_checks`, `MIN_N` for `moved.*`, `CHECKS["moved.mae_gap"]`)
- **Rank:** 38
- **Added:** 2026-11-18 by the nightly pass, from health.json flag `moved.mae_gap` (watch) and `sections.moved.details.weeks`
- **Evidence:** health.json 08:55Z Nov 18, week 10 (the first after the trade deadline): `moved.mae_gap` +0.4 pts vs baseline −0.4
  (set Nov 12), tolerance 1.5, status watch (0.8 worse, over half the tolerance), n=134. Section note: "Week 10: 134
  players were hurt, on a new team or newly starting going in (126 injury tags, 4 new teams, 5 new starting QBs). 0 we
  projected at 0 scored 5+; 0 we projected at 5+ did not play. Average miss 4.9 pts for them vs 4.5 for everyone else."
  Week 9: 3.7 vs 4.1 (gap −0.4). Tonight's read of `details.weeks.10`: the 4.9 is averaged over `mae_n` 52 players
  (projected or played), not the 134 the check reports as n (Out-tagged players projected 0 who sat drop out of the
  average). The biggest miss is George Pickens (tagged Q, projected 13.5, scored 43.5); without him the group averages
  4.41, below everyone else's 4.5. Next: Patrick Mahomes 19.6 → 35.4, Deebo Samuel 10.9 → 25.9, Tony Pollard 12.1 →
  23.9, all tagged Q and under-projected. Weeks 9-10 pooled: 4.35 (n=96) vs 4.29 (n=533), a +0.06 gap. So the
  projections for hurt, traded and new-starter players are not measurably worse (`moved.zeroed` and `moved.inactive` 0
  both weeks); the gap check is one-game noisy and its n overstates the sample.
  Nov 20 (health run 08:55Z): unchanged (`moved.mae_gap` +0.4, n=134, watch vs −0.4; `moved.zeroed` and
  `moved.inactive` 0). Ranked 23 (was 22).
  Nov 21 (health run 08:55Z): unchanged (`moved.mae_gap` +0.4, n=134, watch vs −0.4). Ranked 24 (was 23).
  Nov 22 (health run 08:55Z): unchanged (`moved.mae_gap` +0.4, n=134, watch vs −0.4; `moved.zeroed` and
  `moved.inactive` 0). Stays 24.
  Nov 23 (health run 08:55Z): unchanged (`moved.mae_gap` +0.4, n=134, watch vs −0.4; `moved.zeroed` and
  `moved.inactive` 0). Ranked 25 (was 24).
  Nov 24 (health run 08:55Z): unchanged (`moved.mae_gap` +0.4, n=134, watch vs −0.4); the notes still end at week
  10. Ranked 26 (was 25).
  Nov 25 (health run 08:55Z): week 11 replaced week 10 in the checks: `moved.mae_gap` −0.9 (n=107: 3.0 pts for them
  vs 3.9 for everyone else) is ok; `moved.zeroed` and `moved.inactive` 0. The watch this item explains has cleared
  on its own, so only the reporting half is left (n and a pooled gap over weeks). Ranked 33 (was 26): least value
  left in the queue.
  Nov 29 (health run 08:55Z): `moved.mae_gap` −0.9 ok (n=107, week 11), baseline −0.4. Ranked 34 (was 33).
  Dec 13 (health run 08:55Z): week 13 replaced week 12 in the checks: `moved.mae_gap` +0.6 (4.6 pts for them vs 4.0
  for everyone else), watch again vs −0.4. The check reports n=145, but `details.weeks.13.mae_n` is 64: the same n
  problem this item fixes. Week 12 read −1.1 (3.1 vs 4.2). `moved.zeroed` 2 is a separate problem, queued as Q-081.
  Ranked 36 (was 38).
  Dec 20 (health run 08:55Z): week 14 replaced week 13: `moved.mae_gap` +0.8 (4.8 pts for them vs 4.0 for everyone
  else, n=130), on watch vs −0.4 (tolerance 1.5). Ranked 37 (was 36).
  Dec 27 (health run 08:55Z): week 15 replaced week 14: `moved.mae_gap` −0.5 (3.6 pts for them vs 4.1 for everyone
  else, n=146), ok vs −0.4. Ranked 38 (was 37).
- **Expected impact:** a `moved.mae_gap` flag that means hurt or traded players are projected worse than everyone else
  (pooled over recent weeks, judged on the players actually averaged), so the scorecard doesn't send a session after
  one boom game; the zeroed and inactive checks are unchanged.
- **Effort:** S
- **Risk:** Low (health job only; the `moved.mae_gap` baseline resets)
- **Measure:** — (one-off: `moved.mae_gap` reports the players averaged as n and a pooled gap; on weeks 9-10 it reads about
  +0.1, ok)
- **Design:** `ops/designs/Q-068.md`
- **Decision:** —

### Q-081 · Sleeper projected two Questionable players at 0 who then scored 5+ (`moved.zeroed` on watch)
- **Status:** designed
- **Area:** `shq/nfl_players.py` (this-week `proj` for the Sleeper-sourced leagues: Guillotine, Domo, Kosmonauts), the
  lineup and waiver code that reads the same number, `shq/health.py` (`moved_week` details)
- **Rank:** 39
- **Added:** 2026-12-13 by the nightly pass, from health.json flag `moved.zeroed` (watch)
- **Evidence:** health.json 08:55Z Dec 13, `sections.moved`, week 13: `moved.zeroed` 2 (n=145) vs baseline 0 (set
  Nov 12), tolerance 2, status watch. Section notes: "Mack Hollins (NE, tagged Q): we projected 0, he scored 9.2";
  "Jameis Winston (NYG, tagged Q): we projected 0, he scored 6.3"; both rows from Domo Arigato. Weeks 9-12: 0 each.
  The players file the check read (`docs/data/players_nfl.json` at 5f16d6e, Dec 4 01:07Z): Domo takes "This week" from
  Sleeper, 3-Ball FB and Bro-vid19 from ESPN; Hollins 0.0 in Domo vs 8.8 in the ESPN leagues, Winston 0.0 vs 1.6, and
  Sleeper's next-4-weeks list had week 13 at 0.0 for both. Guillotine and Kosmonauts read the same Sleeper number.
  n=2 in 5 weeks, both free agents in a league that is out of the race. Not confirmed: whether Sleeper showed 0 all
  week (Sleeper's API is blocked from the cloud job).
  Dec 20 (health run 08:55Z): week 14: `moved.zeroed` 0 (n=130), back to its baseline without a change; week 13's two
  (Hollins, Winston) are still the only cases in weeks 9-14. Ranked 38 (was 37): the Measure is met on its own; worth
  holding unless it recurs.
  Dec 27 (health run 08:55Z): it recurred in week 15: Carson Beck (ARI, tagged Q) projected 0, scored 13.5;
  `moved.zeroed` 1 (n=146), reported ok against baseline 0. Three cases in weeks 9-15 (Hollins, Winston, Beck). Ranked
  39 (was 38).
- **Expected impact:** a Questionable player Sleeper zeroes but ESPN projects isn't ranked as a 0 in Guillotine,
  Kosmonauts and Domo waiver and lineup advice; the health check says which source projected him.
- **Effort:** S
- **Risk:** Low (only players Sleeper has at exactly 0 who are merely Questionable)
- **Measure:** `moved.zeroed` (back to 0), `moved.mae_gap` (no worse)
- **Design:** `ops/designs/Q-081.md`
- **Decision:** —

### Q-084 · Our football "Start X over Y" calls slipped to 9 of 16 right (`exp.calls_right` on watch)
- **Status:** measuring
- **Area:** `shq/experts.py` (the calls check), `shq/health.py` (`experts` section); the lineup model itself (Sleeper
  projections) only if the check keeps sliding
- **Rank:** 40
- **Added:** 2026-12-27 by the nightly pass, from health.json flag `exp.calls_right` (watch)
- **Evidence:** health.json (08:55Z Dec 27, `sections.experts`): `exp.calls_right` 0.562 (n=16) on watch vs baseline
  0.643 (set Dec 15, tolerance 0.1); note: "Our lineup moves: 9 of 16 right; the experts disagreed on 6 and we were
  right on 3 of those" (`exp.calls_vs_experts` 0.5, n=6). On Dec 20 it was 9 of 14 (0.643, ok, Q-052). Both week 15
  calls lost: "Domo Arigato: start Mike Gesicki (0.0) over Kenyon Sadiq (12.8) wrong; experts had them #20 vs #33"
  and "Kosmonauts: start Matthew Stafford (15.0) over Anthony Richardson Sr. (16.4) wrong; experts had them #14 vs
  #3". The wide test still favours the current model: weeks 1-15, 26,275 pairs, Sleeper 58.1%, experts 57.1%, blend
  58.3%; the blend beat Sleeper in 7 of 15 weeks (`exp.blend_edge` +0.0012; the switch needs 1%+ in 70%+). 16 calls
  is too few to act on: one more right or wrong moves the rate by 6 points.
- **Expected impact:** none yet. Decide when there are 30+ calls (likely not before next season: about 2 calls a week
  and 2 NFL weeks left). If the rate is still under 0.55 then, look at the calls where the experts disagreed by 10+
  spots, as Stafford over Richardson (#14 vs #3) did.
- **Effort:** S (to judge); M if it leads to a model change
- **Risk:** Low (no change proposed)
- **Measure:** `exp.calls_right` (back to 0.6+ at n ≥ 30), `exp.calls_vs_experts`, `exp.blend_edge`
- **Design:** —
- **Decision:** —

## Done

(Items move here when verified, newest first, with the commit and the health.json numbers that confirmed them.)

### Q-052 · Expert consensus ranks on every football decision (instead of checking FantasyPros)
- **Status:** verified (ffb2854; Dec 20)
- **Area:** `shq/experts.py` (new: fetch + 3h cache, consensus and "lately" ranks, cross-platform player match, league
  block, "where we disagree", pairs backtest), `shq/advice.py` (`expert_ranks`, `expert_block`, `advice["experts"]`),
  `shq/run.py` (guillotine bid names), `shq/leagues.py` (roster row `exp`), `shq/nfl_players.py` (`exp_wk`,
  `exp_lately`, `exp_range`), `shq/health.py` (section `experts`, checks `exp.*`), `docs/lib/core.js` (tags under each
  line, disagree section, roster rows, Today, Weekly), `docs/players/index.html` (Experts + Exp lately columns),
  `tests/test_experts.py`
- **Rank:** —
- **Added:** 2026-11-10 by a Sports HQ build session (via Claude Ops)
- **Evidence:** Michael, Nov 10 7pm: "I find myself going to FantasyPros regularly still because i trust it to be more
  reliable for certain things." FantasyPros checked first: robots.txt allows its ranking pages, but its Terms of Use
  (fantasypros.com/about/legal/) allow only "a single copy made for personal use" and forbid republishing; Sports HQ
  is a public repo and site. Its API (fantasypros.com/api-data/) needs a key: free tier "non-production use" only,
  personal use = $8.99/mo Premium or a HOF member's personal key; no account was created. ESPN's analysts' weekly PPR
  ranks (8 experts, ~330 players a week) come free from the public ESPN fantasy API the 3-Ball leagues already use.
  ESPN has no in-season NBA expert ranks and no rest-of-season football ranks in that feed.
  Nov 11 (health run 08:55Z): section `experts` ok; `exp.calls_right` 0.5 (n=2) and `exp.calls_vs_experts` 1.0 (n=1)
  still waiting; `exp.blend_edge` +0.0043 (n=15,973), under the 1% switch rule.
  Nov 13 (health run 08:55Z): unchanged; `exp.last_week_edge` +0.0026 (n=1,761).
  Nov 14 (health run 08:55Z): unchanged (`exp.calls_right` 0.5 n=2, `exp.blend_edge` +0.0043, `exp.last_week_edge`
  +0.0026); week 10's numbers arrive after Monday's game.
  Nov 15 (health run 08:55Z): unchanged (`exp.calls_right` 0.5 n=2, `exp.blend_edge` +0.0043, `exp.last_week_edge`
  +0.0026); week 10 arrives after Monday's game.
  Nov 17 (health run 08:55Z): week 10 is in. `exp.blend_edge` +0.0036 (n=17,639; was +0.0043), blend better than
  Sleeper in 5 of 10 weeks; `exp.last_week_edge` −0.0033 (n=1,666), the first negative week; `exp.calls_right` 0.5
  (2 of 4, waiting) and `exp.calls_vs_experts` 0.5 (n=2). Far from the switch rule (1%+, 70%+ of weeks): display only
  stays right.
  Nov 18 (health run 08:55Z): unchanged from Nov 17 (`exp.blend_edge` +0.0036 n=17,639, `exp.last_week_edge` −0.0033,
  `exp.calls_right` 0.5 n=4 waiting); week 11 arrives after Monday Nov 23.
  Nov 19 (health run 08:55Z): unchanged (`exp.blend_edge` +0.0036 n=17,639, `exp.last_week_edge` −0.0033,
  `exp.calls_right` 0.5 n=4 waiting); week 11 arrives after Monday Nov 23.
  Nov 20 (health run 08:55Z): unchanged (`exp.blend_edge` +0.0036 n=17,639, blend better in 6 of 10 weeks,
  `exp.last_week_edge` −0.0033, `exp.calls_right` 0.5 n=4 waiting); week 11 arrives after Monday Nov 23.
  Nov 22 (health run 08:55Z): unchanged (`exp.blend_edge` +0.0036 n=17,639, `exp.last_week_edge` −0.0033,
  `exp.calls_right` 0.5 n=4 waiting); week 11 arrives after Monday Nov 23.
  Nov 23 (health run 08:55Z): unchanged (`exp.blend_edge` +0.0036 n=17,639, `exp.last_week_edge` −0.0033,
  `exp.calls_right` 0.5 n=4 waiting); week 11 arrives after Monday Nov 23.
  Nov 24 (health run 08:55Z): week 11 arrived: `exp.blend_edge` +0.0029 (n=19,322; was +0.0036 n=17,639),
  `exp.last_week_edge` −0.005 (n=1,683); the blend beat Sleeper in 5 of 11 weeks, still short of the switch bar (1%+
  better in 70%+ of weeks). `exp.calls_right` 0.5 (n=4) and `exp.calls_vs_experts` 0.5 (n=2) still waiting.
  Nov 25 (health run 08:55Z): unchanged (`exp.blend_edge` +0.003, n=19,316; `exp.last_week_edge` −0.0044, n=1,683;
  blend beat Sleeper in 5 of 11 weeks; `exp.calls_right` 0.5 n=4, `exp.calls_vs_experts` 0.5 n=2, waiting). Week 12
  arrives after Mon Nov 30.
  Nov 26 (health run 08:55Z): unchanged (`exp.blend_edge` +0.003, n=19,316; `exp.last_week_edge` −0.0044, n=1,683;
  `exp.calls_right` 0.5 n=4, `exp.calls_vs_experts` 0.5 n=2, waiting). Week 12 arrives after Mon Nov 30.
  Nov 27 (health run 08:55Z): unchanged (`exp.blend_edge` +0.003, n=19,316; `exp.last_week_edge` −0.0044, n=1,683;
  `exp.calls_right` 0.5 n=4, `exp.calls_vs_experts` 0.5 n=2, waiting). Week 12 arrives after Mon Nov 30.
  Nov 29 (health run 08:55Z): unchanged (`exp.blend_edge` +0.003, n=19,316; `exp.last_week_edge` −0.0044, n=1,683;
  `exp.calls_right` 0.5 n=4, `exp.calls_vs_experts` 0.5 n=2, waiting). Week 12 arrives after Mon Nov 30.
  Dec 6 (health run 08:55Z): week 12 is in. `exp.blend_edge` +0.0031 (n=20,937; the blend beat Sleeper in 6 of 12
  weeks, the switch needs 1%+ and 70%+), `exp.last_week_edge` +0.0043 (n=1,621); `exp.calls_right` 0.5 (n=6),
  `exp.calls_vs_experts` 0.667 (n=3), both still waiting. No switch due.
  Dec 13 (health run 08:55Z): week 13 is in. `exp.blend_edge` +0.0016 (n=22,709; the blend beat Sleeper in 6 of 13
  weeks; the switch needs 1%+ in 70%+), `exp.last_week_edge` −0.0153 (n=1,772); `exp.calls_right` 0.625 (n=8),
  `exp.calls_vs_experts` 0.75 (n=4), both still waiting. No switch due.
  Dec 20 (health run 08:55Z): week 14 is in. 24,511 pairs: Sleeper 58.0%, experts 57.1%, blend 58.2%; the blend beat
  Sleeper in 7 of 14 weeks (`exp.blend_edge` +0.0016; the switch needs 1%+ in 70%+), so start/sit stays on Sleeper as
  designed. `exp.calls_right` 0.643 (9 of 14) is now judged, ok; `exp.calls_vs_experts` 0.6 (n=5). The expert tags and
  the nightly checks work as Expected impact said: verified Dec 20.
- **Expected impact:** every football fix, lineup move, waiver add and guillotine bid shows "ESPN experts: <player>
  WR18 this week, WR22 lately"; roster rows, Today and Weekly too; the Players page gets sortable Experts / Exp lately
  columns (green/red where they differ from our week rank by 10+ spots, 6+ at QB/TE); each league page lists "Where we
  disagree with the experts" (both numbers). Backtest, weeks 1-9 2026, 15,973 start/sit pairs (same position, within 12
  expert ranks, both played, half PPR): Sleeper 57.5%, experts 56.8%, 50/50 blend 57.9%, blend better in 5 of 9 weeks.
  Not a clear win, so start/sit and adds still run on Sleeper's projections (display only).
- **Effort:** M
- **Risk:** Low (display + a nightly check; the lineup model is unchanged; an ESPN outage leaves the last cache or no
  tags, never a failed run). Players parked at the bottom of the experts' lists (bye, ruled out) show as "not ranked to
  play this week", and their "lately" skips those weeks.
- **Measure:** health.json section `experts`: `exp.blend_edge` and `exp.last_week_edge` (switch start/sit to the blend
  when it is 1%+ better and wins 70%+ of weeks; the section's note says so), `exp.calls_right` (our "Start X over Y"
  calls that outscored, baseline-tracked), `exp.calls_vs_experts`.
- **Design:** `shq/experts.py` docstring. Weekly ranks are read at most every 3h (`.cache/espn_experts.json`, generic
  User-Agent, nothing personal); this week's rank appears once ESPN publishes it (usually Tue-Wed).
- **Decision:** requested by Michael via Claude Ops, Nov 10 (FantasyPros itself not used: terms; paid key would be his call)

### Q-072 · Dynasty add lines show the add's value but not the drop's, so the dynasty trade-off is invisible
- **Status:** verified 2026-12-13 (built Nov 29 outside the queue, FEEDBACK.md Handled #8)
- **Area:** `shq/waivers.py` `line()` (and `adds()`, which already ranks dynasty swaps by `fa.val − drop.val`);
  `shq/draft_race.py` `keep_add` (Domo's +250 rule) uses the same lines
- **Rank:** —
- **Added:** 2026-11-20 by the nightly improvement pass (FEEDBACK.md Inbox, #8)
- **Evidence:** FEEDBACK.md Inbox, 2026-11-19 💡 · A · Scoreboard · 3-Ball FB · comment on: "Add Malik Washington (WR,
  MIA, 9.9/gm, value 1,190) for Treylon Burks (WR, your …": "does this make sense from a dynasty perspective? no dynasty
  analysis or trade-off presented." ([#8](https://github.com/mbryan20/sports-hq/issues/8)). In the code, `line()` prints
  `value` for the add only; the drop gets position, depth and ppg. Our own data had the answer: players_nfl.json at
  cd5d8765 (Nov 19 14:02Z), 3-Ball FB: Washington FantasyCalc 1,190, Burks 441, so the swap was +749 dynasty value and
  "+2.3 pts over the next 4 weeks". Same gap in Domo's draft-pick mode: its +250 dynasty rule can't be checked from the
  page or lineups.json (Q-069 evidence, Nov 18-20).
  Nov 21: 659b82fc (Nov 20, "our player values", hopper item 11) changed `line()` to print "value X, ours Y" for the
  add where our value differs, and dynasty ranking and Domo's stash rule now use `pv_model.dv()` (ours where live: QB,
  WR in season). The drop still gets no value, so the gap stands; the build should show the drop's and the net in the
  same `dv()` terms the ranking uses. Stays 3.
  Nov 22 (lineups.json 05:02Z): 3-Ball FB has 1 add line and Domo 2 (Tommy DeVito, value 847, for Jalen Nailor; Corey
  Kiner, value 873, for Jaylen Wright); the drops still show no value. Stays 3.
  Nov 23 (lineups.json 08:54Z): 3-Ball FB 1 add line, Domo 2 (values 706 and 628 shown for the adds only). Ranked 4
  (was 3).
  Nov 25: no new feedback; Domo and 3-Ball FB add lines still show only the add's value. Ranked 6 (was 5): Q-075
  added at 5.
  Nov 26: no new feedback; Domo and 3-Ball FB add lines still show only the add's value. Stays 6.
  Nov 27 (lineups.json 08:08Z): no new feedback; Domo's 3 add lines show the add's value only (Tommy DeVito 912 for
  Jalen Nailor, Mason Rudolph 947 for Will Shipley, Corey Kiner 767 for Jaylen Wright); 3-Ball FB has none today.
  Stays 6.
  Nov 29: not re-read tonight. Stays 6.
  Dec 6: not re-read tonight. Ranked 9 (was 6).
  Dec 13 (lineups.json 08:16Z): built outside the queue (FEEDBACK.md Handled #8, Nov 29: `shq/waivers.dynasty_text`,
  tests/test_dynasty_tradeoff.py). Every live dynasty add line now ends "Dynasty: value X vs Y (+Z)": Domo "value 780
  vs Jalen Nailor 183 (+597)", "680 vs Will Shipley 347 (+333)", "980 vs Andrei Iosivas 179 (+801)". The one-off
  Measure passes: verified.
- **Expected impact:** every dynasty swap (3-Ball FB, Domo) says what it gains or costs in dynasty value next to the
  points, so Michael can judge the move without opening FantasyCalc; a swap that gives up value for points is never
  silent.
- **Effort:** S
- **Risk:** Low (text only; which adds are suggested doesn't change)
- **Measure:** — (one-off: the next live 3-Ball FB and Domo add lines show "dynasty ±N (add vs drop)")
- **Design:** `ops/designs/Q-072.md`
- **Decision:** —

### Q-014 · Morning runs depend on GitHub's late crons, and manual dispatches get dropped
- **Status:** verified 2026-12-06 (shipped d2bfcb7, built as Q-029)
- **Area:** `.github/workflows/run.yml` (concurrency, lines 46-48), the 7:30am laptop daily sync prompt
- **Rank:** — (approved and being built as Q-029; no longer ranked)
- **Added:** 2026-11-04 by the nightly pass, from `reviews/2026-11.md` "Ranked improvements" #3 and IDEAS.md "Proposed by monthly review"
- **Evidence:** `reviews/2026-11.md` (Reliability): 26 "cancelled" Sports HQ runs never started because `concurrency:
  cancel-in-progress: false` keeps one waiting run, and 7 manual dispatches were dropped (Oct 25, 28, 30). On 3 of 8 weekday
  mornings no run fired between 8am and late morning; Mon Oct 26's 6h22m gap meant no 8am digest. Still open Nov 4: run.yml
  has the same single concurrency group, and no `ops/tasks/*.md` ends with `gh workflow run run.yml`. Same pattern tonight:
  `model-health.yml`'s 2:50am CT cron (`50 8 * * *`) had not run by 3:53am CT; its only run ever is the Nov 3 manual dispatch.
  Nov 5: it happened again on Wed Nov 4. No Sports HQ run between 2:59am and 11:06am CT (data commits 08:59Z, then 17:06Z:
  8h07m), so the 8am digest was about 3 hours late; Nov 3 00:00Z - Nov 5 10:00Z, 17 runs started (2 more cancelled) in 58
  hours. `model-health.yml`'s two slots (2:50am, 4:50am CT) ran at 10:37am and 12:15pm CT (7h47m and 7h25m late), and
  tonight's 2:50am slot again had not run by 3:53am CT. Nov 6: same again on Thu Nov 5 (see Q-029: 8h19m data gap over 8am;
  model health 8h03m and 7h29m late). Nov 7: same on Fri Nov 6 (Q-029: 5h25m data gap over 8am; model health 7h30m and
  6h52m late). Nov 8: same on Sat Nov 7 (Q-029: no data commit 5:19am-10:19am CT; model health 6h23m and 5h49m late;
  run.yml had 3 cancelled scheduled runs of 13 on Nov 7 UTC, the single concurrency group).
  Nov 9: built as Q-029 and working (see there). Scheduled `run.yml` runs still share one concurrency group: 7 of
  20 scheduled runs since Nov 8 00:00Z were cancelled; dispatches have their own group, and none were dropped.
  Nov 10: none of the 12 scheduled `run.yml` runs since Nov 9 00:00Z was cancelled (7 of 20 the day before). War Room
  v2 is still on GitHub's crons: Mon Nov 9's 6:10am CT slot started at 4:15pm CT (22:15Z), and the Mon 10:40pm and
  11:20pm CT slots had not started by 3:55am CT Tue, so bids.json still showed week 9 (before MoneyManChas was cut)
  while the dashboard was on week 10. That gap is Q-037, built on branch `claude/improvements-nov5-6ed372` and not on
  main yet (claude-audit `changes.md`, "Overhaul 16"); it is not repeated here as a new item.
  Nov 13: none of the 17 scheduled `run.yml` runs since Nov 11 05:00Z was cancelled (weekday 8am commits: Q-029).
  Nov 14: none of the 12 scheduled `run.yml` runs since Nov 13 05:00Z was cancelled.
  Nov 15: 2 of the 13 scheduled `run.yml` runs since Nov 14 05:00Z were cancelled (runs 293 and 294, queued Sat 21:22Z
  and 23:22Z behind the 19:38Z game-day loop in the shared scheduled group), the first since Nov 9; no dispatch dropped.
  Nov 16: 6 of the 14 scheduled `run.yml` runs since Nov 15 05:00Z were cancelled (runs 305, 306, 310-313, Sunday's
  game-day loops), up from 2 of 13 the day before; no dispatch was dropped (the 3 handoff dispatches all ran).
  Nov 22: 3 of the 10 scheduled `run.yml` runs since Nov 21 09:37Z were cancelled (414-416, behind Saturday's
  19:58Z-01:07Z loop); no dispatch was dropped (all 5 laptop dispatches ran).
  Nov 29: Fri Nov 27 had a data commit at 14:02:29Z (8:02am CT) inside the loop that began 13:02Z; dispatch list not
  read tonight (left to the monthly review per the Measure).
  Dec 6: verified by the monthly review (reviews/2026-12.md, Dec 1, "Coverage gaps" and Health summary #1): "Since Nov
  9, no daytime gap" (longest daytime gap between data commits 2h34m, Sun Nov 15 after SNF locked); all 35 cancelled
  runs in November were scheduled runs, 0 manual dispatches dropped.
- **Expected impact:** the 8am digest and Tuesday Weekly tab on time; a "force" button press never vanishes.
- **Effort:** S-M
- **Risk:** Low
- **Measure:** — (one-off: data-commit gaps 8am-1pm on weekdays, and dropped dispatches, in the next monthly review)
- **Design:** `ops/designs/Q-014.md`
- **Decision:** approved 2026-11-05 (Michael, via Claude Ops)

### Q-037 · GitHub jobs still run hours late: make the laptop the clock for every time-critical one
- **Status:** verified 2026-11-25 (shipped d5d5bf7, Tue Nov 10; Tuesdays Nov 17 and Nov 24 on time, no cancelled dispatches)
- **Area:** `ops/kick.ps1` (one push per outage), `.github/workflows/war-room-v2.yml` (own concurrency group for kicks),
  `shq/run.py` (`laptop_kicks`: a push when the 2:55am kick didn't happen; "Laptop kick" footer row),
  `.github/workflows/run.yml` (game-day handoff), `.github/workflows/model-health.yml` (4:50am cron removed),
  `ops/designs/Q-014.md` "The laptop is the clock"
- **Rank:** —
- **Added:** 2026-11-09 by Claude Ops (Michael called the late GitHub jobs "clunky" and asked for a step-back review)
- **Evidence:** claude-audit `overhaul/github-reliability.md` (independent review, Nov 9): GitHub documents scheduled runs as
  best effort; War Room v2's daily 6:10am build ran 5.6-10.1 hours late on all 6 days Nov 2-9 (Tue Nov 3's first run 6:21am);
  every laptop `workflow_dispatch` since Nov 8 started within seconds (Q-029). Gaps it found: no War Room kick; a failed kick
  only writes a log line no session can read; a dispatched War Room run can be replaced by a late cron run in the shared
  concurrency group; a game-day loop that hits its 5h45m limit leaves the injury watch idle up to about 80 minutes.
  Tue Nov 10 (Claude Ops' morning review, checked against `gh run list --workflow war-room-v2.yml`): GitHub never ran the
  Mon 10:40pm, Mon 11:20pm or Tue 5:40am CT War Room builds; the first runs were 6:58am and 7:37am CT. The 6:03am strategy
  Doc was written on a week-old bids.json (`ada4348`, Mon 4:15pm CT, before the week 9 cut was confirmed).
  Nov 11: Tue Nov 10's War Room builds started 6:58am and 7:37am CT, before this shipped that evening; the laptop's
  "Kick war room" task is registered Sun Nov 15, so Tue Nov 17 is the first Tuesday the Measure can count. Since Nov
  10 05:00Z, 18 `run.yml` runs (9 laptop dispatches, 9 scheduled), all succeeded, none cancelled; model health was
  kicked at 2:55am CT (08:55Z Nov 11).
  Nov 13: still waiting for Tue Nov 17. Since Nov 11 05:00Z, 40 `run.yml` runs (17 scheduled, 23 laptop dispatches),
  none cancelled; one dispatch failed (Thu Nov 12 1:02pm CT, run 43285972190; cause not checked tonight). War Room v2's
  last 10 runs (Nov 10-12) all succeeded; model health was kicked at 08:55Z Nov 12 and Nov 13.
  Nov 14: still waiting for Tue Nov 17. Since Nov 13 05:00Z, 22 `run.yml` runs (12 scheduled, 10 laptop dispatches),
  all succeeded, none cancelled. The Nov 12 failed dispatch (run 43285972190) failed inside the step "Run (loops every
  10 min while a watch window is open or near)"; the error itself not read tonight. War Room v2 Fri Nov 13: 6:10am CT
  dispatch (12:10Z) and a 1:35pm CT scheduled run, both succeeded. Model health kicked at 08:55Z Nov 14.
  Nov 15: still waiting for Tue Nov 17. Since Nov 14 05:00Z, 20 `run.yml` runs (13 scheduled, 6 laptop dispatches, 1
  push): all 6 dispatches succeeded, none cancelled; 2 scheduled runs were cancelled (runs 293 and 294, queued Sat 21:22Z
  and 23:22Z while the 19:38Z game-day loop ran). War Room v2 built from the Sat 6:10am CT kick (`War Room v2:
  2026-11-14T12:10:31Z`); model health kicked at 08:55Z Nov 15.
  Nov 16: still waiting for Tue Nov 17. Since Nov 15 05:00Z, 17 `run.yml` runs: 14 scheduled (6 cancelled: runs 305,
  306, 310-313, Sun 16:58Z-01:35Z, each replaced in the shared scheduled group), 3 game-day handoff dispatches by
  `github-actions[bot]` (runs 304, 308, 309, all succeeded), and no laptop dispatch. The laptop's last kick was War Room
  v2 at Sun 6:10am CT (12:10Z); the 10:02pm and 11:02pm CT `run.yml` kicks (status.json was 33+ min old after the
  03:29Z commit) and the Mon 2:55am CT model-health kick (08:55Z) did not happen, the first missed 2:55am kick since
  Nov 11. `run.py`'s once-a-day "2:55am kick didn't happen" push is due from 4am CT; not checked from here. Data commits
  Sun 17:07Z-Mon 03:29Z: one gap over 15 minutes, 02:07Z-03:29Z (82 min, after the last kickoff, outside a watch window).
  Nov 17 (cloud pass, 3:5x am CT, before Tuesday's 5:40am and 6:50am CT War Room slots, so the Measure's first Tuesday
  is not readable yet): the laptop was silent from Sun 12:10Z to Mon 14:27Z (8:27am CT), then started `run.yml`, War Room
  v2 and model health within 2 seconds (a catch-up after the missed slots); since then `run.yml` dispatches every hour at
  :27 past (15:27Z-07:27Z), the Mon 10:40pm and 11:20pm CT War Room kicks ran at 04:40:06Z and 05:20:04Z, and the
  Tue 2:55am model-health kick ran at 08:55:06Z. All 13 laptop dispatches since Mon 14:27Z succeeded, none cancelled;
  the game-day handoff dispatch (run 327, `github-actions[bot]`) ran 01:07Z-02:07Z. Data commits Mon 19:27Z-Tue 02:07Z
  every 10 minutes (the game window), no gap over 15 minutes.
  Nov 18 (cloud pass, GitHub connector): Tue Nov 17 passes, the first of the two Tuesdays. War Room v2 ran from laptop
  dispatches at 11:40Z (5:40am CT; commit `War Room v2: 2026-11-17T11:40:41Z`) and 12:50:05Z (6:50am CT, run 53), both
  succeeded; later dispatches at 14:10Z and 15:10Z also succeeded. 10 laptop `run.yml` dispatches since Tue 07:27Z (runs
  338-353), all succeeded, none cancelled; the hourly kicks are back at :02 past from 13:02Z; the game-day handoff
  dispatch (run 350, `github-actions[bot]`) ran 01:37Z-04:07Z. Model health kicked at 08:55Z Nov 18 (plus a War Room
  dispatch at 08:40Z, 2:40am CT, not a listed slot). The second Tuesday is Nov 24. Not checked tonight: commit gaps
  inside game windows (no NFL game since Monday's).
  Nov 19 (cloud pass, GitHub connector): the Wed 8:02am CT `run.yml` kick is missing (see Q-029; dispatches at 13:02Z
  and 15:02Z, none at 14:02Z). War Room v2 built Wed at 12:10Z, 17:29Z and 20:24Z; the game-day handoff dispatch (run
  364, `github-actions[bot]`) ran 00:37Z-03:07Z Thu. Model health kicked at 08:55Z Nov 19. The second Tuesday is Nov 24.
  Nov 20 (cloud pass, GitHub connector): Thu Nov 19's TNF watch window was covered by one laptop dispatch (run 377,
  20:02Z-01:17Z): data commits every 10 minutes from 20:07Z to 01:17Z with no gap over 10 minutes (shq.run's window ends
  at kickoff, 01:15Z, so the loop ended by design and no handoff was needed). Afterwards hourly commits (01:28Z,
  02:02Z, 03:00Z, 03:07Z, 04:02Z, 04:49Z). Model health kicked at 08:55Z Nov 20. The second Tuesday is Nov 24.
  Nov 21 (cloud pass, GitHub connector): since Fri 13:02Z, 13 laptop `run.yml` dispatches (runs 389-406), all
  succeeded, none cancelled; the game-day handoff (run 401, `github-actions[bot]`) ran 00:37Z-03:07Z Sat after run
  396 reached its limit. Model health kicked at 08:55Z Nov 21. The second Tuesday is Nov 24.
  Nov 22 (cloud pass, GitHub connector): since Sat 09:37Z, 15 `run.yml` runs (409-423): 5 laptop dispatches (13:02Z,
  19:02Z, 02:02Z, 03:02Z, 04:02Z), all succeeded, none cancelled; 3 scheduled runs cancelled (414-416, queued
  20:43Z-23:58Z behind scheduled run 413's 19:58Z-01:07Z loop); no game-day handoff dispatch was needed. Model health
  kicked at 08:55Z Nov 22. The second Tuesday is Nov 24.
  Nov 23 (cloud pass): still waiting for the second Tuesday, Nov 24. Note: origin/main's history was rewritten Sun
  Nov 22 19:57Z (one root commit, `67b8da8`), so the commit hashes quoted in this file no longer resolve here; data
  commits since then run every ~10 minutes through Sunday's games (19:57Z-01:37Z), then hourly. Model health kicked at
  08:55Z Nov 23.
  Nov 24 (cloud pass, 3:5x am CT, before Tuesday's 5:40am and 6:50am CT slots): the second Tuesday isn't readable
  yet. Mon night's War Room kicks ran (commits `War Room v2: 2026-11-24T04:40:34Z` and `05:20:30Z`, 10:40pm and
  11:20pm CT); model health kicked at 08:55Z Nov 24. 9 laptop `run.yml` dispatches since Mon 05:00Z (runs 441-447,
  451, 453), all succeeded, none cancelled. The game-day handoff (run 449, `github-actions[bot]`) ran 00:37Z-03:07Z
  Tue after run 447 reached its limit, but scheduled run 450 started 73 s later and looped beside it (split out as
  Q-074).
  Nov 25 (cloud pass, GitHub connector): Tue Nov 24 passes, the second of the two Tuesdays. War Room v2 built at
  11:40:35Z (5:40am CT) and 12:50:35Z (6:50am CT), both within a minute of the slot (Nov 17: 11:40Z and 12:50Z).
  Since Tue 05:00Z, 18 `run.yml` runs (454-471): all succeeded, none cancelled (10 laptop dispatches, 1 handoff, 7
  scheduled). Data commits inside Tue's watch window (18:02Z-03:07Z) every 10 minutes, no gap over 15 minutes; the
  game-day handoff (run 467, `github-actions[bot]`) took over 00:37Z-03:07Z Wed after run 465 reached its limit, and
  scheduled run 468 (02:16:55Z) made one pass and stopped. All three Measure parts met: verified.
- **Expected impact:** every time-critical build on time while the laptop is on; one push when the laptop can't start jobs,
  and one a day when it has gone quiet; no injury-watch gap between game-day loops.
- **Effort:** S-M
- **Risk:** Low (two new push types, each at most once per outage or day; the handoff only fires when a loop hits its time
  limit while a watch window is still open)
- **Measure:** — (one-off: Tuesday War Room builds within 5 minutes of 5:40am and 6:50am CT for two weeks; no cancelled
  dispatches; no gap over 15 minutes between `data:` commits inside game windows)
- **Design:** claude-audit `overhaul/github-reliability.md` §3 (option B); as built in `ops/designs/Q-014.md` "The laptop is
  the clock". The Windows task "Kick war room" is not part of this item's commits: it is staged in claude-audit
  `overhaul/staged/github-kicks.ps1` and registered Sun Nov 15 9:00am by the "Overhaul: apply staged edits" task.
- **Decision:** approved 2026-11-09 (Michael's Nov 9 instruction, via Claude Ops; extends the approved R1 / Q-029)

### Q-070 · Usability fixes P1-P3: one list behind the counts, a "Do this now" strip, one-line rows on a phone
- **Status:** built Tue Nov 17 8:09am CT (8b2f842), from the HQ usability check of Nov 16; logged here by the Nov 18
  nightly pass (it was built outside the queue).
- **What:** P1: `SHQ.feed` includes the Picks page's red CHANGE lines (`docs/picks/alerts.json`, `picks/pp/cards.py`
  `write_alerts`), so the home counts ("Picks to change"), the Today tile and the Pool Picks tile read one list. P2: a
  "Do this now" strip first on the home page (top 3, next lock, guillotine waivers); rows and panels open in place; War
  Room tabs on one scrolling row. P3: footer and header links to his HQ; the Guillotine league name spelled right
  (`shq/leagues.py` `fix_name`, `warroom/model.py`); War Room pages get the site icon. Tests `tests/test_usability_nov17.py`.
- Not verified: no health check covers it; Michael's next feedback on layout A is the measure.

### Q-049 · Duplicate phone pushes: one push per piece of news
- **Status:** verified (1af7a32; verified 2026-11-18)
- **Area:** `shq/pushes.py` (new: Tuesday morning push, digest vs injury watch, laptop-outage push), `shq/notify.py`
  (`seen`/`mark`, origin/main read before a real push), `shq/statemerge.py` (new git merge driver) + `.gitattributes` +
  `.github/commit_data.sh`, `shq/radar.py` (`send_all`), `shq/run.py` (push calls only: radar queue, outage symptoms,
  `laptop_kicks` row flag, digest/plan/wrap-up push calls, morning push), `shq/wrapup.py` (`run(deliver=)`),
  `picks/pp/lines.py` (`held`, `origin_sent`), `tests/test_push_dedupe.py`, `tests/test_laptop_kick.py`
- **Rank:** —
- **Added:** 2026-11-10 by a Sports HQ build session (via Claude Ops)
- **Evidence:** claude-audit `cleanup-2026-11-10/inv-outputs.md` section 2 (push log + run summaries, Nov 8-10): Tuesday
  reaches ~11-12 pushes. Nov 10: NBA radar x2 at 7:02am (one per league, same run; `state/alerts.json`
  `espn:nba:184031:radar:2026-11-10` and `espn:nba:190278:radar:2026-11-10` both 13:02:43Z), "Week 10 plan ready"
  7:02, digest 8:02 and wrap-up final 8:02 (the same pickups and start/sit moves three times). Stale pool lines: 6 pushes
  Wed Nov 4-Sat Nov 7, one at 1:29am (`state/pick_lines_sent.json` 2026-11-05T07:29Z). A laptop/Chrome outage could push
  "ESPN sync is stale" per league, "roster sync is stale" and "Laptop didn't start today's Sports HQ jobs" separately.
  Nov 11: nothing to measure yet; the Measure needs Tue Nov 17's `state/alerts.json`.
  Nov 13: the radar half holds so far: `state/alerts.json` has one `radar:2026-11-11` and one `radar:2026-11-12` key and
  no per-league `espn:nba:<id>:radar:<date>` key after Nov 10 (two a day Nov 3-10). The Tuesday half waits for Nov 17.
  Nov 14: still holds: one `radar:2026-11-13` key, no per-league radar key after Nov 10. The Tuesday half waits for
  Nov 17.
  Nov 15: still holds: one `radar:2026-11-14` key, no per-league radar key after Nov 10. The Tuesday half waits for
  Nov 17.
  Nov 17: not readable yet (pass ran before Tuesday's 7am CT run); `state/alerts.json` still has only
  `tuesday:2026-11-10`. Radar keys one a day Nov 11-16 (`radar:2026-11-16` 14:27:49Z).
  Nov 18: Tue Nov 17 passes. `state/alerts.json` has `tuesday:2026-11-17` (14:02:27Z, 8:02am CT) with `weekly-
  plan:2026-11-17`, `digest:2026-11-17` and `wrapup:2026:10:final` all marked 14:02:19Z (one morning push), one
  `radar:2026-11-17` (13:02:34Z), and no per-league `espn:nba:<id>:radar:<date>` key after Nov 10.
  `pick_lines_sent.json` has one `push-day:` per day (Nov 11-14) at 21:07Z, 13:02Z, 12:04Z and 13:02Z (3:07pm, 7:02am,
  6:04am, 7:02am CT), none 10pm-6am CT. Verified 2026-11-18.
- **Expected impact:** Tuesday Sports HQ pushes 5 → 2 (radar 1, morning push 1); all sources ~11-12 → ~8-9. (1) NBA
  radar: one push a day for both basketball leagues (up to 2 risers each, 7am-9pm CT); a riser found after it waits for
  tomorrow's if still rising. (2) Tuesday: the plan (7am) waits; the first pass at or after 8am CT sends ONE push with
  today's urgent digest lines (or "Today: all clear."), "Week N plan: start/sit and FA adds are on the Weekly tab." and
  the wrap-up final's headline, tap = the wrap-up PDF (PDF / Web page buttons, 3-min delay for Pages). Each part's own
  key (`weekly-plan:`, `digest:`, `wrapup:`) is marked, so none pushes again by itself; a part that wasn't ready (the
  wrap-up crashed, the plan built late) pushes alone later. Other days: digest and wrap-up as before. Every day the
  digest push leaves out an urgent line about a starter the injury watch already pushed ("make this swap", "no healthy
  bench", "CHECK LINEUP"); nothing urgent left = no digest push. Injury-watch pushes themselves are unchanged. (3) Stale
  pool lines: never 10pm-6am CT, at most one push a CT day (`push-day:<date>`); held lines stay flagged on the Picks page
  and ride the next push while their pool is open. (4) One "Laptop/roster sync down" push per outage, listing every
  symptom (stale private-ESPN snapshot per league, stale Kosmonauts roster, no 2:55am kick by 4am); no second push until
  the laptop's kick (or, when the run list can't be read, any laptop job) lands after the push and every symptom has
  cleared (`laptop-down` / `laptop-up` in `state/alerts.json`). The guillotine chain (bid pushes, cut-risk push, War Room),
  the NBA pre-tip lineup push and the laptop tasks' own pushes are untouched.
- **Effort:** M
- **Risk:** Low (push routing only; every page and data file is written as before). Not covered: two runs passing the
  same new key within one pass of each other (each reads origin/main just before pushing, but the first commits at the
  end of its pass); the laptop guard tasks' "Chrome unreachable" / roster-sync-failed pushes (laptop side).
- **Measure:** — (one-off: next Tuesday `state/alerts.json` has `tuesday:<date>` and one `radar:<date>`, no per-league
  `radar:<date>` keys; `pick_lines_sent.json` has at most one `push-day:` per day, none sent 22:00-06:00 CT)
- **Design:** `shq/pushes.py` docstring. Dedupe across parallel runs (a laptop kick beside a cron loop): `notify.push_once`
  also reads origin/main's `state/alerts.json` right before a real push (only in Actions with a topic, never in tests;
  keys found there are kept locally), `pp.lines` does the same for `pick_lines_sent.json`, and both files merge key by
  key in `commit_data.sh`'s pull (`merge=pushstate` driver, `shq/statemerge.py`; works for Q-017's merge too) instead of
  `-X theirs` keeping one run's whole file. Tests: `tests/test_push_dedupe.py` (one class per item, a recorder in place
  of `notify.push`, ntfy and git origin reads patched to fail; a temp-repo rebase shows the driver keeps both runs' keys
  and that without it one is lost); `tests/test_laptop_kick.py` now checks the silent-kick symptom instead of a push.
  Undo: `git revert` the commit (the new state keys are harmless; the `.gitattributes` lines go with the revert).
- **Decision:** requested by Michael via Claude Ops, Nov 10

### Q-043 · Traded players and new starters get zero or old-team rest-of-season numbers after the trade deadline
- **Status:** verified (ce89445 and the Tue Nov 10 follow-up; verified 2026-11-18)
- **Follow-up (regressions found ~6:20pm):** (1) IR placement was read from ESPN's injury entry date, which is the latest
  blurb's (Etienne, on IR since Oct 1, read [0, 0, 0, 0] / ROS 0.0 after a Nov 4 / Nov 11 00:05Z blurb, and Kosmonauts
  said drop him for Geno Smith; Iosivas, Legette too). Now `state/ir_seen.json` records the first run that saw each IR
  tag (`ir_placed`; merged key by key like alerts.json); no record and no IR news in the last 7 days = minimum served;
  never zero weeks while Sleeper projects him > 0 this week. (2) The fill made up a this-week number for players
  status.confirm had softened to Q (Davante Adams, Sleeper IR: 13.8 in week 10, "Add Davante Adams (13.8/gm)" in
  Stempak; Mike Evans, Sleeper Out: 18.1) and for Doubtful players (Stevenson, Kyler Murray in the ESPN leagues). Now this
  week is never filled (no live projection = 0), and fill eligibility comes from the raw worst tag of every source
  (`raw_status`, `DEAD`: Doubtful/Out/IR/PUP/SUSP/NA). (3) A fill-in QB was filled through weeks his hurt starter is
  projected back (Drew Lock 18.7 in weeks 12-13 with Darnold back; Cousins 17.2 in weeks 11-13 with Murray back). Now a
  QB's stale or missing week is 0 when a teammate who is hurt now is projected there as the starter (≥ 100 pass yards and
  ≥ 60% of the fill); a healthy benched teammate's stale rows don't block a new starter (Mendoza case). (4) Not changed:
  `shq/status.py` `confirm` also reads ESPN's note date as the designation date (Cam Skattebo: ESPN Out, Tuesday
  21:38Z note says full practice, so OUT stands). Softening that would risk leaving a truly out player in a lineup and
  there is no designation date to use instead, so it stays as is. Code: `values.week_fills`, `live_points`,
  `raw_status`, `_qb_starter_back`, `ir_placed`/`load_ir_seen`/`save_ir_seen`, `.gitattributes`; tests: new classes in
  `tests/test_trade_deadline.py` (`IrPlacement`, `ReallyOut`, `QbRoom`; two IR tests updated to the new placement rule).
- **Area:** `shq/values.py` (`_slim` keeps each projection's team, `ros_weeks`/`ros_ppg` fill, `per_game`, `ir_games_left`,
  `live_team`, `annotate`; ROS cache format 2), `shq/leagues.py` (`make_player`, `EspnLeague._live_team`/`_player`),
  `shq/nfl_players.py` (basis text), `tests/test_trade_deadline.py`
- **Rank:** —
- **Added:** 2026-11-10 by a Sports HQ build session (audit of the Tue Nov 10 NFL trade deadline: Downs IND→KC, Allen IND→SF,
  Cousins LV→MIN, Mendoza LV's starter, Malik Willis to IR)
- **Evidence:** `docs/data/players_nfl.json` 22:47Z: Sleeper's weeks 11-12 projections still carried the old teams and week 13
  (IND/LV bye) had no row for the new teams, so Allen read [6.0, 9.4, 9.3, 0.0] = 6.2/gm (Domo), Cousins [13.8, 16.4, 16.7, 0.0],
  Mendoza [10.9, 0.0, 0.0, None] = 3.6/gm (3-Ball), Downs (shown KC) got IND's week-13 bye from the 6h players file, and
  Willis (IR) was projected 14-19 a week. Kosmonauts advised "Add Carnell Tate … for Keenan Allen (4.9/gm): fills in at WR in
  week 13". Stempak/Bro-vid19 (ESPN snapshot) still showed Cousins "LV vs SEA" at 21:05Z (really MIN @ GB, 18:00Z).
  Nov 13: the new `moved` health section (Q-057) can judge this from the week 10 run (Tue Nov 17, the first week after
  the deadline). Week 9 (before it): of 132 hurt, traded or new-starter players, 0 projected at 0 scored 5+
  (`moved.zeroed` 0) and 0 projected at 5+ sat (`moved.inactive` 0). Not checked tonight: `players_nfl.json` row by row.
  Nov 14: still waits for week 10's `moved` numbers (Tue Nov 17 run); the Nov 14 run is unchanged (week 9:
  `moved.zeroed` 0, `moved.inactive` 0, n=132).
  Nov 15: unchanged (week 9: `moved.zeroed` 0, `moved.inactive` 0, n=132); still waits for the Tue Nov 17 run.
  Nov 17 (health run 08:55Z): the `moved` section still reports week 9 (`moved.zeroed` 0, `moved.inactive` 0,
  n=132; note "Week 9: 132 players…"), so week 10, the first after the deadline, isn't judged yet even though its games
  ended Monday night. Not confirmed: whether the section waits for a later run or missed week 10.
  Nov 18 (health run 08:55Z): week 10, the first week after the deadline, is judged: `moved.zeroed` 0 and
  `moved.inactive` 0 (n=134: 126 injury tags, 4 new teams, 5 new starting QBs); the 4 traded players missed by 1.8 (LV
  to MIN), 0.4 (ARI to BAL), 6.9 (IND to KC) and 4.7 (IND to SF) pts. One-off on `players_nfl.json` (09:24Z): of 833
  healthy QB/RB/WR/TE rows with ROS 5+ across the 6 leagues, no RB, WR or TE has a 0 in `next`; 3 QB rows do (Tommy
  DeVito NE weeks 13-14; Kyle McCord MIA week 14, in 3 leagues), the hurt-starter-back rule (`_qb_starter_back`) as
  designed. Not confirmed: that MIA plays in week 14. Verified 2026-11-18. (`moved.mae_gap` went on watch the same
  night: Q-068.)
- **Expected impact:** rest-of-season, next-4-weeks, waiver and trade numbers follow a player's current team and role on the
  day of a move, not when Sleeper next rebuilds its later weeks; lineups lock on the right kickoff after a trade.
- **Effort:** M
- **Risk:** Low (a healthy player Sleeper deliberately stopped projecting would now get his live number; out/IR players don't)
- **Measure:** — (one-off: no healthy skill player with a live projection shows a 0 in `next` on a week his team plays)
- **Design:** a week whose projection is missing or was made for another team takes the player's live per-game number (this
  week's Sleeper projection when it's for his current team, else the average of his up-to-date weeks, else 0 as before),
  never for OUT/IR/PUP/SUSP players. Team and bye come from Sleeper's live projections, then the players file, then the
  platform; a Yahoo or ESPN snapshot team that differs from Sleeper's live team gives way for opponent, kickoff and bye. A
  confirmed IR tag (status.confirm) scores 0 for the games left on the 4-game minimum, placement estimated from ESPN's
  injury entry date (unknown date: all 4). Tests: `tests/test_trade_deadline.py`.

### Q-066 · Player views explained, ROS ranks, handcuff rule 14, Ask at home
- **Status:** built Sat Nov 14 morning at Michael's request (via Claude Ops: "I don't know what all I am looking at here ...
  at least 20 improvements ... Rest of season rankings and thoughts"). 25 items, listed on docs/whats-new/ (data/whatsnew.json).
- **Handcuffs (fantasy rule 14):** warroom/model.js counts a 12% weekly miss chance for every starting RB (25% Q, 75% D) with a
  same-team backup filling in at his own average from the weeks the starter missed; a handcuff is dropped only when the add's
  lineup points are 2x his insurance and the move costs nothing this week (handcuffCheck, shown in the bids table, Try a move
  and bids.json handcuff_check). Football card code: shq/waivers.py cuff_check, shq/swap.py handcuff_of.
- **Explained:** ? on every War Room and Players column; player cards; ROS ranks tab; docs/data/ros.json (FantasyPros ROS
  consensus snapshot, Nov 12-14; not refreshed automatically yet).
- **Ask:** docs/lib/ask.js and move.js: "Ask at work (GitHub, public)" and "Ask at home (private)" (claude.ai/new?q= prefill).
  Pool Picks has a key for the CHANGE lines and its own Ask box.
- Not verified: the home button with a signed-in claude.ai (link built per Anthropic's support article); ros.json goes stale
  until a job refreshes it.

### Q-046 · Site polish: wrap-up cuts mid-word and margins off by 0.1, stale picks card unlabeled, small phone taps
- **Status:** verified (ae9cd9f)
- **Area:** `shq/wrapup_render.py` (`short`), `shq/wrapup.py` (`margin`, `h2h_line`), `docs/wrapups/` (index, weeks 8-9
  re-rendered from saved JSON), `picks/pp/cards.py` (`card_over`, `old_card_html`), `docs/picks/index.html` (banner added
  to the live page), `docs/lib/core.js` (`SHQ.picksStale`), `docs/lib/core.css` (`.pill`, `.fb button`),
  `docs/index.html` (Players tile)
- **Rank:** —
- **Added:** 2026-11-10 by a Sports HQ build session (site review via Claude Ops)
- **Evidence:** wrap-up archive rows ended "…Most left" / "…Yahoo en" (`[:220]`); week 9 read "182.8-7.0 … by 175.7"
  and "166.5-141.5 … by 25.1" (margin from raw 182.76-7.04); /picks/ on Tue Nov 10 still showed Saturday's "SAT REFRESH"
  card with "next lock Sat 10:55am CT" and no label; footer "Picks cards: 3d ago" amber every Tue/Wed (30-hour rule on a
  Wed-Sat job); 👍/👎 22px and header pills 28px tall; Players/War Room/Wrap-up header links hidden under 420px.
  Nov 14 nightly pass (verified, one-off): week 9's wrap-up now reads "182.8-7.0 … by 175.8" and "166.5-141.5 … by
  25.0" (was 175.7 and 25.1), the JSON the same; all 3 short versions in the wrap-up archive end on a whole sentence
  ("… Most left on a bench: 15.6 in Domo Arigato.", "… 20.5 in Stempak.", "… Ball is Life."). The footer's picks rule is
  `SHQ.picksStale` (`docs/lib/core.js:405`). Not seen live: the Tuesday "Last week's card" banner and the 36px taps
  (covered by the item's tests).
- **Expected impact:** archive short versions end on a whole sentence; margins match the scores shown; an old picks card
  says so ("Last week's card … New drafts post Wednesday 9pm CT") from the Tuesday after it was built; the footer is amber
  only when a Wed 9pm / Thu 8pm / Fri 9pm / Sat 8am CT build was missed (3h grace, fresh from 2h before the slot, like
  picks-backup.yml); tap targets at least 36px; Players one tap from the home page (War Room and Wrap-up tiles already were).
- **Effort:** S
- **Risk:** Low (display only; week 8 margins also corrected: 79.2, 13.9, 24.5)
- **Measure:** — (one-off)
- **Design:** tests: `tests/test_wrapup.py` (short version, margins), `tests/test_pick_breakdowns.py` (`card_over`, banner),
  `tests/test_core_js.py` (`SHQ.picksStale`, Node; skipped without Node). Checked at 375px and desktop, light and dark.
- **Decision:** bug fixes requested by Michael via Claude Ops, Nov 10

### Q-030 · R2: a BTO bet on the Thursday game gets no final check before it locks
- **Status:** verified (fd1551f; first real run Thu Nov 12 4:07pm CT pushed a saved-bet difference)
- **Area:** `picks/pp/thu_check.py` (new), `ops/tasks/pool-picks-thu-bto-check.md` (new task prompt), `tests/test_thu_check.py`
- **Rank:** —
- **Added:** 2026-11-05 from the claude-audit proposal (item R2)
- **Evidence:** the BTO "final" card runs Thu 8pm, after the Thursday NFL game kicks off (7:15pm); BTO locks each game at
  kickoff (Nov 4: Michael's saved JAX bet locked Thu 7:15pm, `pp/push.py` `early_lock`). Nov 5 dry run on real data: saved
  bets (read Wed 9:20pm) differ from the draft card on all 5 games, JAX @ BAL locking 7:15pm.
  Nov 6 nightly pass: still shipped; it shipped Thu 6:06pm CT, after that week's 4pm slot, so the first real run is Thu
  Nov 12 (not checked tonight: that the Claude Ops task exists).
  Nov 7: claude-audit `changes.md` (Nov 5 ~6:35pm) records that Claude Ops created the local task
  `pool-picks-thu-bto-check` (Thu 4pm, next Nov 12), saved in the Default permission mode rather than Auto and due to be
  re-saved in Auto. Not confirmed: that it has been re-saved.
  Nov 8: the task list shows `pool-picks-thu-bto-check` enabled, Thursdays 4:07pm, next run Thu Nov 12 (never run yet).
  Not confirmed: its permission mode (the list doesn't show it).
  Nov 9: claude-audit `changes.md` (Nov 8) records the task re-created in Auto mode (same prompt, Thu 4pm); first run
  Thu Nov 12.
  Nov 10: unchanged; first run Thu Nov 12.
  Nov 11: unchanged; first run Thu Nov 12, 4pm CT.
  Nov 13 (verified): the first real run, Thu Nov 12 4:07pm CT (local task `pool-picks-thu-bto-check`, succeeded in about
  1 minute), found the saved BTO bet didn't match the card and pushed, before the Thursday lock. The one-off passes.
- **Expected impact:** a push before the Thursday lock whenever the saved bets and the card disagree; silence otherwise.
- **Effort:** S
- **Risk:** Low (read-only; pushes only on a difference or an unreadable site)
- **Measure:** — (one-off)
- **Design:** the task runs Thu 4pm CT. `py -m pp.thu_check --needed` exits 3 when this week's BTO slate has no Thursday game
  still to play, so most weeks it stops before opening Chrome. Otherwise it reads the saved bets read-only (RUNBOOK
  "Every card run" A), writes them to a temp file outside the repo (no commit, so the main checkout stays clean for the
  8pm run), and `--saved <file> --push` compares them with `picks/data/published/<year>-wNN-bto.json` (the latest posted
  card: Wednesday's draft at 4pm). Choices: one "yours → card" line per game rather than `push.compare_ats`'s single
  package line (the brief asked for exact lines); the Thursday game's line first; wagers compared as numbers ("$1,660" =
  1660) and picks by team and line; an unreadable site still pushes a "check before <lock>" line.
- **Decision:** approved 2026-11-05 (Michael, via Claude Ops)

### Q-063 · Clear a Fix now line; screenshots in Ask Claude
- **Status:** built Thu Nov 12 ~8:30pm CT at Michael's request (his Ask on issue #4: "Need the ability to clear items
  like this on fix now and also to send screenshots").
- **Clear:** each Fix now line has a Clear button: hidden on that device at once, and a pre-filled GitHub issue
  (label `clear`) that `clear.yml` records in docs/data/cleared.json, so builds leave it out of Fix now, Today and the
  texts everywhere for 7 days or until the problem changes (key = the problem part, letters only; shq/cleared.py).
  Cleared lines list under "N cleared" with Undo (this device).
- **Screenshots:** paste or drag them into the GitHub page the Ask box opens; ask.yml downloads them (GitHub's image
  hosts only, up to 4, no token sent) and Claude reads each one. The Ask button no longer overwrites the clipboard, so
  a copied screenshot survives.
- Not yet verified end to end: no real Clear or screenshot issue has been opened (that would post publicly as Michael).
- Tests: tests/test_cleared.py, tests/test_asks.py (Screenshots).

### Q-062 · War Room revamp: honest win chances, backup claims, Michael's rules as hard checks
- **Status:** built Thu Nov 12 for Tuesday Nov 17's bids (Michael approved plan parts 1-3 through Claude Ops). Details
  in warroom/README.md "Nov 12 revamp". Rival-by-rival prices fitted every build; calls Bid / Coin flip / Long shot /
  Backup by honest chance; backups on one drop (Sleeper's copy rule, worst case = top bid of each chain); rules.json
  (reserve, league-winners cap, marginal claims at $0, never drop this week's starter for an add who wouldn't start);
  bids.json claim_list in Sleeper order with a why per claim; the page shows that list at default settings.
- Replay of weeks 2-9 (prices fitted on earlier weeks only): +12.1 title-odds points for $26 vs +7.4 for the old
  prices and +13.6 for $182 actually bid. Time-forward calibration weeks 6-9: 20% bids won 17% (old ladder: 1%).
- Not done here (plan items 4-6, after Tuesday): phone-first page layout, market check vs Survive The Chop prices,
  post-waiver report card. The three Tuesday job prompts need the staged edits in
  claude-audit/cleanup-2026-11-10/staged-warroom-prompts.md (applied by Claude Ops in a turn Michael types).
- Tests: tests/test_warroom_revamp.py.

### Q-061 · Picks: keep a saved Yahoo pick the card's own season numbers favor; every push says what changed since the last card
- **Status:** shipped (Thu Nov 12 redraft). Found when Ops asked for a picks redraft: Wednesday's card told Michael
  "switch Kansas to West Virginia" while its own "value of taking the other side" note said Kansas raised his chance
  to win the group (0.8% -> 1.0%) and its stats gave Kansas 54%. `pp.cards.keep_saved_picks` now keeps any saved Yahoo
  pick whose season gain is at least 0.05 pts (`MIN_GAIN`; smaller gains are inside the sim's ~0.1-pt noise), with
  reason "Your pick kept: <team> wins N%, adds X pts season chance", drops it from Upset watch, and the CHANGE line no
  longer fires. Kept Kansas (+0.17) and Texas A&M; Cincinnati (+0.03) stayed a switch to Iowa St. (commits 272d470,
  0a2984a; the 0.05 floor, gain-based reason, kept-dog count in the underdog note and clearer note headers came from
  the second-opinion check).
- `pp.push` opens every card push with "Changed since <previous card time>:" and one line per pool change
  (old -> new, with the new card's reason), or "no pick, line or wager changed". The previous card comes from git.
- Tests: tests/test_yahoo_value.py KeepSavedPick, tests/test_pick_push.py ChangedSince.

### Q-060 · NBA values: try DARKO's projected minutes (and shrunk short-sample values) behind a switch, decided by the backtest
- **Status:** shipped (d7244b1, Thu Nov 12). Switch off (`NBA_VALUE_SOURCE = "site"`): nothing changes on the site. The
  nightly model health shows the trial from the next run; first numbers (one complete week, ending Nov 8): swaps per add
  game site +0.10 (n=8, "+N" miss 7.73), DARKO minutes +2.32 (n=10, miss 4.56), shrunk -1.90 (n=6, miss 9.19). Not
  ready (1 week, under 20 swaps). Not dispatched.
  Tightened (5f6a437, Claude Ops: the repo is public, don't republish DARKO's data): `state/nba_darko.json` keeps our
  factor only for my two basketball rosters, the players that morning's swaps and streamers named, and the 10 best free
  agents by value per league (`keep_ids`, TOP_FA); factors to the nearest 0.05; no DARKO as-of date (snapshot v2); the
  run takes the snapshot after the basketball tabs are built. Nov 6-12 rebuilt from the cached reads: 48-52 players a
  day (was 300-470). So DARKO minutes now moves only those players in the trial and on the switch; anyone else keeps
  the site's value. Re-run first numbers (week ending Nov 8): DARKO minutes +3.06/g (n=9, miss 5.87), site and shrunk
  unchanged.
- **Area:** `shq/darko.py` (new), `shq/nba_values.py` (`minutes_z`, `shrunk_z`, `alternative`, `build(source=)`),
  `shq/config.py` (`NBA_VALUE_SOURCE`), `shq/run.py` (daily `darko.track`), `shq/nba_advice_backtest.py` (`trial`,
  `ready_sources`, `darko_source`, `shrunk_source`; `compare_sources` now scores each source's own "+N" miss),
  `shq/health.py` (section `sources`, checks `src.*`), `state/nba_darko.json` (new), `tests/test_darko.py` (new), README
- **Rank:** —
- **Added:** 2026-11-12 by a Sports HQ build session (Michael via Claude Ops: "build DARKO minutes behind a switch, and
  turn it on only if the backtest shows a gain over at least 2 weeks of data"; never republish DARKO's tables, credit
  DARKO, read lightly)
- **Design:** DARKO source = the JSON darko.app's Projections page loads (`/projections/__data.json`, the rows behind its
  "Download CSV" button), always through its Time Machine (`?asof=<CT date>`): each player's pre-game minutes forecast
  for his latest game on or before that morning. Checked first: no robots.txt (404), no terms page; the FAQ says the
  data can be downloaded. The live board (no asof) is a different number (Nov 12: 2.6 min below season averages,
  4.4 min miss on Nov 11's games vs the Time Machine's +0.7 and 3.5; it looks like it counts the chance a player sits),
  so the Time Machine keeps the live switch and the backtest on one number with no peek at the game. One read a day
  from 7am CT (the committed snapshot says whether today is done; `.cache/darko/` keeps reads 14 days, a failed one
  too: no retry), generic User-Agent, never fails a run. Committed: only our minutes factor per ESPN id (DARKO
  minutes / the minutes in his value line), 60 days, one day per line; matched by name without accents (a name two
  ESPN players share is skipped); 470 of 528 matched today. Nov 6-11 backfilled once (6 reads).
  Sources (scale and waiver level stay the site's, as the backtest replays them): `darko_minutes` z' = s(m(mean + sd s
  z) - mean)/sd per category with m clamped to 0.5-1.75 (per-minute production kept, so a bad shooter with more
  minutes hurts FG% more); `shrunk` = a season-valued player's z pulled toward his ESPN season projection's z with
  weight gp / (gp + 10) (K not tuned on the backtest). When on, the basis says "minutes from DARKO (darko.app), as of
  <date>"; DARKO's minutes are never shown.
  Trial (`trial()`): the three sources replayed with the site's rules on the same mornings (those with a DARKO factor),
  scored like the swaps backtest; complete weeks are stored in health.json and stand. Rule
  (`ready_sources`): 2+ complete weeks, 20+ of the source's swaps, and over those weeks (pooled by swaps) a higher
  swap gain per add game AND a smaller miss on its own "+N" than the site's. The note then says "Ready to switch on:
  <source>"; switching is the one config line, made by a session after Michael is told. Caveat: shrunk uses tonight's
  ESPN projection for past mornings (ESPN's in-season projection updates are not confirmed).
- **Verify:** health.json section `sources` each night; when the note says ready, tell Michael, then set the line.
  Nov 13 nightly pass: the section shows (08:55Z): "Ready to switch on: none yet"; 1 complete week; DARKO minutes
  `src.darko_gain` +2.96, `src.darko_err` −1.86 (n=9); shrunk `src.shrunk_gain` −2.0, `src.shrunk_err` +1.46 (n=6).
  The problem it may fix is queued as Q-065 (measuring).

### Q-059 · Model health: did the NBA waiver swaps and streamers pay off?
- **Status:** verified (16eb792). Nov 13 nightly pass: health.json (08:55Z) has section `swaps` with the build's numbers:
  8 swaps judged, `swap.gain` +0.10, `swap.hit` 0.5, `swap.est_err` 7.73, `swap.est_bias` −5.35; 12 streamer pairs,
  `stream.edge` +1.56, `stream.order` 0.83; all info until 20 are judged. The optimistic "+N" it found is Q-065.
- **Area:** `shq/nba_advice_backtest.py` (new), `shq/health.py` (`swaps_health`, `swaps_checks`, `swaps_notes`; section
  `swaps`, checks `swap.*`, `stream.*`), `tests/test_nba_advice_backtest.py` (new), `reviews/2026-11-12-nba-swaps-backtest.md`,
  README
- **Rank:** —
- **Added:** 2026-11-12 by a Sports HQ build session (Michael via Claude Ops: measure the swaps and streamers first; it
  gates the DARKO-minutes change, "turn it on only if the backtest shows a gain over at least 2 weeks")
- **Design:** what the site advised = the first `docs/data/lineups.json` commit at or after 8am CT each day (both
  basketball leagues' `advice.adds` swaps and `advice.games.streamers`, parsed from the shown lines) with the
  `docs/data/players.json` committed with it (names to ESPN ids, category z-scores, that morning's league z scale and
  waiver level). Each item is judged once its fantasy week is over (the advice's own span; "next week" uses the next
  span), on the radar's ESPN pool game logs, in the "+N" units: each game's z on that morning's scale, weighted by that
  morning's need as `nba_swaps.weights` did, minus the waiver level, summed over games played (a missed game adds 0).
  Swap gain = add's actual worth − drop's (dead spot 0), per game of the add; hit = add out-produced the drop; estimate
  error = shown "+N" vs actual (MAE judged, bias shown). Streamers: each vs the next one listed, per game of the
  higher-ranked. A repeat on a later morning of the same week counts once. Scored items are stored in health.json's
  section details and carried forward (ESPN keeps 20 game logs per player; a window the logs rolled past is not scored).
  Tolerances are wide (1.5 z per game, 0.2 hit rate, 4 z miss) because single games are noisy; floors: gain 0, hit 50%,
  streamer edge 0. `compare_sources()` / `compare()` replay the picks under another value source (fn(player, morning) ->
  z list) on the same history and give per-week differences; the replay of the site's own values reproduces 100% of the
  streamers and 67% of the swaps shown (it skips the radar's protected risers and today's Lineup moves).
- **Checked:** 9 fixture tests (fake lineups/players git history and game logs: 8am selection, parsing incl. dead spot,
  IR head and nested day-to-day text, dedupe, partial weeks, carry-over, rolled-off logs, the compare hook, info-until-n
  and baseline); full suite 490 OK. Real history, week ending Nov 8 (Nov 6–8 mornings): 8 swaps, +0.10 z per add game,
  add beat the drop 4 of 8 (50%), shown +4.6 vs actual −0.7 (miss 7.7, bias −5.4: adds valued +1.8/g produced −0.8/g,
  drops −2.7/g produced −0.3/g); 12 streamer pairs, edge +1.56 z per game, higher-ranked better in 10 of 12.
- **Undo:** `git revert 16eb792` and this entry (the section disappears from the next health.json; its baselines, if any
  were set, stay unused in `state/health_baselines.json`).

### Q-058 · NBA rest days and late scratches arrived late: status came only from ESPN
- **Status:** shipped (e363165, Thu Nov 12; renumbered in ded7042). Live from the next cloud run. Not dispatched.
- **Area:** `shq/nba_status.py` (new), `shq/leagues.py` (`Context.nba_gameday`, `EspnLeague._player`/`gameday`, `view`
  `status_basis`), `shq/nba_lineup.py` (`_why`, `pushed_today`, `lines`, `send`), `shq/run.py` (`injury_watch`),
  `shq/digest.py` (`_problem`, `_q_label`), `shq/nba_values.py` (`gd`), `shq/nba_swaps.py` (`status_text`),
  `docs/lib/core.js` (Starters basis), `docs/players/index.html` ("Out today" chip, "Today:" line), `requirements.txt`
  (pypdf 5.1.0), `tests/test_nba_status.py` (new), README
- **Rank:** —
- **Added:** 2026-11-12 by a Sports HQ build session (Michael: add game-day NBA status from two allowed sources)
- **Design:** two free sources on top of ESPN's injury report, both cached in `.cache` and never allowed to fail a run.
  (1) The NBA's official injury report: the season index on official.nba.com (generic user agent; the default one gets
  403), newest PDF parsed by word positions (pypdf) into date, team, player, status, reason; "NOT YET SUBMITTED" =
  unknown. Re-read at most every 10 min on game days, hourly otherwise; the PDF is downloaded only when a newer one is
  listed. (2) Sleeper's public NBA players file (no ESPN ids for NBA, so name + team): injury_status, news_updated;
  every 45 min on game days, 6h otherwise. Precedence: for today's game the official row wins when it's newer than
  ESPN's note (or ESPN has none); an older row that disagrees with ESPN's newer note on whether he plays = unconfirmed
  (Q, nothing acts); no row → Sleeper fills gaps only when newer than ESPN and worse, through `status.confirm` (a Sleeper
  Out ESPN doesn't back is unconfirmed). "Injury Management" + Out = rest: OUT for that game only. Push: a starter newly
  out is a lineup move, so it rides in the one NBA lineup push if it hasn't gone out; after it, the move shows "(new
  since today's lineup push; not pushed)" and the injury watch skips starters whose Out the official report backs. No
  new notification. Display: our status and a short reason ("Out (rest) per NBA injury report, 5:30pm"), credited in a
  basis line on league pages and the Players page; the report itself is never republished or linked.
- **Checked:** 22 fixture tests (PDF words incl. a wrapped reason and a header-less page 2, index links, Sleeper JSON,
  caching and outages, every precedence rule, the push rules); full suite OK. Live, Nov 12 8:50am CT (8:45am report, 29
  players listed, 2 of today's 8 teams not yet submitted; Sleeper 98 tagged): none of the 9 rostered players who play today is on the
  report, so both leagues' statuses are unchanged (Ball is Life: Austin Reaves stays Q from ESPN, no game today).
  Not confirmed: that official.nba.com answers GitHub's runners (if not, ESPN + Sleeper carry on).
- **Undo:** `git revert ded7042 e363165` and this entry (pypdf leaves requirements with the revert).

### Q-057 · Model health: were traded, injured and newly starting players projected right?
- **Status:** verified (a1b34f8). Nov 13 nightly pass: health.json (08:55Z) has section `moved` with week 9 as built: 132
  players (127 injury tags, 0 new teams, 6 new starting QBs), `moved.zeroed` 0, `moved.inactive` 0, `moved.mae` 3.7 vs
  `moved.others_mae` 4.1 (n=293), `moved.mae_gap` −0.4. Week 10 joins with the Tue Nov 17 run.
- **Area:** `shq/health.py` (`moved_week`, `moved_health`, `moved_checks`, `moved_notes`, `scoring_getter`; section
  `moved`, checks `moved.*`), `tests/test_moved_players.py` (new)
- **Rank:** —
- **Added:** 2026-11-12 by a Sports HQ build session (Michael, Nov 12: "how do we test that traded and injured players are
  scored right?"; Q-043's rules had fixture tests only)
- **Design:** once per completed week from week 9 (the players file's git history starts Nov 6): every QB/RB/WR/TE in
  `docs/data/players_nfl.json` (all football leagues, one row per Sleeper id; ESPN ids via Sleeper's `espn_id`, else name
  and team) as committed before the week's first kickoff who had an injury tag (Q/D/OUT/IR/PUP/SUSP) or a
  `state/ir_seen.json` record, a team other than 14 days earlier (the file then, else Sleeper's projections two weeks
  back), or (QB) a projection after his last game week projected at 0 (Sleeper's projections, byes skipped). Projection =
  what the file showed just before his own game (a Thursday Q ruled out Friday showed 0 by Sunday; using the Thursday
  copy flagged 10 false "did not play" in week 9). Actual = Sleeper's weekly stats in that league's scoring (half-PPR if
  unreadable); played = Sleeper recorded a game. Checks (latest week): projected 0 but scored 5+, projected 5+ but did not
  play (both judged vs baseline, tolerance 2), their average miss, everyone else's, and the gap (tolerance 1.5 pts);
  under 10 players = info. Up to 10 flagged players named in the notes. A week counts 5 days 6 hours after its Thursday
  kickoff; scored weeks are kept from last night's health.json (`MOVED_V` bump recomputes).
- **Checked:** 11 fixture tests (fake git copies and Sleeper stats/projections); full suite 459 OK. Real data, week 9:
  132 players in the group (127 injury tags, 0 new teams, 6 new starting QBs), 0 projected 0 who scored 5+, 0 projected
  5+ who sat, average miss 3.7 pts vs 4.1 for the other 293.
- **Undo:** `git revert a1b34f8` and this entry (the section disappears from the next health.json; its baselines stay
  unused in `state/health_baselines.json`).

### Q-056 · Picks page: see what changed between card versions through the week, with line movement charts
- **Status:** shipped (855f18a, Thu Nov 12). The section and card charts show on the live page from the next card
  build that runs this `pp.cards` (the page's HTML carries the one `<script>` tag); the line files grow from the next
  cloud stale-line scan.
- **Area:** `picks/pp/history.py` (new), `picks/pp/cards.py` (`write` rebuilds the history; one `<script>` tag in
  `render`), `picks/pp/lines.py` (`run` appends each scan), `docs/picks/changes.js` (new), `docs/picks/changes.json`,
  `picks/data/card_versions.json`, `docs/data/pick_line_history/2026-wNN.json` (new), `tests/test_pick_history.py` (new)
- **Rank:** —
- **Added:** 2026-11-12 by a Sports HQ build session (Michael, Thu 7:25am: "see quickly and visually ... what has changed
  between iterations throughout the week ... line movements over time and public money information")
- **Design:** (1) **What changed this week** (section above "Pool lines vs market now", jump link under the alerts):
  every version of `picks/data/cards.json` in git (drafts, redrafts, finals, refresh, backup cards; identical rebuilds
  folded; restores marked) plus the uncommitted build, grouped by the card's "Week of" dates, last 4 weeks (week picker).
  Pool tabs (BTO, CFP, Yahoo, Survivor), one at a time: a timeline of versions, the change lines ("Kansas → West Virginia",
  "line -7.5 → -6.5", "cover 58% → 54%", wager, added/dropped, tiebreakers), and per game a small table (versions side by
  side: pick, line, market, cover/win %, wager) with changed cells in red. Win/cover moves under 3 points (Yahoo) or
  2 (BTO/CFP) don't count as changes; Yahoo shows only changed games until "Show all". A "Public %" row appears when cells
  carry a `pub` value (left for the public-betting plan). (2) **Line charts:** market spread (blue, DraftKings via ESPN)
  and pool line (orange dashed), from the picked team's side, step lines per scan, opening line as a hollow dot, D/F/R
  ticks when each card posted, tap for the value at that time; a sparkline under each BTO/CFP pick (Yahoo only when the
  market moved). Data: `pp.lines` (run.yml, Wed-Sat every 2h, 30 min Sat 6-11am) appends one point per game when its line
  changes, plus Yahoo games' market and ESPN openers; seeded from the 52 committed `pick_lines.json` snapshots (week 9 from
  Sat Oct 31, weeks 10-11 from Wednesday 12:45am). One JSON line per file so a data-commit conflict keeps one side whole.
  The cloud backup card (shallow checkout) adds its version via `card_versions.json`. Inline SVG, light and dark.
- **Checked:** 13 fixture tests (version diffs, week grouping, shallow rebuild, series building, the `pp.lines` hook);
  full suite passes. Browser at 375px and desktop, light and dark: no console errors, no sideways scroll.
- **Undo:** `git revert` the commit (removes the section, the charts and the hooks; the data files go with it).

### Q-055 · Picks backup card can't build without a CFBD key, and its failure push doesn't say why
- **Status:** shipped (39dcb9e, Thu Nov 12). Not yet seen in a real backup run (next slot: Thu 8pm BTO final, only if the
  laptop misses it). The workflow was not dispatched (it would overwrite the researched card).
  Nov 13 nightly pass: no `picks-backup.yml` run since 39dcb9e (the last, Thu 5:51am CT, failed before it shipped), so
  still unproven; stays shipped. `CFBD_API_KEY` is still not a secret (Q-019).
- **Area:** `picks/pp/http.py`, `picks/pp/market.py`, `picks/pp/model.py`, `picks/pp/weather.py`, `picks/pp/cards.py`,
  `picks/pp/backup.py` (new), `.github/workflows/picks-backup.yml`, `tests/test_picks_backup.py` (new)
- **Rank:** —
- **Added:** 2026-11-12 (run 43212798455: the Wed 9pm draft backup ran 8h late and failed on
  `RuntimeError: CFBD /lines not cached and no key/budget`; the `CFBD_API_KEY` secret is empty and this week's /lines
  call is gitignored, so the backup could never build a card)
- **Design:** (1) `pp.http.cfbd`: when CFBD can't be called (no key, monthly budget used up, HTTP/network error) the saved
  copy of that call is used at any age; nothing saved raises `CFBDUnavailable` with the reason in plain words.
  (2) `pp.market.lines(year, week)`: this week's saved CFBD lines at any age (card: "used saved CFBD lines as of <time>";
  "save time unknown" in Actions, whose checkout resets file times); else the saved season-wide CFBD /lines for the week,
  with ESPN's public college scoreboard (`groups=80&limit=300`, `competitions[0].odds[0]`) on top, in `consensus()` shape,
  matched by CFBD game id or `pp.names.norm` (as `pp.lines.find`), flipped when ESPN lists home/away the other way;
  nothing anywhere raises `LinesUnavailable` (plain words). The card's Model check names the source. (3) Other CFBD calls
  on the card path: `/games` and game stats use saved copies (tracked in git); `/teams/fbs` falls back to the schedule's
  FBS teams, `/ratings/sp` to a level prior, `/player/returning` to the usual 60%, `/venues` to no weather; `/talent`,
  season stats and current SP+ were already optional. NFL lines (BTO NFL games) never used CFBD: ESPN, then the slate's
  researched line. (4) Pushes: failure says "No picks card reached the site for the <slot> slot, and the backup couldn't
  build one: <reason>." (reason from the build log or the failed step); success text unchanged. A scheduled run whose slot
  already has the laptop's card (fresh=1) sends nothing, and before pushing a backup it re-checks origin/main and stands
  down if the laptop's card landed meanwhile.
- **Checked:** the backup build run locally the way Actions runs it (no key, only the git-tracked CFBD cache): card built
  for week 11 with "used older saved CFBD lines (save time unknown) for 7 games and ESPN's scoreboard for 61 games"
  (local outputs reverted, nothing posted). 18 new fixture tests (no network).
- **Undo:** `git revert 39dcb9e` (and this entry).

### Q-054 · A place to ask about a specific move, for every team (Try a move + Ask Claude)
- **Status:** shipped (5fe47f8, Wed Nov 11 ~9:10am CT). Ask Claude is live: Michael added the `CLAUDE_CODE_OAUTH_TOKEN`
  secret Thu Nov 12 ~7:40pm CT, and his Montgomery question (issue #4) got a real, sourced answer at 7:50pm. Same evening:
  the answer is recorded onto the newest asks.json (a re-run had hit a merge conflict) and a re-ask button (Run workflow
  with an issue number) was added. Try a move needs nothing.
- **Area:** `docs/lib/move.js` (new), `docs/lib/core.js` (box on each league page), `docs/move/` (new page), `docs/index.html`
  (bar under the totals), `warroom/model.js` (`tryMove`, `playerList`), `warroom/app.js` + template, `warroom/build.py`
  (publishes `data.json` + `model.js`; `--repage`), `warroom/trymove.js`, `shq/asks.py`, `.github/workflows/ask.yml`,
  `ops/tasks/ask-claude.md`, `shq/nfl_players.py` (`dynasty` flag)
- **Rank:** —
- **Added:** 2026-11-11 by the Sports HQ build session (Michael's request)
- **Evidence:** Michael, Wed Nov 11: "Where can I have a place where I can ask questions about particular moves? Is it possible
  to have a space in the sports HQ for each team to do this? ... should I put in a claim for KC Concepcion and drop Tre Tucker?
  Should I consider adding Caleb Williams this week while he is unowned and not wanted by the rest of the league?"
- **Design:** (1) **Try a move**, no AI, instant: search any player in the league's data, pick a drop (or let it pick the
  cheapest), up to two moves. Guillotine = War Room v2's own simulation (`tryMove`: win odds, expected weeks alive, this
  week's cut risk, lineup points per week, byes, injury, claim price + win chance when on waivers priced exactly like the
  bids table, "Better drop" hint). Verdict: win odds ±0.3 points decide; inside that noise, the next two weeks' lineup points,
  then the season's (a move that gains nothing and loses points is "Not worth it"). Other football = best lineup in the
  league's own slots this week and next 4 (K/DEF this week only; a K/DEF is never auto-dropped for a skill player),
  ±3 points decide, else depth (rest-of-season per game ±2); dynasty: losing 1,000+ FantasyCalc value turns "worth it" into
  a coin flip, gaining 1,000+ turns a coin flip into "worth it". Basketball = the Players page's trade-check math. Shown on
  every league page (lazy-loaded, state kept through the 5-minute refresh), on `/move/` (league chips), in War Room v2
  (above the bids table), a bar under the home page's totals and the ▦ menu. (2) **Ask Claude**: per-league box opens a
  pre-filled GitHub issue (label `ask`; works where claude.ai is blocked, like Feedback); `ask.yml` runs only for the
  owner's issues, Claude (Opus, claude-code-action) may only read, search the web, run `node warroom/trymove.js` and write
  `.ask/answer.md`; the workflow records it in `docs/data/asks.json` (newest 20 per league), comments and closes the issue.
  Rules in `ops/tasks/ask-claude.md`: verdict first, Sports HQ numbers + War Room model, news under 48h cited with date,
  Michael's guillotine rules. Folded nowhere else: Claude Ops was asked first whether to route through the Queue's
  Go-button runner (it can't be fired from a public site without claude.ai); no reply within 30 minutes, so Sports HQ
  owns it (one answerer per sports question, no schedule).
- **Checked:** this morning's data: Concepcion for Tucker −0.2 points of win odds ("Not worth it": no gain, −2 lineup points
  over the season; his bye is week 11); Caleb Williams for Goedert +0.7 ("Worth it"; "Better drop: Woody Marks", +1.0);
  Jacobs for Marks + Caleb for Goedert +3.4 (+3.7 in this morning's run; simulation noise). Phone 375px and desktop, light
  and dark, no console errors. Node tests emulated in the browser (13/13); full suite 417 OK locally.
- **Guardrails (Claude Ops, Nov 11 ~9:30am):** Ops chose this route over the Go-button runner (that runner has Michael's
  Gmail/Drive/Calendar; a public issue must never reach it). The job runs only for an issue opened by mbryan20 with
  author_association OWNER and the `ask` label (no title fallback, no comments/edits), permissions contents + issues only;
  the prompt answers private topics (job search, investments, health, family) with "Not here: this page is public".
- **Undo:** `git revert 5fe47f8` (and this entry, and the guardrail commit); delete the `ask` label and the secret if added.

### Q-053 · War Room v2 claims two players for one spot, and its plan isn't on the page or linked to the guide
- **Status:** shipped (c3bf006, landed Wed Nov 11 ~8:20am CT; planned for Tue 8pm, delayed because the build session stopped at ~7:30pm)
- **Area:** War Room v2 (`warroom/model.js` `decideAll`, `gainsOnTop`; `warroom/app.js` `planHtml`)
- **Rank:** —
- **Added:** 2026-11-10 by the Sports HQ build session
- **Evidence:** Nov 10 evening, the new model claimed both Harold Fannin and T.J. Hockenson at $0 for Goedert's bye week,
  dropping Breece Hall for Hockenson, with Strange and Freiermuth also free adds at TE: each claim was valued as if it were
  the only one. Michael (7pm): "where's my guillotine breakdown and guide? ... there should be a direct link in the sports
  HQ - no exceptions"; the Google Doc "Guillotine bid strategy (v2)" was not linked anywhere on the site.
- **Design:** (1) claims are settled best first; a later claim at the same position as earlier kept claims is re-valued as
  (chance none of those wins) x its own gain + (chance one wins) x what it adds on top of them (`gainsOnTop`, a simulation
  with both added), then re-priced; if it is no longer worth a bid it becomes Skip, "adds little if your X claim wins (57%)".
  Other positions are unchanged. (2) The War Room's top box now opens with "Your moves before waivers run": every claim
  (bid, win chance, drop), the best free add per position (two at most, with a warning when its drop is a claim's drop), the
  total vs what you can spend, how to place a claim in Sleeper, and a link to the written guide (the Doc).
- **Test:** `BidRules.test_second_claim_at_a_position_counts_what_it_adds_on_top` (Node, CI). Real Nov 10 data: Hockenson
  claim -> Skip, Breece Hall kept; Fannin, Barkley and Warren claims unchanged.
- **Decision:** Michael, Nov 10 7pm (quoted above) and 4:30pm: "I expect improvements to the site and the model."

### Q-041 · War Room v2 drops a usable RB to add a second DEF
- **Status:** shipped (c3bf006, landed Wed Nov 11 ~8:20am CT; planned for Tue 8pm, delayed because the build session stopped at ~7:30pm)
- **Area:** War Room v2 (`warroom/model.js` `bestDrop`, `decideAll`)
- **Rank:** —
- **Added:** 2026-11-10 by the Sports HQ build session (from Claude Ops' review of the Nov 10 bids.json)
- **Evidence:** bids.json `f53bf00`: MIN DEF "Bid $1" (77%), drop Breece Hall (RB, 8.1 projected, 11.9 season average).
  I already start CIN DEF (6.6 projected); MIN DEF projects 6.1, and BAL DEF (8.5) and GB DEF (8.2) are free adds in the
  same file. `bestDrop` picks the drop that costs the least projected starting lineup over the coming weeks, so a bench RB
  counts as nearly free (no value for injury cover), and each row is valued alone, so it can pay for one DEF while a
  better one is free.
- **Expected impact:** no starting-calibre RB or WR dropped for a backup DEF or K; when a better DEF is free, the paid DEF
  claim is skipped.
- **Effort:** S-M (protect RB/WR above a projection floor from K/DEF swaps; compare paid claims with free adds at the same
  position)
- **Risk:** Low
- **Measure:** — (one-off: no claim whose add is K/DEF and whose drop is an RB/WR projected above about 8 points)
- **Design:** `bestDrop`: a K/DEF add skips RB/WR/TE drops worth 8+ (season average or the next 4 weeks' projection); after pricing, a paid K/DEF claim is Skip when a same-position free agent is Add free with at least its season gain.
- **Decision:** approved 2026-11-10 (Michael, 9:15am via Claude Ops: "Get to work ... Tired of delays.")

### Q-040 · An injured or IR player with no projection still gets "Add free"
- **Status:** shipped (c3bf006, landed Wed Nov 11 ~8:20am CT; planned for Tue 8pm, delayed because the build session stopped at ~7:30pm)
- **Area:** War Room v2 (`warroom/model.js` `decideAll`, the free-agent branch; `proj`)
- **Rank:** —
- **Added:** 2026-11-10 by the Sports HQ build session (from Claude Ops' review of the Nov 10 bids.json)
- **Evidence:** bids.json `539613e` and `f53bf00`: Lamar Jackson (QB, injury "Out", `ir` true, `proj_next_week` 0) is
  "Add free", dropping Woody Marks (8.2 projected). Free agents get "Add free" whenever their rest-of-season win odds clear
  `MIN_WIN`, with no check on whether he can play soon or whether the drop is worth more now. Not confirmed: how many weeks
  Sleeper projects him out.
- **Expected impact:** no free add that costs a usable player for someone who can't play; an IR stash only when an IR slot is
  open or the gain is large and labelled "stash".
- **Effort:** S
- **Risk:** Low
- **Measure:** — (one-off: no "Add free" row with injury Out/IR and `proj_next_week` 0 unless its call says stash)
- **Design:** `outNow(s)`: injury Out or IR, projected 0 this week, not on a bye -> Skip with a why, for free agents and freed players.
- **Decision:** approved 2026-11-10 (Michael, 9:15am via Claude Ops: "Get to work ... Tired of delays.")

### Q-039 · Stated win chances don't match the same row's likely rival bids
- **Status:** shipped (c3bf006, landed Wed Nov 11 ~8:20am CT; planned for Tue 8pm, delayed because the build session stopped at ~7:30pm)
- **Area:** War Room v2 (`warroom/model.js` `winChance`, `threats` (the `likely_rival_bids` list); `warroom/build.py` `ladder`)
- **Rank:** —
- **Added:** 2026-11-10 by the Sports HQ build session (from Claude Ops' review of the Nov 10 bids.json)
- **Evidence:** bids.json `f53bf00`: Jaylen Warren 21% at $2 while the row lists rivals at $18, $13 and $11; Barkley 57% at
  $0 with three rivals at $4 each. The two numbers come from different places: `likely_rival_bids` is the raw guess per
  rival, while `winChance` uses only the ladder (how past winning bids compared with the raw estimate), which is well
  calibrated league-wide (`wr.ladder_cov50` about 0.55, Q-003). So the rival list may be what's too high, not the chance.
  Also, at $0 `winChance` counts every past $0 winning bid as a win for me, but a $0 tie goes by waiver order.
  Not confirmed: which number is wrong; the Wed Nov 11 waiver run is the first test.
- **Expected impact:** one believable number per row; the bid check (and the Nov 15 chain addendum, which calls a >50% chance
  below every rival bid "not believable") stops having to second-guess the model.
- **Effort:** M (show calibrated rival bids, or scale the rival list by the ladder; treat $0 ties by waiver order)
- **Risk:** Med (changes every stated win chance)
- **Measure:** `rec.win_brier`, `wr.ladder_cov50` (by estimate size), share of rows where the stated chance is above 50% while
  the bid is below every listed rival bid (should be 0)
- **Design:** `rivalBids(r)` scales each rival guess by priceFor(.5)/estimate (`raw` kept); the page and bids.json use it. $0 ties left as they are: the ladder counts unclaimed players as $0, so most $0 cases had no rival claim at all.
- **Decision:** approved 2026-11-10 (Michael, 9:15am via Claude Ops: "Get to work ... Tired of delays.")

### Q-038 · War Room v2 never credits a $0 bid with its payoff, so it recommends $1 that buys nothing
- **Status:** shipped (c3bf006, landed Wed Nov 11 ~8:20am CT; planned for Tue 8pm, delayed because the build session stopped at ~7:30pm)
- **Area:** War Room v2 (`warroom/model.js` `decideAll`, the line `let best = { b: 0, ev: 0, p: winChance(0, r.est) }`)
- **Rank:** —
- **Added:** 2026-11-10 by the Sports HQ build session (from Claude Ops' review of the Nov 10 bids.json)
- **Evidence:** bids.json `f53bf00` (Tue Nov 10 7:37am CT): Saquon Barkley "Bid $1", `win_chance` 0.572, and `win_curve`
  gives 0.57 at both $0 and $1, so the dollar buys nothing (he is on bye in week 10; value $3). Cause: the search starts
  the $0 option with `ev: 0` instead of `winChance(0) x value`, so any bid of $1+ with a positive payoff beats it. For
  Barkley $0 is worth 0.57 x $3 = $1.71 against $1.14 at $1 (`bid_options` avg_payoff 1.1). MIN DEF has the same pattern
  ($1 at 0.77 vs $0 at 0.57; there the $1 is worth it).
- **Expected impact:** no wasted dollars on claims a $0 bid wins as often; with $5 spendable, $1 is 20% of the budget.
- **Effort:** S (one line, plus a test that a flat curve between $0 and $1 gives a $0 call)
- **Risk:** Low (also needs a call name for a $0 waiver claim, e.g. "Claim at $0"; today $0 means "Add free" or nothing)
- **Measure:** — (one-off: no row whose recommended bid has the same `win_curve` value as $0)
- **Design:** `decideAll` scores $0 at winChance(0) x value; a $0 pick is call Bid / Coin flip with bid 0 (needs a drop, counts in the budget loop, listed in `bid_options`); `shq/health.py` scores a $0 claim as a win when no rival claimed him.
- **Decision:** approved 2026-11-10 (Michael, 9:15am via Claude Ops: "Get to work ... Tired of delays.")

### Q-050 · Pass-3 review: Guillotine fix and adds contradicted War Room v2; wrong news; weak bench fill-in; small text fixes
- **Status:** verified (16f5558)
- **Area:** `shq/digest.py` (`v2_calls`, `fix_pool`, `_v2_room`, `_room(keep=)`), `shq/advice.py` (`v2_adds`),
  `shq/guillotine.py` (`v2_rows(teams=)`, `live_teams`, `waiting` in the analysis), `shq/run.py` (injury watch uses
  `fix_pool`; ESPN news by name), `shq/swap.py` (`WEAK_FILL`, `fa_over_bench`, `q_tag`), `shq/espn.py` (`pick_news`,
  feed read 5 deep), `shq/trades.py` (Surplus text), `shq/wrapup_render.py` (Next week "As of"), `picks/pp/cards.py`
  (old-card banner), `docs/index.html`, `docs/lib/core.js` (Weekly), tests in `tests/test_digest.py`
  (`PassThreeFixes`), `tests/test_guillotine.py`, `tests/test_espn_news_cache.py` (`OwnNews`)
- **Rank:** —
- **Added:** 2026-11-10 by a Sports HQ build session (pass-3 review, Tue Nov 10 ~6:20pm CT)
- **Evidence:** lineups.json / digest.json Tue Nov 10 6:27pm CT. (1) Guillotine fix "add Harold Fannin Jr. ... drop
  Khalil Shakir ... and start him" for Goedert's bye, while `docs/war-room-v2/bids.json` had Fannin as a $1 waiver claim
  (drop Woody Marks; Shakir is v2's drop for the Barkley claim) and Pat Freiermuth as a free add; the adds said "Jaylen
  Warren for Woody Marks" and "Jordan Love for Braelon Allen" while v2 said Warren for Braelon Allen, Love for Woody
  Marks. (2) bids.json listed "Kirk Cousins, LV" after his trade to MIN. (3) 3-Ball FB "start Kenyon Sadiq (4.0 proj)"
  while Freiermuth (8.2) was a free agent (gap 4.2, under FA_EDGE 5). (4) "Fantasy buzz: Malik Willis placed on IR ..."
  cited for Rhamondre Stevenson and Garrett Wilson (`player_news` took the feed's first item, a roundup). (5) "add Drew
  Lock (Q) (SEA, 15.7 proj)". (6) Stempak "Surplus: Ollie Gordon II, 12.3/gm on your bench" while he starts. (7) Today
  tile showed the 8:02a build time after later refreshes; Weekly "Tuesday's plan had:" inline; wrap-up Next week had no
  as-of; the old picks card kept its "next lock" lines and a 2.85:1 grey chip in dark mode.
  Nov 11 nightly pass (verified, lineups.json 06:50Z against bids.json `d8b4c87`, the v2 build it read): the
  Guillotine fix names Pat Freiermuth, whom v2 calls Add free (not a claim), with v2's drop (Woody Marks); none of
  v2's four claims (Jaylen Warren, Harold Fannin, Saquon Barkley, Spencer Shrader) appears in any fix; all 10 fix
  citations across the 8 leagues quote the player's own note (no roundups); Domo's line reads "add Drew Lock (SEA, Q,
  15.7 proj)".
- **Expected impact:** (1) With v2 current, a guillotine fix names only a player you can add now (no pending claim),
  with v2's drop when v2 lists him, and never drops a player v2 uses as a recommended claim's drop; the league page's
  (and Weekly's) adds are v2's own calls and drops, in v2's order, Priced out skipped. Dashboard-model fallback unchanged.
  (2) v2 rows take SHQ's live team by Sleeper id. (3) A bench fill-in under 5 gives way to a free agent projecting at
  least double. (4) A citation is the player's own note (Rotowire first, else a headline/short story naming him), else
  none. (5) "add Drew Lock (SEA, Q, 15.7 proj)". (6) "beyond your rest-of-season starters". (7) Today tile shows the
  last refresh; Weekly "This morning's plan (replaced by the lines above):" as a list; wrap-up "As of <build>. League
  pages have current advice." (week 9 HTML re-rendered from its saved JSON; PDF fixed forward); the old card hides its
  lock lines and the chip is #666 under white (5.7:1).
- **Effort:** S
- **Risk:** Low (advice text only; nothing is ever added, dropped or bid)
- **Measure:** — (one-off: no guillotine fix names a player on v2's list as a claim; no roundup headline as a citation)
- **Design:** as above. War Room v2 itself (`warroom/`, bids.json) untouched.
- **Decision:** bug fixes requested by Michael via Claude Ops (pass-3 review), Nov 10

### Q-045 · NBA radar health warnings came mostly from the metric; fix the backtest, then two small model fixes
- **Status:** verified (74ba172)
- **Area:** `shq/radar_backtest.py` (`run`, `summary`, `report`, `inputs`), `shq/health.py` (`judge`, `MIN_N`, `radar_health`,
  new info check `radar.held_all`), `shq/radar.py` (`role`, `rising`, `may_fade`, `rank_key`, `block`, `riser_item`),
  `state/health_baselines.json` (`radar.held`, `radar.edge` re-set), `reviews/2026-11-10-nba-radar-backtest.md`
- **Rank:** —
- **Added:** 2026-11-10 by a Sports HQ build session (from Claude Ops' diagnosis of the Q-036 warnings)
- **Evidence:** health.json Nov 10: `radar.held` 0.71 (drift) and `radar.edge` −2.96 (weak), both against baselines set Nov 3
  on n=5; the radar code hadn't changed since. The metric had three faults: (1) the "old suggestion" it compared with was
  ranked by today's % rostered, so later breakouts leaked into it; (2) "held" used every game after the flag (DNPs
  dropped) and counted each player-morning (178 for 48 players); (3) it scored every flag, while the site shows 4 a
  morning. Re-scored on the same data (logs through Nov 9, last 14 mornings with games, each free agent once at his first
  flag, his team's next 3 games, a missed game = 0 min, old suggestion by that morning's `state/nba_owned.json` reading):
  every flag held 27 of 42 (0.64), the 4 shown a morning 7 of 11 (0.64), edge −0.29 z per game (n=29, Nov 4-6 mornings).
  Model fixes tried on that backtest (before → after): (6) a "riser" who played under half his team's earlier games is
  back from an absence, not a riser: removes Marcus Smart, Oso Ighodaro, Caleb Martin, Kobe Brown (−7 to −11 z a game;
  three "held" only because their baseline was the games they sat): every flag 27/42 → 24/38, edge −0.29 → +0.34 (n=25),
  value −4.24 → −3.86. Shipped. (5) rank flags caused by an injured key teammate first, and label a jump with no cause
  and under 4 straight games "may fade" (those held 9 of 16, the rest 18 of 26): shown 7/11 → 7/10 (0.64 → 0.70), shown
  value −3.63 → −2.75. Shipped. (7) usage-only flags need 24+ recent minutes or a teammate's absence: removed 4 flags
  (2 held), edge −0.29 → −0.43, with 6: held 0.62 and edge +0.23, both worse than 6 alone. Not shipped. A
  "may fade last" order changed nothing in this sample, so may-fade is a label only.
  Not confirmed: the replay stands in "on ESPN's injury report" with "missed all 3 of his recent games" (old reports
  aren't kept), and ranks by fit over all 3-Ball categories without games left. Samples are small (10 shown, 25 for edge).
  Nov 11 nightly pass (verified, health run 08:55Z): the radar section shows no warnings. `radar.edge` +0.43 z per
  game (n=30; +0.34 on n=25 at the re-set baseline, so the 5 flags scored since are out of sample and kept it
  positive), ok; `radar.held` 0.70 (n=10, no new shown flags scored yet), ok; `radar.held_all` 0.63 (n=41, was 38).
- **Expected impact:** the radar checks stop warning about a measuring error and track what the site shows; slightly
  fewer, better-ordered rising lines on both basketball tabs (no players just back from an absence; injury-driven jumps
  on top; unexplained short jumps say "may fade").
- **Effort:** S-M
- **Risk:** Low (ideas and at most one push a day per league; push rules unchanged)
- **Measure:** `radar.held` (shown, baseline 0.70, n=10, MIN_N 10), `radar.edge` (every flag, baseline +0.34, n=25, MIN_N 20,
  floor 0), `radar.held_all` (info, 0.63, n=38). `judge` now re-sets any stored baseline with n under the check's MIN_N.
- **Design:** as above. The window is the last 14 mornings with games (a period with no NBA games, e.g. Nov 3, repeats
  the morning before). MIN_N for the shown check is 10, not 20: the site shows ~10 different free agents per 14 mornings,
  so 20 would leave it waiting for good. Edge is judged on every flag (n=25); the shown-only edge (+2.22 on n=4) is in the
  notes. Q-036's value gate is not built; re-judge it on the new metric. Undo: `git revert` the commit (restores the old
  `state/health_baselines.json` radar rows too).
- **Decision:** built 2026-11-10 on Claude Ops' build request (the session that ran the diagnosis)

### Q-044 · The Guillotine league page said every TE was "priced out" while War Room v2 said free add or $1
- **Status:** verified (aac5193)
- **Area:** `shq/guillotine.py` (`load_v2`, `v2_current`, `v2_rows`, `on_waivers`, `RESERVE` 10 → 5), `docs/lib/core.js`
  (`bidText`, bid section, home tile and inbox lines), `tests/test_guillotine.py` (`WarRoomV2`)
- **Rank:** —
- **Added:** 2026-11-10 by a Sports HQ build session (contradiction reported via Claude Ops)
- **Evidence:** lineups.json, Tue Nov 10 2026: every TE (Freiermuth, Fannin, Strange, Hockenson, Higbee) "priced out:
  rivals may go $4, worth $0 to you", shown on the tile/inbox as "Bid: Pat Freiermuth … priced out"; bids.json the same
  day: Freiermuth and Brenton Strange "Add free", Harold Fannin "Bid $1". Cause: `RESERVE = 10` (all of Michael's $10, so
  `my_max` was always $0) against v2's `reserve: 5`, and the model priced plain free agents as waiver bids.
  Nov 11 nightly pass (verified, lineups.json 06:50Z against bids.json `d8b4c87`): the Guillotine page's fix (Pat
  Freiermuth, add free, drop Woody Marks) and its three adds (Jaylen Warren coin flip $2, drop Braelon Allen; Kirk
  Cousins and Jordan Love add free, drop Woody Marks) match v2's call, bid and drop for each player; no "worth $0"
  line anywhere in lineups.json.
- **Expected impact:** one set of bid calls everywhere: the league page, home tile and inbox show War Room v2's call, bid,
  drop, why and win chance (link to /war-room-v2/) whenever bids.json is for this week and its waiver run hasn't passed.
  The old model is only the fallback: v2's reserve (from bids.json, else 5), plain free agents are "Add free" (only a
  fresh cut's players, before their Wednesday run, need a claim), and a priced-out line says "over your reserve" instead
  of "worth $0". A $0 Bid reads "Claim at $0". Priced-out rows stay on the league page only; with v2 current the generic
  guillotine add ideas stay off the inbox.
- **Effort:** S
- **Risk:** Low (display and fallback only; War Room v2 untouched)
- **Measure:** — (one-off: no Guillotine bid line in lineups.json contradicts bids.json's call for the same player).
  Note for `shq/health.py`: from this week the dashboard's `bids` mirror v2 (`bid_source` says which); the model's own
  rows are kept under `advice.guillotine.model` if the dashboard-vs-v2 comparison should keep scoring them.
- **Design:** `analyze()` reads `docs/war-room-v2/bids.json`; current = same `week` and `now` ≤ `next_waiver_run` + 1h.
  Rows keep v2's order, drop Skips, and keep `call` (lowercase), `bid` (= `price`), `drop`, `why`, `win_chance`,
  `your_max` (as `max`). A malformed file falls back. Free agent vs waivers in the fallback follows v2's `freed_status`
  (players in a `chopped` transaction, until a waiver run after it or an hour past that Wednesday's run).
- **Decision:** bug fix requested by Michael via Claude Ops, Nov 10

### Q-042 · A lineup fix says "start" a bench player projected 0 while a free agent projects 15+
- **Status:** verified (e508112; follow-ups 62b64be, 116fe5f: a Questionable free agent 3+ better than the best healthy one is named, marked "(Q)")
- **Area:** `shq/digest.py` (`_fix`, `_room`: Today digest, league-tab fixes, digest push), `shq/run.py` (`injury_watch`
  pushes), `shq/swap.py` (`slot_fa`, `fa_over_bench`, `MIN_FILL` 1.0, `FA_EDGE` 5.0), `shq/advice.py` (values loaded before
  the fixes so a fix can name the waivers drop)
- **Rank:** —
- **Added:** 2026-11-10 by a Sports HQ build session (bug on the Domo Arigato league card, reported via Claude Ops)
- **Evidence:** lineups.json, Tue Nov 10 4:37pm CT: Domo Arigato fix "Caleb Williams (QB) on BYE → start Carson Wentz", with
  no projection shown; Wentz projected 0 this week and the next 4 (a backup after Cousins' trade to MIN), while the same
  card's adds named Drew Lock (SEA, 15.7 this week). `_fix` took any playable bench player whatever his projection and
  printed the projection only when above 0; the injury watch had the same "any playable bench player" rule.
  Nov 11 nightly pass (verified, lineups.json 06:50Z): Domo Arigato's fix reads "Caleb Williams (QB) on BYE → add Drew
  Lock (SEA, Q, 15.7 proj) into your open roster spot and start him (Carson Wentz projects 0)"; no football fix in the
  6 leagues says start a 0-point player (the bench starts shown project 9.8 and 12.8; 3-Ball FB's fallback Kenyon
  Sadiq 4.0 sits behind a free-agent add).
- **Expected impact:** a football fix never tells Michael to start a 0-point player when a usable free agent exists: it
  says "add <FA> (proj) into your open roster spot / drop <X> and start him", keeps the bench option as a fallback only
  above 0, and always shows the projection. Superflex/OP slots look at every eligible position (QBs included); a QB slot
  only at QBs. NBA category leagues unchanged. Suggestions only: nothing is ever added or dropped.
- **Effort:** S
- **Risk:** Low (text only, plus the injury watch no longer swaps in a sub-1-point player when a free agent is available)
- **Measure:** — (one-off: no urgent fix line "start <name> (0 proj)" while a free agent projected 1+ fits that slot)
- **Design:** a bench fill-in under 1 point, or one a playable, slot-eligible free agent beats by 5+ points, gives way to
  "add <FA> and start him"; the room comes from an open roster spot, else the drop `shq/waivers.py` picks for that free
  agent (needs FantasyCalc values), else "needs a roster spot". Tests: `tests/test_digest.py` `FreeAgentFix`.
- **Decision:** bug fix requested by Michael via Claude Ops, Nov 10

### Q-035 · F1: no player list for the football leagues either
- **Status:** verified (ea3c058)
- **Area:** `shq/nfl_players.py` (new), `shq/advice.py` (`football_players`), `shq/run.py` (writes `docs/data/players_nfl.json`),
  `shq/espn_fantasy.py` (public football leagues read 50 free agents, was 12), `docs/players/index.html` (football view),
  `docs/lib/core.js` (Players button on football league pages)
- **Rank:** —
- **Added:** 2026-11-05 from the claude-audit proposal (item F1)
- **Evidence:** football rankings by position still came from FantasyPros; HQ had only waiver adds and trade ideas.
  Verified 2026-11-06 (nightly pass, `docs/data/players_nfl.json` of 09:17Z): all 6 football leagues, each player with
  `ros_rk` and `proj_rk`: Domo Arigato 509 players, Guillotine 301, 3-Ball FB 278, Bro-vid19 250, Stempak 195, Kosmonauts 97
  (marked partial, as designed).
- **Expected impact:** rest-of-season and weekly ranks by position for every football league without leaving HQ.
- **Effort:** M
- **Risk:** Low
- **Measure:** — (one-off)
- **Design:** per league, every rostered player (mine, each other team) plus the best FA_KEEP (150) free agents. ROS = Sleeper's
  projections for the next 4 weeks scored with the league's settings, per game played (`values.ros_ppg`, the same numbers
  the waiver adds and trade finder use; QB/RB/WR/TE). This week = the league's own projection (ESPN for ESPN leagues,
  Sleeper for Sleeper leagues and Kosmonauts), as on the lineup tab. Ranks are by position among those players; K/DEF rank
  on this week only. FantasyCalc dynasty or redraft value and the next 4 weeks are shown too. Choices: a separate data
  file (`players_nfl.json`, ~350 KB before Pages' gzip) so the basketball view stays light; the same page with football
  tabs after the basketball ones and football-specific columns (no category filters or trade tray; football trades
  already have the trade finder); Kosmonauts is marked partial (other rosters need the Yahoo API); 3-Ball FB's public
  read now asks ESPN for 50 free agents like the laptop snapshot, so its free-agent ranks aren't 12 players deep.
  Also fixed while building this: the NBA row label had been stored as "val", which football rows use for FantasyCalc
  (football league pages' roster rows broke for about an hour on Nov 5); it is "cv" now (commit 5821d51).
- **Decision:** approved 2026-11-05 (Michael, via Claude Ops)

### Q-034 · B6: no way to check an NBA trade in category terms
- **Status:** verified (90dd05c)
- **Area:** `shq/nba_trade.py` (new), `shq/advice.py` (`player_values` adds the trade fields), `docs/players/index.html` ("⇄ Trade
  check" mode and tray), `docs/data/players.json` (`above`, `dyn`, `trade`)
- **Rank:** —
- **Added:** 2026-11-05 from the claude-audit proposal (item B6)
- **Evidence:** ROADMAP: "NBA trade values … not covered: no free value API"; trades were judged by hand or on FantasyPros.
  Verified 2026-11-06 (nightly pass, `players.json` of 09:17Z): both leagues carry the `trade` block and every player has
  `above` (value over waiver level); 3-Ball players also carry `dyn` (dynasty value with age). Not checked: the tray on a
  phone screen.
- **Expected impact:** pick players, get a verdict in each league's own categories, with dynasty age built in for 3-Ball.
- **Effort:** M
- **Risk:** Low (ideas only; the age curve is a rule of thumb and says so)
- **Measure:** — (one-off)
- **Design:** each player's value per game above a waiver-level player, floored at 0 (someone below that level would be dropped
  for a waiver player, so an n-for-1 is judged fairly; a player with no NBA team counts 0). Fit = that gain plus (weight − 1) ×
  the per-category change, weights from where my top 10 rank among the teams' top 10 by category (bottom third 1.5, top third
  0.5, else 1, rescaled to average 1). 3-Ball (dynasty): value above waiver level × an age multiplier (1.5 at 20, 1.3 at 22,
  1.1 at 24, 1.0 at 25-28, then 0.9, 0.8 … 0.4 at 34+) plus 0.6 per year under 23, and the verdict uses it; ages from ESPN's
  team rosters (`shq/nba_ages.py`). Verdict: accept / decline, "coin flip" within 0.5. Choices: built into the Players page
  (tap + on any rostered player, a tray at the bottom) rather than a separate page, so the filters help find targets; the
  JavaScript verdict mirrors `nba_trade.trade()`, which carries the tests (live check Nov 5: SGA for Wembanyama in 3-Ball,
  both gave +11.7 dynasty, +7.3 now, +6.9 fit). The age curve isn't fitted to data; the tray says so.
- **Decision:** approved 2026-11-05 (Michael, via Claude Ops)

### Q-033 · B7: "proj 0.0" everywhere in the category leagues
- **Status:** verified (83fdf01)
- **Area:** `docs/lib/core.js` (`S.leagues` pending outlook, `scoreHTML`; roster rows since Q-026), `docs/lab/b`, `docs/lab/d`,
  `shq/leagues.py` (`view` proj, `EspnLeague.best_fa`), `shq/swap.py` (`strength`, `strength_text`), `shq/run.py` (injury-watch
  push text), `shq/digest.py` (`_fix`), `shq/advice.py` (free agents get values too)
- **Rank:** —
- **Added:** 2026-11-05 from the claude-audit proposal (item B7)
- **Evidence:** Nov 5: every NBA player showed "proj 0.0"; the injury watch's NBA swap push read "start X (0.0 proj)" and
  picked the bench player by a projection that is always 0 (in practice the first one listed); a tile without this week's
  category table showed "0.0 projected".
  Verified 2026-11-06 (nightly pass, data of 09:17Z): no "proj 0.0" / "0.0 proj" text in any basketball line of
  `lineups.json`, `weekly.json` or `digest.json` (the only two hits are football: "170.0 projected" and a K drop, Chris
  Boswell 0.0 proj). NBA roster rows still carry `proj: 0.0` in the data, but `core.js` `prow` shows the value rank when a
  row has `cv` and a blank for 0, and NBA tiles take the category branch (`core.js:78-80`). Not checked on a phone screen.
- **Expected impact:** less noise; every number on a basketball page means something.
- **Effort:** S
- **Risk:** Low
- **Measure:** — (one-off)
- **Design:** roster rows show the value rank and "Value #33 · +1.9/g · this week +10.6 · 6 g" (Q-026). Tiles and league pages
  show the category outlook, or "Category outlook fills in with this week's matchup data · vs <opponent>" until the table
  exists; `view()` writes `proj: null` for NBA. Every NBA ranking that used points now uses category value (`swap.strength`:
  value per game when a player has one, else points): the injury watch's bench pick, the digest's "start X", the best free
  agent; their text says "value +1.9/g, #33". Layout D shows "#33". Choice: the Players page and the category table are the
  outlook; no new per-player outlook number was added. Fix the same evening: the NBA label was first stored as "val", which football rows already use for the
  FantasyCalc value, so football league pages' roster rows could not render and `swap.strength` failed on football rows; it is
  "cv" now, with a test.
- **Decision:** approved 2026-11-05 (Michael, via Claude Ops)

### Q-031 · B4: no games grid or streaming plan for the basketball leagues
- **Status:** verified (c3b56e7)
- **Area:** `shq/nba_games.py` (new), `shq/advice.py` (`games` block), `docs/lib/core.js` (`gamesHTML`, "Games & streamers")
- **Rank:** —
- **Added:** 2026-11-05 from the claude-audit proposal (item B4)
- **Evidence:** the tabs showed games left only per player and in the category table; no team schedule view, no next week,
  no streaming plan (FantasyPros / Hashtag-style grids done by hand).
  Verified 2026-11-06 (nightly pass, `lineups.json` of 09:17Z): both basketball leagues carry the `games` block: this
  week Fri Nov 6-Sun Nov 8 (16 teams with 2 games, 7 back-to-backs), next week Mon Nov 9-Sun Nov 15 (14 teams with 4);
  3-Ball 25 games left vs 26, 52 next week; Ball is Life 21 vs 18, 42 next week; 3 streamers each.
- **Expected impact:** a Monday plan (next week's 4-game teams and back-to-backs) and mid-week streamer picks in one place.
- **Effort:** S
- **Risk:** Low
- **Measure:** — (one-off)
- **Design:** from ESPN's pro schedule (`league.sched`): per team, games still to tip off for the rest of this matchup week
  and all of next week, grouped by count ("3 games: …"), back-to-backs marked ². My games left vs my opponent's come from
  the category table (best lineup each day); next week counts my roster's games capped by starting spots each day.
  Streamers: the 3 free agents with the highest need-weighted "Wk" (`nba_swaps.worth`, Q-028) this week (next week once
  this one has no games left), with their game days and the categories they help. Choices: grouped team lists instead
  of a 30-row × 14-day grid (fits a phone, reads in seconds); the section is collapsed by default with the streamer count
  on it. Nov 5 live: 3-Ball 29 games left vs 29, next week 52; 14 teams play 4 next week.
- **Decision:** approved 2026-11-05 (Michael, via Claude Ops)

### Q-028 · B3: NBA pickups were ranked by % owned, not by what they do for my categories
- **Status:** verified (168a299)
- **Area:** `shq/nba_swaps.py` (new), `shq/nba_ages.py` (new), `shq/nba_values.py` (age), `shq/advice.py` `adds`, `shq/run.py`
  `nba_weekly_section`, `docs/players/index.html` (age in the detail row)
- **Rank:** —
- **Added:** 2026-11-05 from the claude-audit proposal (item B3)
- **Evidence:** Nov 5: "Collin Gillespie (PG, PHX): 2 games left this week, 38% owned" style lines, sorted by games then
  % owned; Kevin Porter Jr. (no NBA team) sat on the 3-Ball bench unflagged.
  Verified 2026-11-06 (nightly pass, `docs/data/lineups.json` of 09:17Z): 3-Ball has 2 exact swaps ("Drop Kevin Porter Jr.
  (no NBA team, a dead roster spot), add Alex Caruso … +1.2 this week (helps FG%)"; "Drop De'Andre Hunter …, add Derrick
  Jones Jr. … +7.1 this week (helps FT%, STL, BLK). Dynasty: De'Andre Hunter is 29."); Ball is Life says "No free agent beats
  anyone on your roster by enough this week." (the +3 minimum). Whether the adds out-produce the drops isn't measured yet.
- **Expected impact:** 1-3 exact moves per basketball league that help this week's categories without hurting the season.
- **Effort:** S
- **Risk:** Low (ideas only)
- **Measure:** — (one-off; could join the radar backtest later: did the suggested adds out-produce the drops?)
- **Design:** a player's this-week worth = (need-weighted value per game − the waiver-level value) × games left, the same
  "Wk" as the Players page with each category weighted by this week's outlook (close 1.5, lose 0.5, win 0.5, rescaled to
  average 1; all 1 with no live matchup). Gain = add's worth − drop's. Choices: minimum gain +3 (at +2 Ball is Life got
  near-even churn swaps, Draymond Green for Robert Williams III); the add may give up at most 1 value per game for the
  rest of the season; no drops from IR slots (they free no spot) and no out adds; greedy pairing, each player once. A
  player with no NBA team is a dead spot: listed first and always droppable. Dynasty (3-Ball): never drops anyone 40%+
  rostered ESPN-wide or under 24. ESPN's fantasy pool has no ages, so `shq/nba_ages.py` reads the 30 public ESPN team
  rosters (same player ids) once a day. On live data Nov 5: 3-Ball "Drop Kevin Porter Jr. (no NBA team, a dead roster
  spot), add De'Anthony Melton: +3.4 this week (helps STL, 3PM)" and "Drop De'Andre Hunter, add Collin Gillespie: +10.1";
  Kingston Flemings (rookie) is no longer offered as a drop. The Weekly tab uses the same lines.
- **Decision:** approved 2026-11-05 (Michael, via Claude Ops)

### Q-026 · B1: NBA players had no value (every one showed "proj 0.0")
- **Status:** verified (70ff3ff)
- **Area:** `shq/nba_values.py` (new), `shq/radar.py` `fetch_pool`/`compact` (adds ESPN's season projection and games played),
  `shq/advice.py` `player_values`, `shq/run.py` (writes `docs/data/players.json`), `docs/lib/core.js` `prow`
- **Rank:** —
- **Added:** 2026-11-05 from the claude-audit proposal `sports-hq-improvements-2026-11-05.md` (item B1)
- **Evidence:** Nov 5 6am: every NBA player showed "proj 0.0" (category leagues have no points); ROADMAP listed "NBA trade
  values and ROS waiver ranking: not covered"; pickups were ranked by % owned.
  Verified 2026-11-06 (nightly pass, `docs/data/players.json` of 09:17Z): 3-Ball BB 310 players and Ball is Life 303, every
  one with a value (0 missing, 0 at exactly 0); 251 / 244 on this season's stats, 59 / 59 on ESPN's projection; my rosters
  20 and 17 players.
- **Expected impact:** a real number and rank on every NBA player, rostered or free agent, in each league's own categories,
  per game and for this week.
- **Effort:** M
- **Risk:** Low
- **Measure:** — (one-off; later: does the value rank of players added beat the old % owned picks, like the radar backtest)
- **Design:** value per game = the league's own scoring categories (read from the snapshot; both leagues are 8-cat today) as
  z-scores against the top N players, N = teams × non-IR roster spots (170 in 3-Ball, 168 in Ball is Life); two passes (all
  players, then the top N of pass one). Ratio cats count made above that group's rate times attempts; reversed cats (TO)
  count negative. This week = (value − the value of player N, a waiver-level player) × games left this matchup not yet
  tipped, 0 while out on ESPN's injury report. Stats: this season's per-game averages once a player has 5 games, ESPN's
  season projection before that; each player carries `src` and games played, and the roster rows say "8 g" or "ESPN proj".
  One ESPN read covers both leagues (the radar's ~1,000-player pool, now also asking for `10<season>`); Ball is Life's
  owners come from its laptop snapshot. Choices: no blend of projection and season stats (the brief said 5 games); early in
  the season that makes slow starters rank low (Mikal Bridges #261 on 6.2 pts, 33% FG through 8 games). If that looks
  wrong in a few weeks, blend toward the projection by games played. `players.json` is written one player per line so the
  10-minute data commits stay small diffs (~185 KB, top 300 per league plus everyone rostered).
- **Decision:** approved 2026-11-05 (Michael, via Claude Ops)
