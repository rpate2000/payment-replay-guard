import json, sqlite3
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
TOTAL, SEED, CHUNK = 6_000_000, 20261221, 100_000
WINDOWS, CHANNELS = [1, 5, 10, 15, 20, 30], ['Wire', 'ACH', 'Instant']
rng = np.random.Generator(np.random.PCG64(SEED))
db = sqlite3.connect(':memory:')
db.execute('CREATE TABLE evidence(channel TEXT,minutes INTEGER,score INTEGER,is_replay INTEGER,n INTEGER, PRIMARY KEY(channel,minutes,score,is_replay)) WITHOUT ROWID')
upsert = 'INSERT INTO evidence VALUES (?,?,?,?,?) ON CONFLICT DO UPDATE SET n=n+excluded.n'
oracle = {(k,w):np.zeros(5,dtype=np.int64) for k in ['All',*CHANNELS] for w in WINDOWS}
samples={}
for offset in range(0,TOTAL,CHUNK):
    rail = rng.choice(3,CHUNK,p=[.28,.52,.20])
    replay = rng.random(CHUNK)<np.array([.048,.032,.071])[rail]
    minutes = np.where(replay,rng.integers(1,24,CHUNK),rng.integers(1,61,CHUNK))
    score = np.where(replay,rng.integers(68,101,CHUNK),rng.integers(15,96,CHUNK))
    key = (((rail*61+minutes)*101+score)*2+replay)
    counts=np.bincount(key)
    def rows():
        for i in np.flatnonzero(counts):
            a,t=divmod(int(i),2)
            a,s=divmod(a,101)
            c,m=divmod(a,61)
            yield CHANNELS[c],m,s,t,int(counts[i])
    db.executemany(upsert, rows())
    for c,k in enumerate(['All',*CHANNELS],start=-1):
        scope=np.ones(CHUNK,dtype=bool) if c==-1 else rail==c
        for w in WINDOWS:
            held=(minutes<=w)&(score>=80)
            oracle[k,w]+=[scope.sum(),(scope&replay).sum(),(scope&replay&held).sum(),(scope&~replay&held).sum(),(scope&replay&~held).sum()]
    if not offset:
        for c,k in enumerate(CHANNELS):
            samples[k]=[]
            for mask in [replay&(minutes<=10)&(score>=80), ~replay&(minutes<=10)&(score>=80), replay&(minutes>10)&(minutes<=30)&(score>=80), ~replay&(minutes>10)&(minutes<=30)&(score>=80)]:
                j=int(np.flatnonzero((rail==c)&mask)[0])
                samples[k].append({'id':f'P-{j+1:07d}','channel':k,'minutes':int(minutes[j]),'score':int(score[j]),'duplicate':bool(replay[j])})
sql=(ROOT/'audit.sql').read_text()
db.row_factory=sqlite3.Row
results=[dict(row) for row in db.execute(sql)]
assert len(results)==24
for row in results:
    expected=oracle[row['cohort'],row['window']].tolist()
    assert list(row.values())[2:]==expected,(row,expected)
    assert row['true_holds']+row['missed_replays']==row['replays']
for w in WINDOWS:
    window=[row for row in results if row['window']==w]
    for field in ['events','replays','true_holds','false_holds','missed_replays']:
        assert window[0][field]==sum(r[field] for r in window[1:])
assert db.execute('SELECT SUM(n) FROM evidence').fetchone()[0]==TOTAL
assert all(e['id'] not in {q['id'] for k,arr in samples.items() if k!=e['channel'] for q in arr} for arr in samples.values() for e in arr)
payload={'schema_version':1,'seed':SEED,'event_count':TOTAL,'baseline_window':10,'score_floor':80,'windows':WINDOWS,'cohorts':['All',*CHANNELS],'results':results,'samples':samples}
(ROOT/'decisions.json').write_text(json.dumps(payload,indent=2)+'\n')
(ROOT/'explain.txt').write_text('\n'.join(' | '.join(map(str,row)) for row in db.execute('EXPLAIN QUERY PLAN '+sql))+'\n')
print('Verified 24 SQLite rows against independent NumPy raw masks; all rail totals and conservation reconciled.')
print([row for row in results if row['cohort']=='All'])
