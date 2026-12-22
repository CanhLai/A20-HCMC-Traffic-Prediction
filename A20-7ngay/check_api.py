"""Test đầu vào/đầu ra. Mặc định dùng dữ liệu giả. --model gọi predictor thật của TV2."""
import json,sys,os,copy,math
from pathlib import Path
from shared.contract import predict, VERSION, MODES, when, rollout
def check():
    req=json.loads(Path("sample/request.json").read_text(encoding="utf8"))
    expected=json.loads(Path("sample/expected.json").read_text(encoding="utf8"))
    model="--model" in sys.argv
    os.environ["DK_BACKEND"]="model" if model else "mock"
    first=predict(copy.deepcopy(req))
    if not model:assert first==expected
    for mode in MODES:
        for count in [0,1,2,3]:
            r=copy.deepcopy(req)
            r["mode"]=mode;r["as_of"]="2026-01-11T23:52:00+07:00"
            r["routes"]=r["routes"][:count]
            if count==3:
                r["routes"].append({"route_id":"R2","edge_ids":["As0","Aa0","Ab1","At0"]})
            res=predict(r)
            assert res["source"]==("synthetic" if model else "mock") and res["schema"]==VERSION
            assert res["advice"] is None and res["status"]==["unsupported","single_route","compare_only","compare_only"][count]
            assert len(res["results"])==count*3
            assert {(o['route_id'],o['lead_min']) for o in res['results']}=={(v['route_id'],h) for v in r['routes'] for h in (0,15,30)}
            for x in res['results']:
                dep=when(x["depart_at"]); arr=when(x["arrive_at"])
                assert (dep-when(r['as_of'])).total_seconds()==60*x['lead_min']
                assert abs((arr-dep).total_seconds()-x["travel_s"])<.01
                assert x['travel_s']>0 and 0<=x["heavy_s"]<=x["travel_s"]
                lo,hi=x['eta_low_s'],x['eta_high_s']
                assert (lo is None and hi is None) or (0<=lo<=x['travel_s']+.001 and x['travel_s']-.001<=hi)
    timestamps=[]
    rollout(req,lambda f: (timestamps.append(f['time_cos']) or (300,0)))
    assert not math.isclose(timestamps[0],timestamps[1])
    print("OK",os.environ['DK_BACKEND'],"8 ca gồm đổi ngày, 2 phương tiện, 0–3 tuyến. Đây chỉ là kiểm tra giao tiếp.")
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Không dùng python -O')
    check()
