import json, urllib.request, time, os, sys

BASE = "https://sports.core.api.espn.com/v2/sports/football/leagues/nfl"
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

def fetch(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:
            if i == tries - 1:
                return None
            time.sleep(1.5 * (i + 1))
    return None

POS_MAP = {
    'QB': 'QB', 'RB': 'RB', 'FB': 'RB', 'HB': 'RB', 'WR': 'WR', 'TE': 'TE',
    'OT': 'OL', 'OG': 'OL', 'G': 'OL', 'C': 'OL', 'T': 'OL',
    'DE': 'DL', 'DT': 'DL', 'NT': 'DL',
    'OLB': 'LB', 'ILB': 'LB', 'LB': 'LB', 'MLB': 'LB',
    'CB': 'CB', 'S': 'S', 'FS': 'S', 'SS': 'S',
    'K': 'K', 'P': 'P', 'LS': 'LS',
}

POS_PRIORITY = {'QB': 0, 'RB': 1, 'WR': 2, 'TE': 3, 'OL': 4,
                'DL': 5, 'LB': 6, 'CB': 7, 'S': 8, 'K': 9, 'P': 10, 'LS': 11}

# stat field -> (category, statName)
STAT_MAP = {
    'pass_yards': ('passing', 'passingYards'),
    'pass_td': ('passing', 'passingTouchdowns'),
    'rush_yards': ('rushing', 'rushingYards'),
    'rec_yards': ('receiving', 'receivingYards'),
    'rec_td': ('receiving', 'receivingTouchdowns'),
    'tackles': ('defensive', 'totalTackles'),
    'sacks': ('defensive', 'sacks'),
    'ints': ('defensiveInterceptions', 'interceptions'),
}

def extract_stats(stats_doc):
    if not stats_doc:
        return None
    cats = {}
    splits = stats_doc.get('splits') or {}
    for c in (splits.get('categories') or []):
        d = {}
        for s in (c.get('stats') or []):
            d[s.get('name')] = s.get('value')
        cats[c.get('name')] = d
    out = {}
    for field, (cat, sname) in STAT_MAP.items():
        v = cats.get(cat, {}).get(sname)
        out[field] = int(v) if v is not None and v == int(v) else (v if v is not None else None)
    out['games_played'] = cats.get('general', {}).get('gamesPlayed')
    if out['games_played'] is not None:
        out['games_played'] = int(out['games_played'])
    return out

def main():
    meta = json.load(open('teams/meta.json'))
    # load existing checkpoint
    ckpt_file = 'checkpoint.jsonl'
    done = {}
    if os.path.exists(ckpt_file):
        with open(ckpt_file) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                o = json.loads(line)
                done[o['_aid']] = o

    all_players = list(done.values())

    for tid, tm in meta.items():
        if 'abbrev' not in tm:
            continue
        abbrev = tm['abbrev']
        # fetch athlete list
        lst = fetch(f"{BASE}/seasons/2025/teams/{tid}/athletes?limit=200&lang=en&region=us")
        if not lst:
            print(f"FAILED team list {tid} {abbrev}", flush=True)
            continue
        ids = [it['$ref'].split('/')[-1].split('?')[0] for it in lst.get('items', [])]
        print(f"TEAM {abbrev} ({tid}): {len(ids)} athletes", flush=True)
        for aid in ids:
            if aid in done:
                continue
            d = fetch(f"{BASE}/seasons/2025/athletes/{aid}?lang=en&region=us")
            if not d:
                print(f"  fail detail {aid}", flush=True)
                continue
            pos_raw = (d.get('position') or {}).get('abbreviation')
            pos = POS_MAP.get(pos_raw, pos_raw)
            st = fetch(f"{BASE}/seasons/2025/types/2/athletes/{aid}/statistics?lang=en&region=us")
            stats = extract_stats(st)
            jersey = d.get('jersey')
            try:
                num = int(jersey) if jersey not in (None, '') else None
            except (ValueError, TypeError):
                num = None
            rec = {
                '_aid': aid,
                'name': d.get('fullName'),
                'team': abbrev,
                'pos': pos,
                'pos_raw': pos_raw,
                'num': num,
                'stats': stats,
            }
            all_players.append(rec)
            done[aid] = rec
            time.sleep(0.08)
        # checkpoint save after each team
        with open(ckpt_file, 'w') as f:
            for p in all_players:
                f.write(json.dumps(p) + '\n')
        print(f"  -> team {abbrev} done, total {len(all_players)}", flush=True)

    # Build final players.json (filter notable)
    final = build_final(all_players)
    json.dump(final, open('players.json', 'w'), indent=1)
    print(f"WROTE players.json with {len(final)} players", flush=True)

def build_final(all_players):
    by_team = {}
    for p in all_players:
        if not p.get('name') or not p.get('team'):
            continue
        gp = (p.get('stats') or {}).get('games_played') or 0
        by_team.setdefault(p['team'], []).append((gp, p))

    final = []
    for team, rows in by_team.items():
        # keep players with games played > 0, sort by pos priority then games desc
        played = [p for gp, p in rows if gp > 0]
        played.sort(key=lambda p: (POS_PRIORITY.get(p['pos'], 99), -(p.get('stats') or {}).get('games_played') or 0))
        # always include QBs, K, P; cap at ~25
        selected = played[:25]
        final.extend(selected)

    # sort final by team then position priority
    final.sort(key=lambda p: (p['team'], POS_PRIORITY.get(p['pos'], 99)))
    # strip internal _aid and pos_raw
    for p in final:
        p.pop('_aid', None)
        p.pop('pos_raw', None)
    return final

if __name__ == '__main__':
    main()
