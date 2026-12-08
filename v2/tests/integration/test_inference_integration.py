import sys, unittest, os
from pathlib import Path
import pandas as pd, numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT/'inference/src'))
from eta_service import ETAService
class DataDependentInferenceTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.s=ETAService()
 def test_saved_predictions_all_trips(self):
  ref=pd.read_csv(Path(os.environ['PORTO_WORKSPACE'])/'Lai-ML-Retrain/reports/test_predictions.csv',dtype={'trip_id':str}); pred=[self.s.predict(r.od_pair_id,r.departure_utc,30)['predicted_travel_time_min'] for r in ref.itertuples()]; self.assertEqual(len(pred),2312); np.testing.assert_array_equal(pred,ref.HistoricalMedian.to_numpy())
 def test_distinct_comparison(self):
  sample=pd.read_csv(Path(os.environ['PORTO_WORKSPACE'])/'Lai-ML-Gate03/reports/slot_pairs.csv'); r=sample[(sample.od=='OD_MAIN') & (sample.context=='weekday') & (sample.difference_min>=1)].iloc[0]; c=self.s.compare_slots('OD_MAIN',f'2014-04-09T{int(r.hour_a):02}:00:00+01:00',30,[f'2014-04-09T{int(r.hour_b):02}:00:00+01:00']); self.assertTrue(c['comparison']['descriptive_difference_ge_1_min']); self.assertIsNone(c['comparison']['recommended_departure'])
if __name__=='__main__': unittest.main(verbosity=2)
