import sys, unittest
from pathlib import Path
import numpy as np, pandas as pd
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'ml/gate02'))
from benchmark import load,forecast,metrics,BOUND
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.d=load(); cls.p=pd.read_csv(ROOT/'ml/gate02/reports/timeseries_test_predictions.csv',dtype={'trip_id':str}); cls.f={x:10. for x in cls.d.od_pair_id.unique()}
 def test_boundaries(self):
  for i,s in enumerate(['train','validation','test']):
   z=self.d[self.d.split==s]; self.assertTrue((z.dt>=BOUND[i]).all() and (z.dt<BOUND[i+1]).all()); self.assertTrue(z.groupby('od_pair_id').week_start.nunique().eq([37,8,8][i]).all())
 def test_strict_availability_and_future_injection(self):
  target=self.d[self.d.split=='test'].iloc[[10]].copy(); t=target.dt.iloc[0]-pd.Timedelta(minutes=60); z=self.d[self.d.done<t].copy(); p=forecast(z,target,.05,self.f)
  event=z.iloc[[0]].copy(); event['trip_id']='injected'; event['od_pair_id']=target.od_pair_id.iloc[0]; event['travel_time_min']=99999.; event['done']=t
  p2=forecast(pd.concat([z,event]),target,.05,self.f); self.assertEqual(p.loc[p.horizon_min==60,'prediction'].iloc[0],p2.loc[p2.horizon_min==60,'prediction'].iloc[0])
  event['done']=t+pd.Timedelta(days=1); p3=forecast(pd.concat([z,event]),target,.05,self.f); np.testing.assert_array_equal(p.prediction,p3.prediction)
  times=pd.to_datetime(self.p.latest_completion,utc=True); cut=pd.to_datetime(self.p.prediction_time,utc=True); self.assertTrue((times.isna() | (times<cut)).all())
 def test_od_isolation(self):
  target=self.d[self.d.split=='test'].iloc[[0]]; z=self.d[self.d.done<target.dt.iloc[0]-pd.Timedelta(minutes=15)].copy(); p=forecast(z,target,.05,self.f); other=z.od_pair_id!=target.od_pair_id.iloc[0]; z.loc[other,'travel_time_min']=99999; p2=forecast(z,target,.05,self.f); np.testing.assert_array_equal(p.prediction,p2.prediction)
 def test_horizon(self):
  self.assertEqual(len(self.p),4*2312); self.assertEqual(self.p.trip_id.nunique(),2312); self.assertTrue(self.p.groupby('trip_id').horizon_min.nunique().eq(4).all()); lead=(pd.to_datetime(self.p.departure_utc,utc=True)-pd.to_datetime(self.p.prediction_time,utc=True)).dt.total_seconds()/60; np.testing.assert_array_equal(lead,self.p.horizon_min)
 def test_sparse_cold_start(self):
  target=self.d.iloc[[0]]; empty=self.d.iloc[0:0]; p=forecast(empty,target,.05,self.f); self.assertTrue((p.prediction==self.f[target.od_pair_id.iloc[0]]).all()); self.assertTrue((p.history_count==0).all())
 def test_deterministic(self):
  z=self.d.iloc[:200]; target=self.d.iloc[200:220]; pd.testing.assert_frame_equal(forecast(z,target,.05,self.f),forecast(z,target,.05,self.f))
 def test_metrics(self):
  p=self.p; actual=metrics(p); saved=pd.read_csv(ROOT/'ml/gate02/reports/timeseries_metrics.csv'); np.testing.assert_allclose(actual.mae_min,saved.mae_min,rtol=0,atol=1e-12); self.assertEqual(len(p),9248)
if __name__=='__main__': unittest.main(verbosity=2)
