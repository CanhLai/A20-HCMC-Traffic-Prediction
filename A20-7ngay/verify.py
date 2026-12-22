"""Tại thư mục gốc, dùng python verify.py hoặc python verify.py tv1_data/release"""
import csv, json, math, sys
from pathlib import Path
from collections import Counter
from shared.contract import VERSION, FEATURE_PROFILE, SPLITS, MODES, EDGE_COLS, DATA_COLS, features, when

def rows(path,cols):
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        assert reader.fieldnames==cols,(path,cols,reader.fieldnames)
        for rec in reader:
            assert None not in rec and None not in rec.values(),(path,reader.line_num)
            yield rec

def check(folder):
    m=json.loads((folder/'manifest.json').read_text(encoding='utf-8-sig'))
    version=m['network_version']
    assert version and m['schema']==VERSION and m['source']=='synthetic' and m.get('feature_profile')==FEATURE_PROFILE, 'manifest không khớp DK7.2/geometry_core'
    assert isinstance(m['fixture'],bool)
    if folder.resolve() != Path('sample').resolve():
        assert m['fixture'] is False and version!='fixture-1','Cấm dùng sample như bản bàn giao'
    ed={}
    for e in rows(folder/'edges.csv',EDGE_COLS):
        k=e['edge_id']
        assert k and k not in ed and e['network_version']==version,k
        assert e['area'] in ('A','B') and -90<=float(e['mid_lat'])<=90 and -180<=float(e['mid_lon'])<=180,k
        assert all(not e[q] or 0<float(e[q])<math.inf for q in ('lanes','maxspeed_kmh')),k
        features(e,'motorcycle','2026-01-01T00:00:00+07:00')
        ed[k]=e
    counts=Counter();modes=set();runs={};pairs={};seen=set();dates={};last=None;routes={}
    for line,r in enumerate(rows(folder/'traversals.csv',DATA_COLS),2):
        s,run,p,mode,rid=(r[k] for k in ('split','run_id','pair_id','mode','route_id'))
        key=(p,rid)
        assert all(key) and run and s in SPLITS and mode in MODES and r['network_version']==version,line
        assert run not in runs or runs[run]==s,('run_id trùng tập',run)
        runs[run]=s
        dep=when(r['depart_at']);ent=when(r['entered_at'])
        assert pairs.setdefault(p,(s,run,mode,dep))==(s,run,mode,dep),('pair_id không đồng nhất',line)
        if s not in ('test_area','stress'):
            assert dates.setdefault(dep.date(),s)==s,('Ngày A trùng giữa các tập',dep)
        k=r['edge_id']
        assert k in ed and (ed[k]['area']=='B')==(s=='test_area'),('Sai vùng hoặc mã đoạn',line,k)
        t=float(r['travel_s']);h=float(r['heavy_s'])
        assert math.isfinite(t) and t>0 and 0<=h<=t,('Sai nhãn',line)
        if key!=last:
            assert key not in seen,('Các dòng cùng tuyến phải đặt liền nhau',key)
            seen.add(key);expected=dep.timestamp();seq=0;last=key
            routes.setdefault(p,set()).add(rid)
        assert int(r['seq'])==seq and abs(ent.timestamp()-expected)<.11,('Sai thứ tự hoặc giờ vào',line)
        expected=ent.timestamp()+t; seq+=1
        counts[s]+=1;modes.add(mode)
    assert set(counts)==set(SPLITS) and modes==set(MODES),(counts,modes)
    windows={s:[d for d,v in dates.items() if v==s] for s in ['train','val','cal','test_time']}
    for a,b in zip(list(windows),list(windows)[1:]):
        assert max(windows[a])<min(windows[b]),('Sai thứ tự ngày',a,b)
    assert all('R0' in rs and 1<=len(rs)<=3 for rs in routes.values()),'Mỗi cặp cần R0 và tối đa 3 tuyến'
    print('OK',folder,'fixture=',m['fixture'],'edges=',len(ed),'rows=',sum(counts.values()),'pairs=',len(pairs))
    print(dict(counts))
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Không dùng python -O')
    check(Path(sys.argv[1] if len(sys.argv)>1 else 'sample'))
