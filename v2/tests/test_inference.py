import sys,unittest,tempfile,os
from unittest.mock import patch
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd,numpy as np
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'inference/src'))
from eta_service import ETAService,InferenceError,OD
class TestInference(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.s=ETAService()
 def test_all_ods_and_fitted_schema(self):
  self.assertEqual(set(self.s.model.od),set(OD))
  for od in OD:
   p=self.s.predict(od,'2014-05-13T08:00:00+01:00',30); self.assertGreater(p['predicted_travel_time_min'],0); self.assertEqual(p['dataset_version'],'porto-od-v2.0.0'); self.assertIn(p['coverage']['kind'],['time_bin','od_fallback'])
 def test_all_ods_all_horizons_without_workspace(self):
  with patch.dict(os.environ, {'PORTO_WORKSPACE': str(ROOT / 'nonexistent-test-workspace')}):
   svc=ETAService()
   for od in OD:
    results=[svc.predict(od,'2026-11-18T08:00:00+00:00',h) for h in (15,30,45,60)]
    self.assertEqual(len({p['predicted_travel_time_min'] for p in results}),1)
    self.assertEqual(len({p['prediction_time_utc'] for p in results}),4)
 def test_dst_and_time_zone(self):
  a=self.s.predict('OD_MAIN','2014-10-26T01:30:00+01:00',30); b=self.s.predict('OD_MAIN','2014-10-26T01:30:00+00:00',30); self.assertNotEqual(a['prediction_time_utc'],b['prediction_time_utc']); self.assertEqual(a['predicted_travel_time_min'],b['predicted_travel_time_min'])
  c=self.s.predict('OD_MAIN','2014-07-01T07:00:00Z',30); d=self.s.predict('OD_MAIN','2014-07-01T08:00:00+01:00',30); self.assertEqual(c,d)
  with self.assertRaises(ValueError): self.s.predict('OD_MAIN',datetime(2014,3,30,1,30,tzinfo=ZoneInfo('Europe/Lisbon')),30)
 def test_bad_od_datetime_and_horizon(self):
  with self.assertRaises(ValueError): self.s.predict('BAD','2014-05-14T08:00:00+01:00',30)
  for dt in ['invalid','2014-05-14T08:00:00',None]:
   with self.assertRaises(ValueError): self.s.predict('OD_MAIN',dt,30)
  for h in [0,20,True,'30']:
   with self.assertRaises(ValueError): self.s.predict('OD_MAIN','2014-05-14T08:00:00+01:00',h)
  for h in [15,30,45,60]: self.assertEqual(self.s.predict('OD_MAIN','2014-05-14T08:00:00+01:00',h)['horizon_min'],h)
 def test_reproducibility_and_horizon(self):
  p=[self.s.predict('OD_MAIN','2014-05-14T08:00:00+01:00',h) for h in [15,30,45,60]]; self.assertEqual(len({x['predicted_travel_time_min'] for x in p}),1); self.assertEqual(len({x['prediction_time_utc'] for x in p}),4); self.assertEqual(p[0],self.s.predict('OD_MAIN','2014-05-14T08:00:00+01:00',15))
 def test_tied_comparison(self):
  c=self.s.compare_slots('OD_MAIN','2014-04-09T08:00:00+01:00',30,['2014-04-09T09:00:00+01:00']); self.assertEqual(c['comparison']['predicted_duration_range_min'],0); self.assertIsNone(c['comparison']['recommended_departure']); self.assertFalse(c['comparison']['descriptive_difference_ge_1_min'])
 def test_distinct_comparison_without_external_data(self):
  result=self.s.compare_slots('OD_MAIN','2014-04-09T00:00:00+01:00',30,['2014-04-09T08:00:00+01:00'])
  self.assertTrue(result['comparison']['descriptive_difference_ge_1_min'])
  self.assertIsNone(result['comparison']['recommended_departure'])
 def test_no_future_information(self):
  with self.assertRaises(ValueError): self.s.predict('OD_MAIN','2014-03-16T23:55:00+00:00',30)
  p=self.s.predict('OD_ALT1','2026-01-05T10:00:00+00:00',30); self.assertEqual(p,self.s.predict('OD_ALT1','2026-01-05T10:00:00+00:00',30))
  self.assertNotIn('travel_time_min',self.s.predict.__code__.co_varnames)
 def test_artifact_fail_closed(self):
  with tempfile.TemporaryDirectory(dir=ROOT) as td:
   p=Path(td)/'bad.joblib'; p.write_bytes(b'not trusted')
   with self.assertRaises(InferenceError): ETAService(model_path=p)
if __name__=='__main__': unittest.main(verbosity=2)
