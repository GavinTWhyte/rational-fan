#!/usr/bin/env python3
"""Match-report engine for every Premier League club. Downloads match and player data, reconciles scores,
projects the season, and writes <out_dir>/league.json plus <out_dir>/<club>.json for all 20 clubs.
Run: python3 pipeline.py <work_dir> <out_dir>.  Standard library only. Numbers only: written stories live in stories.json."""
import csv, glob, json, math, os, random, re, subprocess, sys, datetime as D
W, OUT = sys.argv[1], sys.argv[2]
os.makedirs(W, exist_ok=True)
CORE = 'https://raw.githubusercontent.com/olbauday/FPL-Core-Insights/main/data'
OF = 'https://raw.githubusercontent.com/openfootball/football.json/master'
SS = ['2024-2025', '2025-2026', '2026-2027']; L1, L2, L3 = SS
os.makedirs(OUT, exist_ok=True)
def get(url, f, fresh=False):
    p = f'{W}/{f}'
    if fresh or not os.path.exists(p):
        subprocess.run(['curl', '-sf', '-m', '60', '-o', p, url], check=False)
    return p if os.path.exists(p) and os.path.getsize(p) > 50 else None
def rows(p): return list(csv.DictReader(open(p, encoding='utf-8'))) if p else []
def n(v):
    try: return float(v)
    except (TypeError, ValueError): return 0.0
def r2(v, d=2): return None if v is None or v != v else round(v, d)

# Corrections confirmed against UEFA or a major broadcaster. dates: match id -> date when the source leaves it blank. scores: match id -> [home, away].
FIX = dict(dates={}, scores={'25-26-champions-league-atletico-madrid-vs-arsenal': [0, 4]})
# ---------- matches ----------
S, EXTRA, PM, PL = {}, {}, {}, {}
for s in SS:
    fresh = s == L3
    if s == L1:
        T = {r['code']: r['name'] for r in rows(get(f'{CORE}/{s}/teams/teams.csv', f'{s}_teams.csv'))}
        M = rows(get(f'{CORE}/{s}/matches/matches.csv', f'{s}_m.csv'))
        P = rows(get(f'{CORE}/{s}/playermatchstats/playermatchstats.csv', f'{s}_pm.csv'))
        PL[s] = {r['player_id']: r for r in rows(get(f'{CORE}/{s}/players/players.csv', f'{s}_pl.csv'))}
    else:
        T = {r['code']: r['name'] for r in rows(get(f'{CORE}/{s}/teams.csv', f'{s}_teams.csv', fresh))}
        PL[s] = {r['player_id']: r for r in rows(get(f'{CORE}/{s}/players.csv', f'{s}_pl.csv', fresh))}
        M, P = [], []
        for g in range(1, 39):
            M += rows(get(f'{CORE}/{s}/By%20Gameweek/GW{g}/matches.csv', f'{s}_m{g}.csv', fresh))
            P += rows(get(f'{CORE}/{s}/By%20Gameweek/GW{g}/playermatchstats.csv', f'{s}_pm{g}.csv', fresh))
    lg, ex = {}, {}
    for r in M:
        if r.get('finished', '').lower() != 'true' or r.get('home_score') in (None, ''): continue
        tm = lambda v: T.get(str(int(n(v)))) if v else None
        r['h'], r['a'], r['d'] = tm(r['home_team']), tm(r['away_team']), (r['kickoff_time'] or '')[:10]
        if s == L1 or '-prem-' in r['match_id']:
            if r['h'] and r['a']: lg[(r['h'], r['a'])] = r
        else:
            r['d'] = r['d'] or FIX['dates'].get(r['match_id'], '')
            if r['match_id'] in FIX['scores']: r['home_score'], r['away_score'] = map(str, FIX['scores'][r['match_id']])
            if not r['d'] and s == L3 and 'arsenal' in r['match_id']: print('WARN no date, add it to FIX:', r['match_id'])
            ex[r['match_id']] = r
    S[s] = sorted(lg.values(), key=lambda r: r['kickoff_time']); EXTRA[s] = ex; PM[s] = P
    assert len(S[s]) in (380,) or s == L3, (s, len(S[s]))

FX = {}; CFX = {}
for g_ in range(1, 39):
    for r in rows(get(f'{CORE}/{L3}/By%20Gameweek/GW{g_}/fixtures.csv', f'{L3}_fx{g_}.csv', True)):
        TT = {x['code']: x['name'] for x in rows(f'{W}/{L3}_teams.csv')}
        if '-prem-' not in r['match_id'] and r['kickoff_time'] and 'friend' not in r['match_id']: CFX[r['match_id']] = (r['kickoff_time'][:10], *(TT.get(str(int(n(r[k])))) if r[k] else None for k in ('home_team', 'away_team')))
        if '-prem-' in r['match_id'] and r['home_team'] and r['away_team']:
            FX[(TT.get(str(int(n(r['home_team'])))), TT.get(str(int(n(r['away_team'])))))] = r['kickoff_time'][:10]

# ---------- reconcile scores ----------
N_ = {'Manchester City': 'Man City', 'Manchester United': 'Man Utd', 'Tottenham Hotspur': 'Spurs', 'Nottingham Forest': "Nott'm Forest", 'Newcastle United': 'Newcastle', 'Brighton & Hove Albion': 'Brighton', 'West Ham United': 'West Ham', 'Wolverhampton Wanderers': 'Wolves', 'Leeds United': 'Leeds', 'Leicester City': 'Leicester'}
fixed, checked = [], 0
HIST = {}
for y0 in range(2012, 2027):
    y = f'{y0}-{str(y0+1)[2:]}'; p = get(f'{OF}/{y}/en.1.json', f'of_{y}.json', y0 == 2026)
    if not p: continue
    out = []
    for x in json.load(open(p))['matches']:
        sc = x.get('score'); ft = sc.get('ft') if isinstance(sc, dict) else sc
        if ft: out.append((x['date'], *(re.sub(r'(^AFC | FC$| AFC$)', '', x[k]) for k in ('team1', 'team2')), *ft))
    HIST[y] = sorted(out); s = f'{y0}-{y0+1}'
    if s in S:
        R = {(r['h'], r['a']): r for r in S[s]}
        for d, h, a, x1, x2 in out:
            k = tuple('Ipswich' if s == L1 and t == 'Ipswich Town' else N_.get(t, t) for t in (h, a)); r = R.get(k)
            if not r: print('WARN no stats row', s, k); continue
            checked += 1
            if (int(n(r['home_score'])), int(n(r['away_score']))) != (x1, x2):
                fixed.append([s, *k, d]); r['home_score'], r['away_score'] = str(x1), str(x2)
print('reconciled', checked, 'corrected', len(fixed))

# ---------- team helpers ----------
def g(s, t, k=None):
    o = []
    for r in S[s]:
        for me, op, v in (('home', 'away', 'H'), ('away', 'home', 'A')):
            if r[me[0]] == t: o.append(dict(d=r['d'], v=v, o=r[op[0]], r=r, me=me, op=op, gf=int(n(r[me+'_score'])), ga=int(n(r[op+'_score'])), x=n(r[me+'_expected_goals_xg']), xa=n(r[op+'_expected_goals_xg'])))
    return o[:k] if k else o
P3 = lambda m: 3*(m['gf'] > m['ga'])+(m['gf'] == m['ga'])
av = lambda L, f: sum(map(f, L))/len(L) if L else float('nan')
F_ = lambda k: (lambda m: n(m['r'][m['me']+'_'+k])); A_ = lambda k: (lambda m: n(m['r'][m['op']+'_'+k]))
xd = lambda m: m['x']-m['xa']; sd = lambda m: F_('xg_set_play')(m)-A_('xg_set_play')(m)
TE = {s: sorted({r['h'] for r in S[s]}) for s in SS}
KT = {t: len(g(L3, t)) for t in TE[L3]}; NG = max(KT.values())
TM = [  # key, label, group, fn, higher is better, decimals
 ('x', 'xG created', 'Attack', lambda m: m['x'], 1, 2), ('op', 'Open-play xG', 'Attack', F_('xg_open_play'), 1, 2), ('sh', 'Shots', 'Attack', F_('total_shots'), 1, 1), ('bc', 'Big chances', 'Attack', F_('big_chances'), 1, 1), ('tb', 'Touches in the box', 'Attack', F_('touches_in_opposition_box'), 1, 1),
 ('xa', 'xG conceded', 'Defence', lambda m: m['xa'], 0, 2), ('opa', 'Open-play xG conceded', 'Defence', A_('xg_open_play'), 0, 2), ('sha', 'Shots allowed', 'Defence', A_('total_shots'), 0, 1), ('bca', 'Big chances allowed', 'Defence', A_('big_chances'), 0, 1), ('tba', 'Box touches allowed', 'Defence', A_('touches_in_opposition_box'), 0, 1),
 ('sp', 'Set-piece xG', 'Set pieces', F_('xg_set_play'), 1, 2), ('spa', 'Set-piece xG conceded', 'Set pieces', A_('xg_set_play'), 0, 2), ('co', 'Corners won', 'Set pieces', F_('corners'), 1, 1), ('coa', 'Corners conceded', 'Set pieces', A_('corners'), 0, 1),
 ('po', 'Possession %', 'Control', F_('possession'), 1, 1), ('oh', 'Passes in their half', 'Control', F_('opposition_half'), 1, 0), ('oha', 'Passes allowed in own half', 'Control', A_('opposition_half'), 0, 0), ('du', 'Duels won %', 'Control', lambda m: 100*F_('duels_won')(m)/max(1, F_('duels_won')(m)+A_('duels_won')(m)), 1, 1), ('ae', 'Aerials won %', 'Control', lambda m: 100*F_('aerial_duels_won')(m)/max(1, F_('aerial_duels_won')(m)+A_('aerial_duels_won')(m)), 1, 1)]

slug = lambda s: re.sub(r'[^a-z]', '', s.lower().translate(str.maketrans('øéöáćšžíóúüñçãâêô', 'oeoacsziouuncaaeo')))
LGE = dict(n=NG, updated=D.date.today().isoformat(), last=max(r['d'] for r in S[L3]), fixed=len(fixed), checked=checked, games=sum(map(len, S.values())))
LGE['tm'] = [[k, lb, gr, hi, dc] for k, lb, gr, _, hi, dc in TM]
val = {s: {t: {k: av(g(s, t, KT.get(t, NG)), f) for k, _, _, f, _, _ in TM} for t in TE[s]} for s in SS}
LGE['tv'] = {t: [[r2(val[s][t][k], dc+1) if t in TE[s] else None for s in SS] for k, _, _, _, _, dc in TM] for t in TE[L3]}
LGE['tr'] = {t: [[sorted(TE[s], key=lambda u: val[s][u][k], reverse=bool(hi)).index(t)+1 if t in TE[s] else None for s in SS] for k, _, _, _, hi, _ in TM] for t in TE[L3]}
LGE['clubs'] = []
for t in TE[L3]:
    a = g(L3, t); u = g(L2, t) if t in TE[L2] else []; b = u[:len(a)]
    com = set(TE[L2]) & set(TE[L3]); q = {(m['v'], m['o']): m for m in u}; c = [m for m in a if (m['v'], m['o']) in q]
    LGE['clubs'].append(dict(t=t, id=slug(t), p=len(a), w=sum(m['gf'] > m['ga'] for m in a), dr=sum(m['gf'] == m['ga'] for m in a), l=sum(m['gf'] < m['ga'] for m in a), gd=sum(m['gf']-m['ga'] for m in a), pts=sum(map(P3, a)), x=r2(av(a, lambda m: m['x'])), xa=r2(av(a, lambda m: m['xa'])), set=r2(av(a, sd)),
      l_pts=sum(map(P3, b)) if b else None, lx=r2(av(b, lambda m: m['x'])) if b else None, lxa=r2(av(b, lambda m: m['xa'])) if b else None, lset=r2(av(b, sd)) if b else None,
      form=[('W' if m['gf'] > m['ga'] else 'D' if m['gf'] == m['ga'] else 'L') for m in a[-5:]], same=[len(c), sum(map(P3, c)), sum(P3(q[(m['v'], m['o'])]) for m in c), r2(av(c, xd)), r2(av([q[(m['v'], m['o'])] for m in c], xd))] if c else None))
LGE['clubs'].sort(key=lambda c: (-c['pts'], -c['gd']))
LGE['roll'] = {}
for t in TE[L3]:
    LGE['roll'][t] = [[r2(av(a[max(0, i-9):i+1], xd)) for i in range(4, len(a))] if t in TE[s] else None for s in SS for a in [g(s, t) if t in TE[s] else []]]
LGE['tier'] = {}
for t in TE[L3]:
    for s in (L3, L2):
        if t not in TE[s]: continue
        pp = {u: sum(map(P3, g(s, u, NG))) for u in TE[s]}; top = sorted(pp, key=lambda u: -pp[u])[:8]; f = g(s, t, KT[t]); u = [m for m in f if m['o'] in top]; w = [m for m in f if m['o'] not in top]
        LGE['tier'].setdefault(t, []).append([s, sum(map(P3, u)), 3*len(u), r2(av(u, xd)), sum(map(P3, w)), 3*len(w), r2(av(w, xd))])
LGE['lead'] = []; LGE['halves'] = {}
for y, M in HIST.items():
    if len(M) < 380: continue
    t = {}
    for d, h, a, x1, x2 in M:
        for u, p, q in ((h, x1, x2), (a, x2, x1)): t.setdefault(N_.get(u, u), []).append((3*(p > q)+(p == q), p-q))
    k = sorted(t, key=lambda u: (-sum(p for p, _ in t[u][:NG]), -sum(q for _, q in t[u][:NG]))); ch = max(t, key=lambda u: (sum(p for p, _ in t[u]), sum(q for _, q in t[u])))
    pt = lambda u: sum(p for p, _ in t[u][:NG])
    LGE['lead'].append([y, k[0], pt(k[0])-pt(k[1]), ch, sum(p for p, _ in t[ch])])
    if y >= '2022':
        for u in t: LGE['halves'].setdefault(u, []).append([y, r2(pt(u)/NG), r2(sum(p for p, _ in t[u][NG:])/max(1, 38-NG))])

# ---------- projection ----------
# Opponent-adjusted xG ratings, 120-day half-life, six matches' weight on last season shrunk 40% to average.
# Settings were chosen on 2024/25 and 2025/26 and then tested once on 2026/27. See the Method page.
KP, HL, SH, RHO, HM, PRO = 6, 120, .6, -.05, 1.12, (.82, 1.22)
dd = lambda x: D.date.fromisoformat(x).toordinal()
ms = lambda s: [(r['d'], r['h'], r['a'], int(n(r['home_score'])), int(n(r['away_score'])), n(r['home_expected_goals_xg']), n(r['away_expected_goals_xg'])) for r in S[s]]
MT = {s: ms(s) for s in SS}; MT['prev'] = [(d, N_.get(a, a), N_.get(b, b), x, y, x, y) for d, a, b, x, y in HIST['2023-24']]; BEF = {L1: 'prev', L2: L1, L3: L2}
def pri(M):
    T, b = {}, sum(m[5]+m[6] for m in M)/(2*len(M))
    for m in M: T.setdefault(m[1], []).append((m[5], m[6])); T.setdefault(m[2], []).append((m[6], m[5]))
    return {t: (1+SH*(sum(x for x, _ in v)/len(v)/b-1), 1+SH*(sum(y for _, y in v)/len(v)/b-1)) for t, v in T.items()}
def ratings(s, day):
    P = pri(MT[BEF[s]]); H = [m for m in MT[s] if m[0] < day]; ts = {m[1] for m in MT[s]}; b = sum(m[5]+m[6] for m in H)/(2*len(H)); R = {t: (1, 1) for t in ts}
    for _ in range(3):
        A_r = {t: [KP*P.get(t, PRO)[0], KP*P.get(t, PRO)[1], KP] for t in ts}
        for m in H:
            z = .5**((dd(day)-dd(m[0]))/HL)
            for t, o, x, y, h in ((m[1], m[2], m[5]/b, m[6]/b, HM), (m[2], m[1], m[6]/b, m[5]/b, 1/HM)):
                A_r[t][0] += z*x/(R[o][1]*h); A_r[t][1] += z*y/(R[o][0]/h); A_r[t][2] += z
        R = {t: (v[0]/v[2], v[1]/v[2]) for t, v in A_r.items()}
    return R, b
FAC = [math.factorial(i) for i in range(9)]
def grid(l1, l2):
    p = [math.exp(-l1)*l1**i/FAC[i] for i in range(9)]; q = [math.exp(-l2)*l2**i/FAC[i] for i in range(9)]; G = [[a*b for b in q] for a in p]
    G[0][0] *= 1-l1*l2*RHO; G[0][1] *= 1+l1*RHO; G[1][0] *= 1+l2*RHO; G[1][1] *= 1-RHO; z = sum(map(sum, G)); return [[v/z for v in r] for r in G]
def wdl(l1, l2): G = grid(l1, l2); w = sum(G[i][j] for i in range(9) for j in range(i)); d = sum(G[i][i] for i in range(9)); return w, d, 1-w-d
def simulate(s, day, N=10000, seed=7):
    R, b = ratings(s, day); H = [m for m in MT[s] if m[0] < day]; pl = {(m[1], m[2]) for m in H}; ts = sorted(R); pts = {t: 0 for t in ts}; gd = dict(pts)
    for m in H:
        for t, x, y in ((m[1], m[3], m[4]), (m[2], m[4], m[3])): pts[t] += 3*(x > y)+(x == y); gd[t] += x-y
    rem = [(h, a) for h in ts for a in ts if h != a and (h, a) not in pl]; rnd = random.Random(seed); tab = {}
    def pr(l1, l2):
        k = (round(l1*20), round(l2*20))
        if k not in tab: tab[k] = wdl(max(.05, k[0]/20), max(.05, k[1]/20))
        return tab[k]
    win = {t: 0 for t in ts}; t4 = dict(win); dn = dict(win); fin = {t: [] for t in ts}
    for _ in range(N):
        e = {t: (R[t][0]*math.exp(rnd.gauss(0, .1)), R[t][1]*math.exp(rnd.gauss(0, .1))) for t in ts}; p = {t: pts[t]+gd[t]*.001+rnd.random()*.02 for t in ts}
        for h, a in rem:
            w, d, _l = pr(b*e[h][0]*e[a][1]*HM, b*e[a][0]*e[h][1]/HM); u = rnd.random()
            if u < w: p[h] += 3
            elif u < w+d: p[h] += 1; p[a] += 1
            else: p[a] += 3
        o = sorted(p, key=lambda t: -p[t]); win[o[0]] += 1
        for t in o[:4]: t4[t] += 1
        for t in o[17:]: dn[t] += 1
        for t in p: fin[t].append(round(p[t]-gd[t]*.001))
    out = {}
    for t in ts: v = sorted(fin[t]); out[t] = [r2(100*win[t]/N, 1), r2(100*t4[t]/N, 1), r2(100*dn[t]/N, 1), v[int(.1*N)], v[N//2], v[int(.9*N)]]
    return out, R, b, rem
nextday = (D.date.fromisoformat(LGE['last'])+D.timedelta(1)).isoformat()
SIMR, RT, BB, REM = simulate(L3, nextday); LGE['sim'] = SIMR; LGE['rt'] = {t: [r2(v[0]), r2(v[1])] for t, v in RT.items()}
# what the same method said at this stage in the two earlier seasons
LGE['past'] = []
for s in (L1, L2):
    day = sorted(m[0] for m in MT[s])[NG*10-1]; day = (D.date.fromisoformat(day)+D.timedelta(1)).isoformat(); o, *_ = simulate(s, day, 4000); real = {t: sum(map(P3, g(s, t))) for t in TE[s]}
    top = sorted(o, key=lambda t: -o[t][0])[:3]; LGE['past'].append([s, [[t, o[t][0], o[t][4], real[t]] for t in top], sum(o[t][3] <= real[t] <= o[t][5] for t in o), r2(sum(abs(o[t][4]-real[t]) for t in o)/20, 1)])
# running score of the match model this season, each match predicted using only earlier ones
hist = []; bl = []; BS = (.42, .253, .327); cache = {}
for m in MT[L3]:
    if m[0] not in cache: cache[m[0]] = ratings(L3, m[0]) if sum(x[0] < m[0] for x in MT[L3]) >= 60 else None
    if cache[m[0]]:
        R_, b_ = cache[m[0]]; p = wdl(b_*R_[m[1]][0]*R_[m[2]][1]*HM, b_*R_[m[2]][0]*R_[m[1]][1]/HM); i = 0 if m[3] > m[4] else 1 if m[3] == m[4] else 2; hist.append(-math.log(p[i])); bl.append(-math.log(BS[i]))
LGE['score'] = [len(hist), r2(sum(hist)/len(hist), 3), r2(sum(bl)/len(bl), 3)]
# title odds through the season
LGE['odds'] = []
days = sorted({m[0] for m in MT[L3]})
for k in range(6, NG+1, 2):
    day = (D.date.fromisoformat(sorted(m[0] for m in MT[L3])[min(k*10, len(MT[L3]))-1])+D.timedelta(1)).isoformat(); o, *_ = simulate(L3, day, 2500); LGE['odds'].append([k, {t: v[0] for t, v in o.items() if v[0] >= 1}])
LGE['rem'] = []
for h, a in REM:
    l1, l2 = BB*RT[h][0]*RT[a][1]*HM, BB*RT[a][0]*RT[h][1]/HM; w, d, l = wdl(l1, l2); LGE['rem'].append([h, a, FX.get((h, a), ''), round(100*w), round(100*d), round(l1, 2), round(l2, 2)])
LGE['rem'].sort(key=lambda r: r[2] or '9')

# ---------- players ----------
KEY = ['goals', 'assists', 'xg', 'xa', 'total_shots', 'chances_created', 'touches_opposition_box', 'final_third_passes', 'touches', 'accurate_passes', 'accurate_crosses', 'recoveries', 'interceptions', 'clearances', 'blocks', 'dribbled_past', 'duels_won', 'duels_lost', 'aerial_duels_won', 'xgot_faced', 'goals_conceded', 'goals_prevented', 'saves', 'gk_accurate_passes', 'distance_covered', 'number_of_sprints']
A = {}
for s in SS:
    lg = {r['match_id']: r for r in S[s]}; seen = {}
    for r in PM[s]:
        p = PL[s].get(r['player_id']); m = lg.get(r['match_id']); e = EXTRA[s].get(r['match_id'])
        if not p or not (m or e) or n(r['minutes_played']) <= 0: continue
        seen[(r['player_id'], r['match_id'])] = dict({k: n(r.get(k)) for k in KEY}, min=n(r['minutes_played']), st=n(r.get('start_min')), code=p['player_code'], nm=p['web_name'], team=p.get('team_code'), pos=p['position'], d=(m or e)['d'], h=m and m['h'], a=m and m['a'], lg=bool(m), mid=r['match_id'])
    A[s] = sorted(seen.values(), key=lambda r: r['d'])
IDX = {s: {t: {m['r']['match_id']: i for i, m in enumerate(g(s, t))} for t in TE[s]} for s in SS}
LG = {s: [r for r in A[s] if r['lg']] for s in SS}
F = {s: [r for r in LG[s] if max(IDX[s][r['h']][r['mid']], IDX[s][r['a']][r['mid']]) < NG] for s in SS}
mins = lambda L: sum(r['min'] for r in L)
p90 = lambda L, k: sum(r[k] for r in L)/mins(L)*90
PMET = [('ga', 'Goals + assists', 2, lambda L: p90(L, 'goals')+p90(L, 'assists')), ('xi', 'xG + xA', 2, lambda L: p90(L, 'xg')+p90(L, 'xa')), ('sh', 'Shots', 1, lambda L: p90(L, 'total_shots')), ('cc', 'Chances created', 1, lambda L: p90(L, 'chances_created')), ('tb', 'Touches in the box', 1, lambda L: p90(L, 'touches_opposition_box')), ('f3', 'Passes into final third', 1, lambda L: p90(L, 'final_third_passes')), ('to', 'Touches', 0, lambda L: p90(L, 'touches')), ('re', 'Recoveries', 1, lambda L: p90(L, 'recoveries')), ('in', 'Interceptions', 1, lambda L: p90(L, 'interceptions')), ('cl', 'Clearances', 1, lambda L: p90(L, 'clearances')), ('du', 'Duels won %', 0, lambda L: 100*sum(r['duels_won'] for r in L)/max(1, sum(r['duels_won']+r['duels_lost'] for r in L))), ('ae', 'Aerials won', 1, lambda L: p90(L, 'aerial_duels_won'))]
MI = {m[0]: i for i, m in enumerate(PMET)}
def by(L):
    d = {}
    for r in L: d.setdefault(r['code'], []).append(r)
    return d
BY = {s: by(F[s]) for s in SS}; MINM = NG*45
vec = {s: {c: [f(L) for _, _, _, f in PMET] for c, L in BY[s].items() if mins(L) >= 400} for s in SS}
def role(s, c):
    L = BY[s][c]; p = L[-1]['pos']; v = vec[s][c]
    if p == 'Defender': return 'Centre-back' if p90(L, 'accurate_crosses') < .22 and v[MI['cc']] < .8 and v[MI['tb']] < 2.1 else 'Full-back'
    if p == 'Midfielder': return 'Central midfielder' if v[MI['tb']] < 3.3 and v[MI['f3']] >= 3 else 'Attacking midfielder or winger'
    return p
ROLE = {s: {c: role(s, c) for c in vec[s]} for s in SS}
ARS = '3'
OVR = {'Gabriel': 'Centre-back', 'Saliba': 'Centre-back', 'Konsa': 'Centre-back', 'Mosquera': 'Centre-back', 'White': 'Full-back', 'J.Timber': 'Full-back', 'Calafiori': 'Full-back', 'Hincapie': 'Full-back', 'Rice': 'Central midfielder', 'Bruno G.': 'Central midfielder', 'Zubimendi': 'Central midfielder', 'Lewis-Skelly': 'Central midfielder', 'Merino': 'Central midfielder', 'Ødegaard': 'Attacking midfielder or winger', 'Eze': 'Attacking midfielder or winger', 'Saka': 'Attacking midfielder or winger', 'Madueke': 'Attacking midfielder or winger', 'Tzolis': 'Attacking midfielder or winger', 'Dowman': 'Attacking midfielder or winger'}
for s in SS:
    for c in ROLE[s]:
        b = BY[s][c][-1]
        if str(b['team']) == '3' and b['nm'] in OVR: ROLE[s][c] = OVR[b['nm']]
KM = {'Centre-back': ['du', 'ae', 'in', 'cl', 'f3'], 'Full-back': ['xi', 'cc', 'f3', 're', 'du'], 'Central midfielder': ['xi', 'cc', 'f3', 're', 'du'], 'Attacking midfielder or winger': ['ga', 'xi', 'sh', 'cc', 'tb'], 'Forward': ['ga', 'xi', 'sh', 'tb', 'du']}
def pct(s, c, i, rl):
    q = [vec[s][d][i] for d in vec[s] if ROLE[s][d] == rl and mins(BY[s][d]) >= MINM and d != c]; v = vec[s][c][i]
    return round(100*(sum(x < v for x in q)+.5*sum(x == v for x in q))/len(q)) if q else None

TC = {str(r['code']): r['name'] for r in rows(f'{W}/{L3}_teams.csv')}; CT = {v: k for k, v in TC.items()}
def perm(a, b, i, N):
    f = PMET[i][3]; o = abs(f(b)-f(a)); z = a+b; c = 0
    for _ in range(N): random.shuffle(z); c += abs(f(z[:len(b)])-f(z[len(b):])) >= o-1e-12
    return c/N
LGE['pm'] = [[k, l, d] for k, l, d, _ in PMET]; LGE['km'] = KM
LGE['peers'] = [[BY[L3][c][-1]['nm'], TC.get(str(BY[L3][c][-1]['team']), ''), ROLE[L3][c], int(mins(BY[L3][c]))]+[r2(x) for x in vec[L3][c]] for c in vec[L3] if mins(BY[L3][c]) >= MINM and ROLE[L3][c] != 'Goalkeeper']
pc_ = {c: [BY[L3][c][-1]['nm'], TC.get(str(BY[L3][c][-1]['team']), '')] for c in vec[L3]}
# season goal-involvement projection: 70% xG+xA, 30% actual, last season counts as five matches
def gi(L): return .7*(p90(L, 'xg')+p90(L, 'xa'))+.3*(p90(L, 'goals')+p90(L, 'assists'))
def proj(s, c, L, ng):
    p = PREVP.get((s, c)); m = mins(L); r = gi(L); r = (r*m+p[0]*450)/(m+450) if p else (r*m+.18*270)/(m+270); last = sum(x['min'] for x in L[-6:])/90
    return sum(x['goals']+x['assists'] for x in L)+r*min(1, .5*m/90/ng+.5*last/6)*(38-ng)
PREVP = {}
for a, b in ((L1, L2), (L2, L3)):
    for c, L in by(LG[a]).items():
        if mins(L) >= 900: PREVP[(b, c)] = (gi(L),)
e1 = []; e2 = []
for c, L in BY[L2].items():
    if mins(L) >= 900 and L[-1]['pos'] in ('Midfielder', 'Forward'):
        f = sum(r['goals']+r['assists'] for r in LG[L2] if r['code'] == c); g0 = sum(r['goals']+r['assists'] for r in L); e1.append(abs(proj(L2, c, L, NG)-f)); e2.append(abs(g0*38/NG-f))
LGE['ptest'] = [len(e1), r2(sum(e1)/len(e1)), r2(sum(e2)/len(e2))]
CN = {'champions-league': 'Champions League', 'europa-league': 'Europa League', 'conference-league': 'Conference League', 'efl-cup': 'League Cup', 'fa-cup': 'FA Cup'}
ST = [('xG', 'expected_goals_xg', 2), ('Set-piece xG', 'xg_set_play', 2), ('Shots', 'total_shots', 0), ('Big chances', 'big_chances', 0), ('Touches in box', 'touches_in_opposition_box', 0), ('Possession %', 'possession', 0), ('Duels won', 'duels_won', 0), ('Corners', 'corners', 0)]
LGE['st'] = [[a, d] for a, _, d in ST]
BYL = by(A[L3]); BYG = by(LG[L3]); BYS = {s: by(LG[s]) for s in SS}
MIDX = {s: {} for s in SS}
for s in SS:
    for p in A[s]:
        if not p['lg']: MIDX[s].setdefault(p['mid'], []).append(p)
def build(ME):
    O = dict(t=ME, id=slug(ME)); code = CT[ME]; GA = g(L3, ME); k_ = len(GA); mids = [m['r']['match_id'] for m in GA]; q = {(m['v'], m['o']): m for m in (g(L2, ME) if ME in TE[L2] else [])}
    def mine(r): return str(r['team']) == code and (not r['lg'] or ME in (r['h'], r['a']))
    cur = {}
    for c, L in BYL.items():
        if any(mine(r) for r in L[-4:]): cur[c] = L[-1]['nm']
    O['players'] = []
    for c, nm in cur.items():
        L = [BY[s].get(c, []) for s in SS]; mi = [int(mins(x)) for x in L]; al = [r for r in BYL[c] if mine(r)]
        if mi[2] < 90 and mins(al) < 90: continue
        gk = al[-1]['pos'] == 'Goalkeeper'
        rl = 'Goalkeeper' if gk else (OVR.get(nm) if code == ARS else None) or ROLE[L3].get(c) or {'Defender': 'Full-back', 'Midfielder': 'Central midfielder'}.get(al[-1]['pos'], al[-1]['pos'])
        nmc = lambda x: '' if not x else 'same' if str(x[-1]['team']) == code else 'other'
        e = dict(id=slug(nm), n=nm, role=rl, m=mi, all=int(mins(al)), club=[nmc(x) for x in L], g=int(sum(r['goals'] for r in L[2])), a=int(sum(r['assists'] for r in L[2])))
        bym = {r['mid']: r for r in BYG.get(c, []) if mine(r)}
        if gk: e['gk'] = [[r2(sum(r[k] for r in x)) for k in ('goals_conceded', 'xgot_faced', 'goals_prevented', 'saves')] if x and y >= 450 else None for x, y in zip(L, mi)]; e['mins'] = [int(bym[i]['min']) if i in bym else 0 for i in mids]
        else:
            e['v'] = [[r2(f(x)) if y >= 400 else None for x, y in zip(L, mi)] for *_, f in PMET]
            e['pc'] = [[pct(s, c, i, rl) if c in vec[s] else None for s in (L2, L3)] for i in range(len(PMET))]
            ks = [MI[k] for k in KM.get(rl, [])]; lv = [[e['pc'][i][j] for i in ks] for j in (0, 1)]
            e['lvl'] = [round(sum(x)/len(x)) if x and None not in x else None for x in lv]
            e['sig'] = {PMET[i][0]: r2(perm(L[1], L[2], i, 1500 if code == ARS else 250), 3) for i in range(len(PMET))} if mi[1] >= 400 and mi[2] >= 400 else {}
            e['log'] = [[int(bym[i]['min']), r2(bym[i]['xg']+bym[i]['xa']), int(bym[i]['chances_created']), int(bym[i]['touches_opposition_box']), int(bym[i]['final_third_passes']), int(bym[i]['recoveries']), int(bym[i]['duels_won']), int(bym[i]['duels_lost']), int(bym[i]['touches']), int(bym[i]['goals']), int(bym[i]['assists'])] if i in bym else None for i in mids]
            if mi[2] >= 400 and rl != 'Centre-back': e['proj'] = r2(proj(L3, c, L[2], k_), 0)
            if c in vec[L3]:
                pool = [d for d in vec[L3] if ROLE[L3][d] == rl and d != c and mins(BY[L3][d]) >= MINM]
                if len(pool) > 5:
                    sdv = []
                    for i in range(1, len(PMET)): z = [vec[L3][d][i] for d in pool]; u = sum(z)/len(z); sdv.append(max(1e-6, math.sqrt(sum((x-u)**2 for x in z)/len(z))))
                    e['like'] = [pc_[d] for d in sorted(pool, key=lambda d: sum(((vec[L3][d][i]-vec[L3][c][i])/sdv[i-1])**2 for i in range(1, len(PMET))))[:3]]
        st = [i for i, x in enumerate(mids) if x in bym and bym[x]['st'] == 0 and bym[x]['min'] >= 30]; ns = [i for i in range(k_) if i not in st]
        e['wo'] = [[len(z), r2(av([GA[i] for i in z], lambda m: m['x'])) if z else None, r2(av([GA[i] for i in z], lambda m: m['xa'])) if z else None, r2(av([GA[i] for i in z], P3)) if z else None] for z in (st, ns)]
        O['players'].append(e)
    O['players'].sort(key=lambda p: -p['m'][2])
    rn = {p['n']: p['role'] for p in O['players']}; ox = lambda m: av([z for z in g(L3, m['o']) if z['o'] != ME], lambda z: z['x'])
    def xi(mid): return {r['nm'] for c in cur for r in BYG.get(c, []) if r['mid'] == mid and mine(r) and r['st'] == 0 and r['min'] >= 30}
    def combo(names):
        d = {}
        for m in GA:
            z = tuple(sorted(xi(m['r']['match_id']) & names))
            if len(z) >= 2: d.setdefault(z, []).append(m)
        return sorted([[' + '.join(z), len(L), r2(av(L, lambda m: m['x'])), r2(av(L, lambda m: m['xa'])), r2(av(L, P3)), r2(av(L, ox))] for z, L in d.items()], key=lambda r: -r[1])[:6]
    O['combo'] = [['Centre-backs', combo({a for a, b in rn.items() if b == 'Centre-back'})], ['Central midfield', combo({a for a, b in rn.items() if b == 'Central midfielder'})]]
    O['avg'] = [[r2(av(GA, F_(k))), r2(av(GA, A_(k)))] for _, k, _ in ST]; O['matches'] = []
    for i, m in enumerate(GA):
        l = q.get((m['v'], m['o'])); pr = [r for c in cur for r in BYG.get(c, []) if r['mid'] == mids[i] and mine(r)]
        cc = cache.get(m['d']); pv = None
        if cc: h, a = (ME, m['o']) if m['v'] == 'H' else (m['o'], ME); w, d, l_ = wdl(cc[1]*cc[0][h][0]*cc[0][a][1]*HM, cc[1]*cc[0][a][0]*cc[0][h][1]/HM); pv = [round(100*(w if m['v'] == 'H' else l_)), round(100*d)]
        O['matches'].append(dict(d=m['d'], c='PL', o=m['o'], v=m['v'], f=m['gf'], a=m['ga'], s=[[F_(k)(m), A_(k)(m)] for _, k, _ in ST], l=[l['gf'], l['ga'], l['x'], l['xa']] if l else None, ox=r2(ox(m)), pv=pv,
          p=[[r['nm'], int(r['min']), int(r['st']), r2(r['xg']), r2(r['xa']), int(r['touches']), int(r['chances_created']), int(r['recoveries']), int(r['duels_won']), int(r['duels_lost']), int(r['goals']), int(r['assists'])] for r in sorted(pr, key=lambda r: (r['st'], -r['min']))]))
    def opp(i, me, r):
        z = re.sub(r'^\d\d-\d\d-', '', i)
        for k in CN: z = z.replace(k+'-', '', 1) if z.startswith(k) else z
        z = z.split('-vs-'); nmz = re.sub(r'-\d{4}-\d\d-\d\d$', '', z[1 if me == 'home' else 0]).replace('-', ' ').title()
        return nmz.replace(' Fk', ' FK').replace(' Fc', ' FC').replace('Fc ', 'FC ').replace('Lask', 'LASK')
    def cup(s, i, r):
        """One cup or European match. The source sometimes swaps the two sides' team statistics, so check them against this club's own players."""
        ty = next((v for k, v in CN.items() if k in i), None)
        if not ty or ME not in (r['h'], r['a']) or not r['d']: return None
        me, op = ('home', 'away') if r['h'] == ME else ('away', 'home'); q = [p for p in MIDX[s].get(i, []) if str(p['team']) == code]
        sh = sum(p['total_shots'] for p in q); a, b = n(r.get(me+'_total_shots')), n(r.get(op+'_total_shots')); flip = len(q) >= 11 and sh > 0 and abs(sh-b) < abs(sh-a)
        if flip and s == L3: print('NOTE swapped sides corrected:', i)
        gf, ga = int(n(r[me+'_score'])), int(n(r[op+'_score']))
        if s == L3 and code == ARS and sum(p['goals'] for p in q) > gf: print('WARN score below the players\' goals:', i, gf, ga)
        x, y = (op, me) if flip else (me, op); has = n(r.get('home_expected_goals_xg'))+n(r.get('away_expected_goals_xg')) > 0
        return dict(id=i, d=r['d'], c=ty, o=r[op[0]] or opp(i, me, r), v='H' if me == 'home' else 'A', f=gf, a=ga, s=[[n(r.get(f'{x}_{k}')), n(r.get(f'{y}_{k}'))] for _, k, _ in ST] if has else None, l=None,
          p=[[p['nm'], int(p['min']), int(p['st']), r2(p['xg']), r2(p['xa']), int(p['touches']), int(p['chances_created']), int(p['recoveries']), int(p['duels_won']), int(p['duels_lost']), int(p['goals']), int(p['assists'])] for p in sorted(q, key=lambda p: (p['st'], -p['min']))] if len(q) >= 11 and has else None)
    ex3 = [m for m in (cup(L3, i, r) for i, r in EXTRA[L3].items()) if m]; O['matches'] += ex3
    eu = [m for m in sorted(ex3, key=lambda m: m['d']) if m['c'].endswith('League') and m['s']]; O['eu'] = None
    if eu:
        res = lambda L: [len(L), sum(m['f'] > m['a'] for m in L), sum(m['f'] == m['a'] for m in L), sum(m['f'] < m['a'] for m in L), r2(sum(m['s'][0][0]-m['s'][0][1] for m in L)/len(L))]
        la = [m for m in sorted((m for m in (cup(L2, i, r) for i, r in EXTRA[L2].items()) if m), key=lambda m: m['d']) if m['c'] == eu[-1]['c'] and m['s']][:len(eu)]
        O['eu'] = [eu[-1]['c'], res(eu), res(la) if code == ARS and len(la) == len(eu) and len(eu) <= 8 else None]
    done = {m['id'] for m in ex3}
    O['cupfx'] = sorted([v[0], next(c for k, c in CN.items() if k in i), (v[2] if v[1] == ME else v[1]) or opp(i, 'home' if v[1] == ME else 'away', None), 'H' if v[1] == ME else 'A'] for i, v in CFX.items() if ME in v[1:] and i not in done and v[0] > LGE['last'][:10] and any(k in i for k in CN))
    # three seasons, match by match, for the timeline: date, opponent, venue, goals, xG, set-piece xG, duels won %
    O['hist'] = []; hm = []
    for s in SS:
        L = g(s, ME) if ME in TE[s] else []; hm.append([m['r']['match_id'] for m in L]); du = next(f for k, _, _, f, _, _ in TM if k == 'du')
        O['hist'].append([[m['d'], m['o'], m['v'], m['gf'], m['ga'], r2(m['x']), r2(m['xa']), r2(F_('xg_set_play')(m)), r2(A_('xg_set_play')(m)), round(du(m))] for m in L])
    for p in O['players']:
        c = next(k for k, v in cur.items() if slug(v) == p['id']); p['h'] = []
        for s, ids in zip(SS, hm):
            z = {r['mid']: r for r in BYS[s].get(c, []) if str(r['team']) == code}
            p['h'].append([[int(z[i]['min']), r2(z[i]['xg']+z[i]['xa']), int(z[i]['touches_opposition_box']), int(z[i]['final_third_passes']), int(z[i]['recoveries']), int(z[i]['duels_won']), int(z[i]['duels_lost'])] if i in z else 0 for i in ids])
    O['matches'].sort(key=lambda m: m['d']); json.dump(O, open(f'{OUT}/{slug(ME)}.json', 'w'), ensure_ascii=False, separators=(',', ':')); return O
for t in TE[L3]: build(t)
json.dump(LGE, open(f'{OUT}/league.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('wrote', len(TE[L3]), 'clubs; league games', len(S[L3]), 'latest', LGE['last'])
