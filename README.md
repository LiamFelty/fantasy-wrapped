# Fantasy Wrapped v0.2 — starter website and advanced data collector

## Quick start (macOS)
Open Terminal in this folder. With Python 3 installed:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install requests
python export_fantasy_advanced.py --league-id YOUR_LEAGUE_ID --year 2026 --through-week 13
```

Replace YOUR_LEAGUE_ID with the numeric ESPN league ID. The exporter defaults to public access. Change 13 to the last fully completed regular-season week as appropriate. Do not include live or playoff matchups. The output is `league-data-advanced.json`, with basic matchup scores, draft, weekly rosters, transactions, player cards and data-quality warnings. Public ESPN access may omit transactions, projections, and other details. The live export has not been verified against this league. Do not assume missing stats are zero or absent transactions mean no transactions occurred. The player-card export covers observed players, not necessarily the full free agent pool; replacement benchmarks will require additional data. If needed, retry with `--private`, which prompts locally for ESPN cookies. Never share cookies or commit them. The optional older basic exporter uses `espn-api` (install with `python -m pip install espn-api`).

## Website and GitHub Pages
Open `index.html` in a browser. Upload `league-data-advanced.json` to use its matchup data. The UI calculates the original team-level awards only; advanced fields are not yet analyzed. The demo uses fictional data. For GitHub Pages create a public repository, upload the source files at its root, and choose Settings > Pages > Deploy from a branch > main > / (root) > Save. Keep actual data local unless explicitly choosing to publish it. GitHub Pages is public. Browser uploads are processed locally, not sent to a server.

## Planned analytics requirements (not implemented)
- Weekly and seasonal VORP adjusted for league scoring, position eligibility, lineup slots, flex demand, and actual replacement availability.
- Draft surplus: realized positional value minus expected value at draft capital; separate injury-related busts from other underperformance.
- Weekly projection differential, market-value history where a suitable historical source exists, and realized trade value as a separate metric.
- Combine completed trades involving the same unordered pair of teams within 24 hours of the first completion timestamp. Deduplicate raw records; net out returning players; preserve original transactions; flag incomplete records. Consider manual overrides. Not a rolling window.
- Ownership awards: unique owning teams, ownership changes, repeated add/drop, stubbornness adjusted for positional alternatives, IR/bye status, and low production; legal lineup optimization.
- Award winners, nominees, calculation evidence, and no award when the necessary data is missing.

## Limitations
Single-week regular-season matchups, one game per team per week, no median bonus or special tiebreaker support. Team names are used instead of manager identities. Historical projections and roster snapshots must be validated. The basic leaderboard ranks by points for. See `dataQuality` in the advanced export. No live syncing or authentication on the website.
