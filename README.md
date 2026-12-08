# Fantasy Wrapped v0.4

Static GitHub Pages app. Upload all eight files in this update directly to the repository root, replacing matching files. Keep existing Python exporters and requirements. No build command needed.

- `recap.json` is a frozen, derived public recap of the Tower Janitorial Pensioners 2026 season through Week 13. It includes team names, awards, scores, player trends and draft results. Review before publishing; do not upload if you do not want those results public. It contains no raw transactions or login credentials.
- On first visit, the app loads `recap.json`. Users can optionally upload their own ESPN export or recap locally. Their input is processed in the browser. To publish a new recap, upload an updated export, use Share to download the derived recap.json, and replace the hosted file.
- 106 awards for the included snapshot (19 season, 14 luck, 10 draft, 23 players, 18 lineups, 22 roster). Award count varies with input data. Trade awards withheld because source trade records are incomplete. The 24-hour grouping rule remains in advanced.js.
- Positional value is a retrospective observed marginal-starter proxy, not market value or complete free-agent replacement value. Draft expectations are an estimated pick-value curve. See methodology in app for limitations.
- Verified generation from actual league export and matching frozen results in Node. Browser smoke tests used inline assets and a mocked recap fetch due to navigation restrictions; live deployment still requires verification.
