from pathlib import Path
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import argparse, hashlib, json, sys
import joblib, pandas as pd
ROOT=Path(__file__).resolve().parents[1]; ASSETS=ROOT/'assets'; LISBON=ZoneInfo('Europe/Lisbon'); OD=('OD_MAIN','OD_ALT1','OD_ALT2','OD_ALT3'); H=(15,30,45,60)
MODEL_HASH='4b3503384746936bc46c4f66431e088f5ce284704b541764eddf718fed836996'; SUPPORT_HASH_FILE=ASSETS/'support_meta.json'
CUTOFF=datetime.fromisoformat('2014-03-16T23:42:55+00:00')
# Compatibility definition for the trusted Gate 01 pickle, originally saved from __main__.
class HistoricalMedian:
 def predict(self,df):
  import numpy as np
  return np.array([self.bins.get((r.od_pair_id,int(r.is_weekend),int(r.hour)//2),self.od.get(r.od_pair_id,self.global_median)) for r in df.itertuples()])
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
class InferenceError(RuntimeError): pass
class ETAService:
 def __init__(self, model_path=None, support_path=None):
  model_path=Path(model_path or ASSETS/'HistoricalMedian.joblib'); support_path=Path(support_path or ASSETS/'bin_support.csv')
  try:
   meta=json.loads(SUPPORT_HASH_FILE.read_text(encoding='utf8'))
   if digest(model_path)!=MODEL_HASH or digest(support_path)!=meta['support_sha256']: raise InferenceError('Artifact or support checksum mismatch')
   # Only load this specific hash-verified trusted pickle; pickle is executable code.
   main=sys.modules['__main__']; old=getattr(main,'HistoricalMedian',None); main.HistoricalMedian=HistoricalMedian
   try: self.model=joblib.load(model_path)
   finally:
    if old is None: delattr(main,'HistoricalMedian')
    else: main.HistoricalMedian=old
   self.support=pd.read_csv(support_path); self.counts={(r.od_pair_id,int(r.is_weekend),int(r.slot)):int(r.count) for r in self.support.itertuples()}; self.od_counts=self.support.groupby('od_pair_id')['count'].sum().to_dict()
   if set(self.model.od)!=set(OD): raise InferenceError('Model OD identifiers do not match contract')
  except InferenceError: raise
  except Exception as e: raise InferenceError(f'Unable to load verified artifacts: {e}') from e
 def predict(self,od_pair_id,planned_departure,horizon_min):
  if od_pair_id not in OD: raise ValueError(f'od_pair_id must be one of {OD}')
  if type(horizon_min) is not int or horizon_min not in H: raise ValueError('horizon_min must be 15, 30, 45 or 60')
  try:
   dt=datetime.fromisoformat(planned_departure.replace('Z','+00:00')) if isinstance(planned_departure,str) else planned_departure
   if not isinstance(dt,datetime) or dt.tzinfo is None or dt.utcoffset() is None: raise ValueError('timezone offset is required')
   # Reject imaginary zone-aware wall times; explicit offsets represent an unambiguous instant.
   rt=dt.astimezone(timezone.utc).astimezone(dt.tzinfo)
   if rt.replace(tzinfo=None)!=dt.replace(tzinfo=None) or rt.utcoffset()!=dt.utcoffset(): raise ValueError('nonexistent local time')
   local=dt.astimezone(LISBON); pt=dt.astimezone(timezone.utc)-timedelta(minutes=horizon_min)
  except (ValueError,TypeError,OverflowError) as e: raise ValueError(f'Invalid departure datetime: {e}') from e
  if pt<=CUTOFF: raise ValueError('Prediction time must be after the frozen training availability cutoff')
  key=(od_pair_id,int(local.weekday()>=5),local.hour//2); count=self.counts.get(key,0); method='time_bin' if key in self.model.bins else 'od_fallback'
  x=pd.DataFrame([{'od_pair_id':od_pair_id,'hour':local.hour,'weekday':local.weekday(),'is_weekend':key[1]}]); value=float(self.model.predict(x)[0]); arrival=(dt.astimezone(timezone.utc)+timedelta(minutes=value)).astimezone(LISBON)
  warnings=['Historical 2013–2014 taxi GPS sampling-span estimate; no live traffic or weather.', 'Historical MAE is not a prediction interval.', 'Departure slot comparisons are observational, not verified savings.']
  if method!='time_bin': warnings.append('Fewer than 10 training trips in this OD/weekend/two-hour bin; OD median fallback used.')
  if not (2013<=local.year<=2014): warnings.append('Departure is outside the 2013–2014 training-era data; transfer to current conditions is unvalidated.')
  return {'od_pair_id':od_pair_id,'planned_departure_local':local.isoformat(),'predicted_travel_time_min':value,'predicted_arrival_local':arrival.isoformat(),'model_name':'HistoricalMedian','model_version':'porto-od-v2.0.0-gate01-4b350338','dataset_version':'porto-od-v2.0.0','horizon_min':horizon_min,'prediction_time_utc':pt.isoformat(),'coverage':{'kind':method,'bin_training_trips':count,'od_training_trips':int(self.od_counts[od_pair_id]),'local_two_hour_start':key[2]*2,'weekend':bool(key[1])},'warnings':warnings}
 def compare_slots(self,od_pair_id,planned_departure,horizon_min,candidate_slots=None):
  dates=[planned_departure]+list(candidate_slots or []); rows=[self.predict(od_pair_id,x,horizon_min) for x in dates]
  if len(rows)<2: raise ValueError('At least two candidate slots are required')
  if len({r['planned_departure_local'] for r in rows})!=len(rows): raise ValueError('Candidate slots must be distinct instants')
  vals=[r['predicted_travel_time_min'] for r in rows]; gap=max(vals)-min(vals); supported=all(r['coverage']['kind']=='time_bin' for r in rows)
  # Predeclared descriptive screening, not a statistical guarantee or a recommendation.
  signal=gap>=1.0 and supported
  return {'model_name':'HistoricalMedian','model_version':rows[0]['model_version'],'horizon_min':horizon_min,'slots':rows,'comparison':{'predicted_duration_range_min':gap,'all_bins_supported':supported,'descriptive_difference_ge_1_min':signal,'recommended_departure':None,'reason':'No recommendation: historical observational data do not establish counterfactual benefit or reliability of slot rankings.','earliest_predicted_arrival_index':min(range(len(rows)),key=lambda i:datetime.fromisoformat(rows[i]['predicted_arrival_local'])),'shortest_predicted_duration_index':min(range(len(rows)),key=lambda i:vals[i])},'warnings':['Predicted duration and predicted arrival are different objectives. Each slot uses its own departure-minus-horizon prediction time; this is not a common decision-time evaluation.']}
_SERVICE=None
def service():
 global _SERVICE
 if _SERVICE is None: _SERVICE=ETAService()
 return _SERVICE
def predict(od_pair_id,planned_departure,horizon_min): return service().predict(od_pair_id,planned_departure,horizon_min)
def compare_slots(od_pair_id,planned_departure,horizon_min,candidate_slots=None): return service().compare_slots(od_pair_id,planned_departure,horizon_min,candidate_slots)
if __name__=='__main__':
 p=argparse.ArgumentParser(); p.add_argument('--od',required=True); p.add_argument('--departure',required=True); p.add_argument('--horizon',type=int,required=True); p.add_argument('--candidate',action='append',default=[]); a=p.parse_args(); print(json.dumps(compare_slots(a.od,a.departure,a.horizon,a.candidate) if a.candidate else predict(a.od,a.departure,a.horizon),indent=2))
