# Does weather matter? (study, Dec 5 2026)

Asked by Michael on Dec 5: "do research to see if and how weather matters in games. Do any players play better in inclement conditions? Do any play worse?"

**Short answer:** rain matters, and the betting total only partly prices it in. Strong wind lowers passing, but the line mostly prices that already. No individual player has a reliable bad-weather record: what looks like one is noise. Cold and snow samples are too small to use.

## Data and method
- **Source:** nflverse `games.csv` (game-time temperature and wind, closing total) and nflverse play-by-play 2016-2026 (the `weather` text gives rain and snow). It is public data, cached in `picks/cache/nflverse`.
- **Script:** `picks/research/weather_study.py`. Output: `weather_study.json`. Rerun it with `py -I picks/research/weather_study.py`.
- **Conditions** (outdoor games only; domes and closed roofs kept as a comparison):
  - rain or snow when the play-by-play weather text says so;
  - wind15 means wind of 15 mph or more;
  - cold means 25°F or lower;
  - clear means none of the above.
- **Caveat:** these tags come from weather recorded at the game, not from forecasts. A forecast that says rain is less certain, so any edge based on a forecast is smaller than the numbers below.
- Intervals are ±1.96 standard errors.

## Results
### Totals (points vs closing total)
| Condition | Games | Points vs total | Went under |
|---|---|---|---|
| Dome | 817 | +1.5 ±0.9 | 49% |
| Clear outdoor | 1633 | +0.5 ±0.6 | 49% |
| Rain | 123 | **-3.7 ±2.2** | **64%** |
| Wind 15+ (dry) | 163 | -0.9 ±2.0 | 52% |
| Rain + wind 15+ | 17 | -4.8 ±7.4 | 59% |
| Cold (≤25°F) | 47 | -4.1 ±3.5 | 64% |
| Snow | 12-22 | about 0, ±5-6 | 50-55% |

- **Rain holds in both halves of the period:** 2016-20 was -2.7 (58% under) and 2021-26 was -4.6 (70% under).
  - Rainy games' closing totals sat only about 1.2 below those teams' usual totals. The market prices about a third of the effect.
- **Wind:** in games.csv since 2006, games with 11-20 mph wind scored about 3 fewer points than calm games, and the line absorbed most of that.
  - 26+ mph games went about 9 under (n=19, too small to trust).
- **Passing:**
  - Team pass yards: 213 in rain vs 243 clear.
  - Rush yards: 122 in rain vs 115 clear, so teams run a little more.
  - Yards per pass attempt by wind (mph): 7.24 at 0-9, 6.93 at 10-14, 6.76 at 15-19, 6.71 at 20+.

### Field goals (make rate)
| Distance | Dome | Clear | Rain | Snow | Wind 15+ |
|---|---|---|---|---|---|
| 0-39 | 95.4% | 95.1% | 91.5% (n=271) | 89% (n=38) | 93.0% |
| 40-49 | 82.2% | 77.1% | 75.6% (n=176) | 70% (n=20) | 78.8% |

- Wind shows no drop, probably because coaches skip long kicks in wind. That is a selection effect, not proof that wind doesn't hurt kickers.
- The cost to a kicker is about 0.3-0.5 fantasy points a game. Kicker choices are never made on this alone.

### Players (fantasy points per game vs the same player's normal games)
Bad weather here means rain, snow, or wind of 15+ mph.

| Position | Player-games | Change |
|---|---|---|
| QB | 1408 | -1.6 ±0.4 |
| WR/TE | 1031 | -1.7 ±0.4 |
| RB | 535 | -0.9 ±0.7 |

- **Do some players play better or worse in bad weather?** The data says no, at least not in a way you can use.
  - Among 136 players with 8+ bad-weather games, their bad-weather edge in one half of their games barely predicts the other half (correlation +0.07).
  - Lists of "best" and "worst" weather players exist (for example, Prescott averaged 8.8 below his usual across 12 games). But they don't repeat, so they are luck.

## Rules for the models (saved in fantasy rule 31 and the pool method)
1. **Rain:** shade game totals down about 2-3 points beyond the market total when rain at kickoff is likely (forecast 70%+). Lean under on fewest-points tiebreakers and on totals picks.
2. **Fantasy:** in rain or wind of 15+ mph, cut QB and WR/TE projections by about 1.5 points and RB by about 1. Change a lineup only if that flips the order by more than about 1.5 points, and never over a healthier or clearly better player.
3. **No player-specific weather labels** (no "bad-weather QB"). The data says they are noise.
4. **Wind on its own** is mostly in the line already. Use it only above about 20 mph sustained, and then mostly for passing props and long field goals.
5. **Kickers:** rain or snow trims short and mid-range field goals 3-6 points of make rate. That is small and is a tiebreaker only.

**Left out:** cold, snow, and team-specific "cold-weather team" effects. The samples are too small or the effect is already in the line.

## Sources
- nflverse data (github.com/nflverse/nflverse-data): `games.csv` and play-by-play 2016-2026, read Dec 5 2026.
- The Sunday Dec 6 forecast check used the National Weather Service (api.weather.gov) as the main source, with RotoWire's NFL weather page and ESPN's scoreboard weather (AccuWeather) to cross-check.
