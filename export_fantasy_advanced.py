"""Local, read-only ESPN export for Fantasy Wrapped. Requires requests."""
import argparse
import getpass
import json
from pathlib import Path
from collections import Counter
import requests


def select(obj, keys):
    return {k: obj[k] for k in keys.split() if k in obj}


def player_data(p, year, through):
    out = select(p, 'id fullName defaultPositionId eligibleSlots proTeamId')
    out['stats'] = [select(s, 'seasonId scoringPeriodId statSourceId statSplitTypeId appliedTotal proTeamId')
                    for s in p.get('stats', []) if s.get('seasonId') == year
                    and 1 <= s.get('scoringPeriodId', -1) <= through]
    return out


def roster_entry(e, year, week):
    p = e.get('playerPoolEntry', {}).get('player', {})
    return {**select(e, 'playerId lineupSlotId acquisitionType acquisitionDate'),
            'player': player_data(p, year, week)}


def transaction(t):
    return {**select(t, 'id type status scoringPeriodId teamId processDate acceptedDate proposedDate bidAmount relatedTransactionId'),
            'items': [select(i, 'type playerId fromTeamId toTeamId') for i in (t.get('items') or [])]}


def collect(fetch, year, through):
    meta = fetch(['mTeam', 'mSettings', 'mMatchup', 'mStandings'])
    if meta.get('seasonId') != year or not meta.get('teams'):
        raise ValueError('ESPN did not return the requested league season and teams.')
    settings = meta.get('settings', {})
    schedule_settings = settings.get('scheduleSettings', {})
    reg = schedule_settings.get('matchupPeriodCount')
    periods = schedule_settings.get('matchupPeriods', {})
    if not isinstance(reg, int) or not 1 <= through <= reg:
        raise ValueError('Choose a completed regular-season scoring week; check ESPN settings.')
    if periods and any(periods.get(str(w)) != [w] for w in range(1, through+1)):
        raise ValueError('This exporter currently requires single-week regular-season matchups.')
    teams = [{'id': t['id'], 'name': t.get('name') or (' '.join([t.get('location',''), t.get('nickname','')]).strip()) or f'Team {t["id"]}'} for t in meta['teams']]
    draft_response = fetch(['mDraftDetail'])
    draft = [select(p, 'teamId playerId roundId roundPickNumber overallPickNumber bidAmount keeper')
             for p in draft_response.get('draftDetail', {}).get('picks', [])]
    issues = []
    if not draft:
        issues.append('No draft picks returned.')
    ids = {p['playerId'] for p in draft if 'playerId' in p}
    weeks, rosters, transactions = [], [], []
    for week in range(1, through+1):
        print(f'Week {week}: matchups, rosters and transactions')
        data = fetch(['mMatchupScore', 'mScoreboard'], week, {'schedule': {'filterMatchupPeriodIds': {'value': [week]}}})
        games = []
        for game in data.get('schedule', []):
            if game.get('matchupPeriodId') != week:
                continue
            sides = {}
            for side in ('home', 'away'):
                if side not in game:
                    continue
                item = game[side]
                sides[side] = (item['teamId'], item.get('totalPoints', item.get('totalPointsLive')))
                entries = item.get('rosterForCurrentScoringPeriod', {}).get('entries')
                if entries is None or not entries:
                    issues.append(f'Week {week}, team {item["teamId"]}: missing/empty roster')
                    continue
                for e in entries:
                    row = roster_entry(e, year, week)
                    rosters.append({'week':week, 'teamId': item['teamId'], **row})
                    if 'playerId' in e:
                        ids.add(e['playerId'])
            if set(sides) == {'home','away'} and all(v[1] is not None for v in sides.values()):
                games.append({'home':sides['home'][0], 'away':sides['away'][0], 'homeScore':sides['home'][1], 'awayScore':sides['away'][1]})
        if sorted(g[k] for g in games for k in ('home','away')) != sorted(t['id'] for t in teams):
            raise ValueError(f'Week {week}: missing or unsupported matchup structure.')
        weeks.append({'week':week, 'games':games})
        try:
            tx = fetch(['mTransactions2'], week, {'transactions': {'filterType': {'value': ['FREEAGENT','WAIVER','TRADE_ACCEPT']}}})
            if 'transactions' not in tx:
                issues.append(f'Week {week}: no transactions field returned; completeness unknown.')
            for t in tx.get('transactions', []):
                row = transaction(t)
                transactions.append({'requestedWeek':week, **row})
                ids.update(i['playerId'] for i in row['items'] if 'playerId' in i)
        except (requests.RequestException, ValueError) as exc:
            issues.append(f'Week {week}: transaction request failed ({type(exc).__name__}).')
    # Player cards include scoring histories even when a player was unrostered.
    # They may not return every stat entry; absence is not interpreted as zero.
    cards = []
    ids = sorted(i for i in ids if isinstance(i,int))
    for offset in range(0, len(ids), 50):
        print(f'Player cards {offset+1}-{min(offset+50,len(ids))} of {len(ids)}')
        filters = {'players': {'filterIds': {'value': ids[offset:offset+50]},
                    'filterStatsForTopScoringPeriodIds': {'value':through, 'additionalValue':[f'00{year}', f'10{year}']}}}
        try:
            result = fetch(['kona_playercard'], None, filters)
            for wrap in result.get('players', []):
                p = wrap.get('player', wrap)
                cards.append(player_data(p, year, through))
        except (requests.RequestException, ValueError) as exc:
            issues.append(f'Player card batch {offset//50+1} failed ({type(exc).__name__}).')
    card_ids = {p.get('id') for p in cards}
    if set(ids)-card_ids:
        issues.append(f'{len(set(ids)-card_ids)} requested players have no returned player card.')
    missing_trade = {str(t.get('id')) for t in transactions if t.get('type')=='TRADE_ACCEPT' and not t['items']}
    if missing_trade:
        issues.append(f'{len(missing_trade)} accepted-trade records have no player movements; do not rank trades until reconciled.')
    counts = Counter((r['week'],r['teamId']) for r in rosters)
    quality = {'issues':issues, 'weeklyRosterCounts':[{'week':w,'teamId':t['id'],'players':counts[w,t['id']]} for w in range(1,through+1) for t in teams],
               'transactionRows':len(transactions), 'draftPicks':len(draft), 'playerCards':len(cards),
               'note':'Transaction rows may repeat or be incomplete. Verify completion, timestamps, projections and historical roster snapshots against ESPN before ranking. Missing player stats are unknown, not zero.'}
    return {'schemaVersion':2, 'year':year, 'name':settings.get('name','Fantasy league'), 'teams':teams, 'weeks':weeks,
            'throughWeek':through, 'rosterSettings':select(settings.get('rosterSettings',{}),'lineupSlotCounts positionLimits'),
            'scoringSettings':select(settings.get('scoringSettings',{}),'scoringItems scoringType'),
            'draftPicks':draft,'weeklyRosters':rosters,'transactions':transactions,'playerCards':cards,'dataQuality':quality}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--league-id', type=int, required=True)
    ap.add_argument('--year', type=int, default=2026)
    ap.add_argument('--through-week', type=int, default=13, help='Last fully completed regular-season week; verify on ESPN.')
    ap.add_argument('--output', default='league-data-advanced.json')
    ap.add_argument('--private', action='store_true', help='Optionally authenticate locally if public requests fail or omit data.')
    a=ap.parse_args()
    if not 1 <= a.through_week <= 18:
        ap.error('Week must be 1–18.')
    s=requests.Session()
    if a.private:
        s.cookies.set('espn_s2',getpass.getpass('ESPN espn_s2 (hidden): ').strip(),domain='lm-api-reads.fantasy.espn.com',path='/')
        s.cookies.set('SWID',getpass.getpass('ESPN SWID (hidden, include braces): ').strip(),domain='lm-api-reads.fantasy.espn.com',path='/')
    s.headers['Accept']='application/json'
    endpoint=f'https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl/seasons/{a.year}/segments/0/leagues/{a.league_id}'
    def fetch(views, week=None, filters=None):
        params={'view':views}
        if week is not None: params['scoringPeriodId']=week
        headers={'x-fantasy-filter':json.dumps(filters)} if filters is not None else {}
        r=s.get(endpoint,params=params,headers=headers,timeout=45,allow_redirects=False)
        if r.status_code != 200:
            raise requests.HTTPError(f'ESPN returned HTTP {r.status_code}; check league ID, public visibility, or retry locally with --private.')
        data=r.json()
        if not isinstance(data,dict): raise ValueError('Unexpected ESPN response.')
        return data
    try:
        data=collect(fetch,a.year,a.through_week)
        Path(a.output).write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf-8')
        print(f'Saved {a.output}. No authentication cookies or member IDs are included.')
        for issue in data['dataQuality']['issues']: print('CHECK:',issue)
    finally:
        s.close()

if __name__=='__main__':
    main()
