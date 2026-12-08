"""Export completed single-week matchups to a credential-free JSON file."""
import argparse
import getpass
import json
from pathlib import Path
from espn_api.football import League


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--league-id', type=int, required=True)
    parser.add_argument('--year', type=int, default=2026)
    parser.add_argument('--through-week', type=int, required=True,
                        help='Last fully completed regular-season week')
    parser.add_argument('--private', action='store_true')
    parser.add_argument('--output', default='league-data.json')
    args = parser.parse_args()
    cookies = {}
    if args.private:
        cookies = {'espn_s2': getpass.getpass('ESPN espn_s2: '),
                   'swid': getpass.getpass('ESPN SWID: ')}
    league = League(league_id=args.league_id, year=args.year, **cookies)
    if not 1 <= args.through_week <= league.current_week:
        parser.error('Week outside available range')
    if args.through_week > league.settings.reg_season_count:
        parser.error('Use regular-season weeks only in this prototype')
    if getattr(league.settings, 'median_scoring', False):
        parser.error('Median bonus wins are not supported by this prototype')
    for period, scoring_weeks in getattr(league.settings, 'matchup_periods', {}).items():
        if int(period) <= args.through_week and len(scoring_weeks) != 1:
            parser.error('Multi-week regular-season matchups are not supported')
    teams = [{'id': t.team_id, 'name': t.team_name} for t in league.teams]
    weeks = []
    for week in range(1, args.through_week + 1):
        print(f'Fetching week {week} ...')
        games = []
        for m in league.scoreboard(week):
            if not hasattr(getattr(m, 'home_team', None), 'team_id') or not hasattr(getattr(m, 'away_team', None), 'team_id'):
                raise ValueError('Bye or missing opponent; prototype requires one matchup per team')
            games.append({'home': m.home_team.team_id, 'away': m.away_team.team_id,
                          'homeScore': m.home_score, 'awayScore': m.away_score})
        ids = [g[k] for g in games for k in ('home', 'away')]
        if sorted(ids) != sorted(t['id'] for t in teams):
            raise ValueError(f'Week {week}: unsupported incomplete or multi-matchup schedule')
        weeks.append({'week': week, 'games': games})
    data = {'year': args.year, 'name': league.settings.name, 'teams': teams, 'weeks': weeks}
    Path(args.output).write_text(json.dumps(data, indent=2, allow_nan=False), encoding='utf-8')
    print(f'Saved {args.output}. Open index.html and upload it. Never publish private data without permission.')


if __name__ == '__main__':
    main()
