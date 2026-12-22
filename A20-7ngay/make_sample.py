"""Chỉ sinh dữ liệu MẪU cho ghép nhóm. Mạng và các giá trị đều giả."""
import csv,json,math,random
from datetime import datetime,timedelta
from pathlib import Path
from shared.contract import VERSION,EDGE_COLS,DATA_COLS,MODES,mock_predict
root=Path(__file__).resolve().parent/'sample'
root.mkdir(exist_ok=True)
rng=random.Random(120)
edges={}; routes={}
for area,lat,lon in [('A',10.800,106.680),('B',10.850,106.740)]:

    for tag,num in [('s',1),('a',5),('b',6),('t',1)]:
        for i in range(num):
            eid=f"{area}{tag}{i}"
            road='primary' if tag=='a' else ('secondary' if tag=='b' else 'tertiary')
            edges[eid]=dict(network_version='fixture-1',area=area,edge_id=eid,
                length_m=rng.randint(480,850),mid_lat=round(lat+0.001*i,6),mid_lon=round(lon+.002*i+{"s":0,"a":.001,"b":.002,"t":.003}[tag],6),
                road_class=road,lanes=None if i==1 else (3 if tag=='a' else 2),
                maxspeed_kmh=None if i==2 else (50 if tag=='a' else 40))
    routes[area]={f"R{j}":[area+'s0']+[area+tag+str(i) for i in range(num)]+[area+'t0'] for j,(tag,num) in enumerate([('a',5),('b',6)])}
with (root/'edges.csv').open('w',encoding='utf-8',newline='') as fp:
    writer=csv.DictWriter(fp,fieldnames=EDGE_COLS);writer.writeheader();writer.writerows(edges.values())
n=0
with (root/'traversals.csv').open('w',encoding='utf-8',newline='') as fp:
    w=csv.writer(fp);w.writerow(DATA_COLS)
    for day in range(24):
        split='train' if day<14 else 'val' if day<17 else 'cal' if day<19 else 'test_time' if day<21 else 'test_area' if day<23 else 'stress'
        area='B' if split=='test_area' else 'A'
        run=f"demo_{day:02d}";daily=rng.uniform(.85,1.18)
        for minute in [390,420,450,480,660,780,960,990,1020,1050,1080,1140]:
            dep=datetime.fromisoformat('2026-01-05T00:00:00+07:00')+timedelta(days=day,minutes=minute)
            for mode in MODES:
                pair=f"{run}_{minute}_{mode}"
                for rid,seq in routes[area].items():
                    t=dep
                    for j,eid in enumerate(seq):
                        e=edges[eid];ff=(9.3 if mode=='motorcycle' else 9.9)*(1 if e['road_class']=='primary' else .91)
                        u=t.hour*60+t.minute
                        busy=max(math.exp(-((u-450)/59)**2),math.exp(-((u-1050)/72)**2))
                        load=daily*busy*(1.05 if eid[1]=='a' else .65)*(.79 if t.weekday()>=5 else 1)
                        if split=='stress' and eid[1]=='b':load+=.75
                        ratio=min(1,max(.16,rng.gauss(.94-.64*load,.095)))
                        sec=round(e['length_m']/(ff*ratio))
                        jam=sec if ratio<=.40 else 0
                        w.writerow(['fixture-1',run,split,pair,mode,dep.isoformat(),rid,j,eid,t.isoformat(),sec,jam])
                        n+=1;t+=timedelta(seconds=sec)
print(n,"lượt qua đoạn")
def save(name,obj):
    (root/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
request=dict(schema=VERSION,network_version='fixture-1',as_of='2026-01-05T16:45:00+07:00',
    mode='motorcycle',reference='R0',edges={k:v for k,v in edges.items() if v['area']=='A'},
    routes=[dict(route_id=k,edge_ids=v) for k,v in routes['A'].items()])
save('request.json',request);save('expected.json',mock_predict(request))
save('manifest.json',dict(fixture=True,seed=120,feature_profile='geometry_core',network_version='fixture-1',schema=VERSION,source='synthetic',
    note='Dữ liệu giả kiểm thử. Nhãn chậm đơn giản theo tốc độ đoạn, không dùng công bố.'))
