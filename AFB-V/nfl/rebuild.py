import json

POS_PRIORITY = {'QB': 0, 'RB': 1, 'WR': 2, 'TE': 3, 'OL': 4,
                'DL': 5, 'LB': 6, 'CB': 7, 'S': 8, 'K': 9, 'P': 10, 'LS': 11}

# per-team quotas to guarantee balanced position coverage (starters + key depth)
QUOTA = {'QB': 2, 'RB': 3, 'WR': 3, 'TE': 2, 'OL': 5, 'DL': 3,
         'LB': 2, 'CB': 2, 'S': 2, 'K': 1, 'P': 1}

def build_final(all_players):
    by_team = {}
    for p in all_players:
        if not p.get('name') or not p.get('team'):
            continue
        gp = (p.get('stats') or {}).get('games_played') or 0
        by_team.setdefault(p['team'], {}).setdefault(p['pos'], []).append((gp, p))

    final = []
    for team, bypos in sorted(by_team.items()):
        selected = []
        for pos in ['QB','RB','WR','TE','OL','DL','LB','CB','S','K','P']:
            rows = bypos.get(pos, [])
            # keep only players who actually played
            played = [p for gp, p in rows if gp > 0]
            # sort by games played desc (starters play more), tie-break by name
            played.sort(key=lambda p: (-((p.get('stats') or {}).get('games_played') or 0), p['name']))
            n = QUOTA.get(pos, 0)
            selected.extend(played[:n])
        final.extend(selected)

    final.sort(key=lambda p: (p['team'], POS_PRIORITY.get(p['pos'], 99)))
    for p in final:
        p.pop('_aid', None)
        p.pop('pos_raw', None)
    return final

REMAP = {'PK': 'K', 'DB': 'S'}
all_players = []
for line in open('checkpoint.jsonl'):
    line = line.strip()
    if line:
        o = json.loads(line)
        o['pos'] = REMAP.get(o.get('pos'), o.get('pos'))
        all_players.append(o)

final = build_final(all_players)
json.dump(final, open('players.json', 'w'), indent=1)
print(f"WROTE players.json with {len(final)} players")
from collections import Counter
c = Counter(p['team'] for p in final)
print("teams:", len(c), "min/max per team:", min(c.values()), max(c.values()))
pc = Counter(p['pos'] for p in final)
print("positions:", dict(sorted(pc.items())))
