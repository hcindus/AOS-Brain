import json, urllib.request, time, os, sys
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = "https://sports.core.api.espn.com/v2/sports/football/leagues/nfl"
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

def fetch(url, tries=3, timeout=15):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except Exception:
            if i == tries - 1:
                return None
            time.sleep(0.5 * (i + 1))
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
    for c in ((stats_doc.get('splits') or {}).get('categories') or []):
        d = {}
        for s in (c.get('stats') or []):
            d[s.get('name')] = s.get('value')
        cats[c.get('name')] = d
    out = {}
    for field, (cat, sname) in STAT_MAP.items():
        v = cats.get(cat, {}).get(sname)
        if v is None:
            out[field] = None
        elif v == int(v):
            out[field] = int(v)
        else:
            out[field] = v
    gp = cats.get('general', {}).get('gamesPlayed')
    out['games_played'] = int(gp) if gp is not None else None
    return out

def process_athlete(aid):
    d = fetch(f"{BASE}/seasons/2025/athletes/{aid}?lang=en&region=us")
    if not d:
        return None
    pos_raw = (d.get('position') or {}).get('abbreviation')
    pos = POS_MAP.get(pos_raw, pos_raw)
    st = fetch(f"{BASE}/seasons/2025/types/2/athletes/{aid}/statistics?lang=en&region=us")
    stats = extract_stats(st)
    jersey = d.get('jersey')
    try:
        num = int(jersey) if jersey not in (None, '') else None
    except (ValueError, TypeError):
        num = None
    return {
        '_aid': aid,
        'name': d.get('fullName'),
        'team': None,  # filled by caller
        'pos': pos,
        'pos_raw': pos_raw,
        'num': num,
        'stats': stats,
    }

def main():
    meta = json.load(open('teams/meta.json'))
    ckpt_file = 'checkpoint.jsonl'
    done = {}
    if os.path.exists(ckpt_file):
        with open(ckpt_file) as f:
            for line in f:
                line = line.strip()
                if line:
                    o = json.loads(line)
                    done[o['_aid']] = o

    # gather all (team, aid) pairs
    tasks = []
    for tid, tm in meta.items():
        if 'abbrev' not in tm:
            continue
        abbrev = tm['abbrev']
        lst = fetch(f"{BASE}/seasons/2025/teams/{tid}/athletes?limit=200&lang=en&region=us")
        if not lst:
            print(f"FAILED team list {tid} {abbrev}", flush=True)
            continue
        ids = [it['$ref'].split('/')[-1].split('?')[0] for it in lst.get('items', [])]
        print(f"TEAM {abbrev} ({tid}): {len(ids)} athletes", flush=True)
        for aid in ids:
            if aid not in done:
                tasks.append((abbrev, aid))

    print(f"TOTAL pending athletes: {len(tasks)}", flush=True)

    def worker(item):
        abbrev, aid = item
        rec = process_athlete(aid)
        if rec:
            rec['team'] = abbrev
        return aid, rec

    cnt = 0
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(worker, t): t for t in tasks}
        for fut in as_completed(futs):
            aid, rec = fut.result()
            if rec:
                done[aid] = rec
            cnt += 1
            if cnt % 100 == 0:
                with open(ckpt_file, 'w') as f:
                    for p in done.values():
                        f.write(json.dumps(p) + '\n')
                print(f"  progress {cnt}/{len(tasks)} (kept {len(done)})", flush=True)

    # final checkpoint
    with open(ckpt_file, 'w') as f:
        for p in done.values():
            f.write(json.dumps(p) + '\n')

    final = build_final(list(done.values()))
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
        played = [p for gp, p in rows if gp > 0]
        played.sort(key=lambda p: (POS_PRIORITY.get(p['pos'], 99), -((p.get('stats') or {}).get('games_played') or 0)))
        selected = played[:25]
        final.extend(selected)
    final.sort(key=lambda p: (p['team'], POS_PRIORITY.get(p['pos'], 99)))
    for p in final:
        p.pop('_aid', None)
        p.pop('pos_raw', None)
    return final

if __name__ == '__main__':
    main()
