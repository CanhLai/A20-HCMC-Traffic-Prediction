from pathlib import Path
import hashlib, json, sys, platform, os
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parent; BASE=Path(os.environ.get('PORTO_WORKSPACE', 'SET_PORTO_WORKSPACE')).resolve(); OUT=ROOT/'reports'
DATA=BASE/'Thinh-Data-Handoff/data/final/final_cleaned_trips.csv'; GATE=BASE/'Lai-ML-Retrain/reports'
H=(15,30,45,60); MODELS=['HistoricalMedian','Ridge','XGBoost']
BOUND=pd.to_datetime(['2013-06-30T23:00:00Z','2014-03-17T00:00:00Z','2014-05-11T23:00:00Z','2014-07-06T23:00:00Z'],utc=True)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def load():
 d=pd.read_csv(DATA,dtype={'trip_id':str}); d['dt']=pd.to_datetime(d.departure_utc,utc=True); d['done']=d.dt+pd.to_timedelta(d.travel_time_min,unit='m'); return d

def forecast(d, targets, alpha, fallback):
 # Stable completion-time order; no target label participates until strictly completed.
 events=d.sort_values(['done','trip_id'],kind='stable').to_dict('records')
 q=targets[['trip_id','od_pair_id','dt']].copy().loc[targets.index.repeat(4)].copy(); q['horizon_min']=list(H)*len(targets); q['prediction_time']=q.dt-pd.to_timedelta(q.horizon_min,unit='m'); q=q.sort_values(['prediction_time','trip_id','horizon_min'],kind='stable')
 state={}; n={}; last={}; k=0; output=[]
 for r in q.itertuples():
  while k<len(events) and events[k]['done']<r.prediction_time:
   e=events[k]; od=e['od_pair_id']; y=e['travel_time_min']; state[od]=alpha*y+(1-alpha)*state[od] if od in state else y; n[od]=n.get(od,0)+1; last[od]=e['done']; k+=1
  output.append((r.trip_id,r.horizon_min,state.get(r.od_pair_id,fallback[r.od_pair_id]),n.get(r.od_pair_id,0),last.get(r.od_pair_id,pd.NaT),r.prediction_time))
 return pd.DataFrame(output,columns=['trip_id','horizon_min','prediction','history_count','latest_completion','prediction_time'])
def metrics(p):
 rows=[]
 for scope,group,g in [('overall','all',p)]+[('od',str(k),v) for k,v in p.groupby('od_pair_id')]+[('period',str(k),v) for k,v in p.groupby('period')]+[('horizon_min',str(k),v) for k,v in p.groupby('horizon_min')]:
  e=g.prediction-g.travel_time_min; rows.append(dict(scope=scope,group=group,mae_min=np.abs(e).mean(),rmse_min=np.sqrt((e**2).mean()),unique_trips=g.trip_id.nunique(),prediction_scenarios=len(g)))
 return pd.DataFrame(rows)
def run():
 OUT.mkdir(exist_ok=True); d=load(); assert len(d)==14454 and d.trip_id.is_unique and d.groupby('split').size().to_dict()=={'train':9919,'validation':2223,'test':2312}; assert set(d.dataset_version)=={'porto-od-v2.0.0'}
 for i,s in enumerate(['train','validation','test']):
  z=d[d.split==s]; assert z.dt.ge(BOUND[i]).all() and z.dt.lt(BOUND[i+1]).all() and z.groupby('od_pair_id').week_start.nunique().eq([37,8,8][i]).all()
 assert sha(DATA)=='abe58bc811326d0c00e5e627f4bdf5a8ef27e2aac69966444f89e0fdbf9ff6a7'
 parquet=BASE/'Thinh-Data-Handoff/data/final/final_cleaned_trips.parquet'; assert sha(parquet)=='1a56f60706098c17c238fd134d8396e976165876fb1a5d53708ad6c26df524ca'
 ref=pd.read_csv(GATE/'test_predictions.csv',dtype={'trip_id':str}); test=d[d.split=='test']; assert ref.trip_id.is_unique and set(ref.trip_id)==set(test.trip_id)
 merged=ref.merge(test[['trip_id','travel_time_min','od_pair_id']],on='trip_id',suffixes=('','_data'),validate='one_to_one'); assert np.array_equal(merged.travel_time_min,merged.travel_time_min_data) and (merged.od_pair_id==merged.od_pair_id_data).all()
 saved=pd.read_csv(GATE/'metrics.csv'); checks=[]
 for model in MODELS:
  for row in saved[saved.model==model].itertuples():
   x=ref[ref.od_pair_id.eq(row.group)] if row.scope=='od' else ref[ref.is_peak.eq(row.group=='peak')] if row.scope=='period' else ref
   val=np.abs(x[model]-x.travel_time_min).mean(); assert abs(val-row.mae_min)<1e-6 and len(x)==row.unique_trips
   checks.append(dict(model=model,scope=row.scope,group=row.group,mae_min=val,unique_trips=len(x)))
 pd.DataFrame(checks).to_csv(OUT/'gate01_independent_metrics.csv',index=False)
 # Cold-start statistics are from labels completed before the first validation prediction.
 cutoff=d.loc[d.split=='validation','dt'].min()-pd.Timedelta(minutes=60); fit=d[(d.split=='train') & (d.done<cutoff)]; fallback=fit.groupby('od_pair_id').travel_time_min.median().to_dict(); assert len(fallback)==4
 val=d[d.split=='validation']; results=[]
 for a in [.05,.2,.5]:
  p=forecast(d,val,a,fallback).merge(val[['trip_id','travel_time_min']],on='trip_id',validate='many_to_one'); results.append({'alpha':a,'validation_mae':np.abs(p.prediction-p.travel_time_min).mean()})
 scores=pd.DataFrame(results); scores.to_csv(OUT/'validation_scores.csv',index=False); alpha=float(scores.sort_values(['validation_mae','alpha']).iloc[0].alpha)
 p=forecast(d,test,alpha,fallback).merge(test.drop(columns=['done']),on='trip_id',validate='many_to_one'); p['period']=np.where(p.hour.isin([7,8,9,16,17,18]),'peak','off_peak'); p.to_csv(OUT/'timeseries_test_predictions.csv',index=False); metrics(p).to_csv(OUT/'timeseries_metrics.csv',index=False)
 # Coverage uses full contractual UTC intervals, includes partial collection endpoints and DST.
 cov=[]
 for i,s in enumerate(['train','validation','test']):
  part=d[d.split==s]
  for od in sorted(d.od_pair_id.unique()):
   z=part[part.od_pair_id==od]
   for hours in (1,2,4):
    edges=pd.date_range(BOUND[i],BOUND[i+1],freq=f'{hours}h'); edges=edges if edges[-1]==BOUND[i+1] else edges.append(pd.DatetimeIndex([BOUND[i+1]])); counts=np.histogram(z.dt.astype('int64'),bins=edges.astype('int64'))[0]
    cov.append(dict(split=s,od_pair_id=od,bucket_hours=hours,buckets=len(counts),empty_buckets=int((counts==0).sum()),empty_pct=100*(counts==0).mean(),mean_trips=counts.mean(),max_trips=int(counts.max())))
 pd.DataFrame(cov).to_csv(OUT/'coverage_buckets.csv',index=False)
 gaps=[]
 for od,z in d.groupby('od_pair_id'):
  delta=z.dt.sort_values().diff().dt.total_seconds().dropna()/3600; gaps.append(dict(od=od,median_gap_hours=delta.median(),p95_gap_hours=delta.quantile(.95),max_gap_hours=delta.max()))
 pd.DataFrame(gaps).to_csv(OUT/'coverage_gaps.csv',index=False)
 d.assign(period=np.where(d.hour.isin([7,8,9,16,17,18]),'peak','off_peak'),day_type=np.where(d.weekday>=5,'weekend','weekday')).groupby(['split','od_pair_id','weekday','hour','period','day_type'],observed=True).size().rename('trips').reset_index().to_csv(OUT/'coverage_calendar.csv',index=False)
 # Absolute error evidence on frozen median.
 err=ref.merge(test[['trip_id','max_segment_speed_mps','data_quality_flag','week_start','path_length_km','detour_ratio']],on='trip_id',validate='one_to_one'); err['abs_error']=abs(err.HistoricalMedian-err.travel_time_min); err['signed_error']=err.HistoricalMedian-err.travel_time_min; err.to_csv(OUT/'gate01_error_detail.csv',index=False)
 for col in ['od_pair_id','hour','is_peak','data_quality_flag']:
  err.groupby(col).agg(trips=('trip_id','size'),mae=('abs_error','mean'),actual_mean=('travel_time_min','mean'),predicted_mean=('HistoricalMedian','mean'),median_actual=('travel_time_min','median')).to_csv(OUT/f'error_by_{col}.csv')
 strict=err[err.max_segment_speed_mps<=50]; strict.groupby('od_pair_id').agg(trips=('trip_id','size'),mae=('abs_error','mean')).to_csv(OUT/'strict_sensitivity.csv')
 # Paired week-block bootstrap of trip-averaged scenario error minus frozen baseline.
 paired=p.assign(ae=abs(p.prediction-p.travel_time_min)).groupby('trip_id',as_index=False).ae.mean().merge(err[['trip_id','abs_error','week_start']],on='trip_id',validate='one_to_one'); weeks=sorted(paired.week_start.unique()); rng=np.random.default_rng(42); blocks=[paired[paired.week_start==w] for w in weeks]; boots=[]
 for _ in range(2000):
  sample=pd.concat([blocks[i] for i in rng.integers(0,len(blocks),len(blocks))]); boots.append((sample.ae-sample.abs_error).mean())
 interval=np.quantile(boots,[.025,.975]); delta=(paired.ae-paired.abs_error).mean();
 metadata={'alpha':alpha,'fallback':fallback,'cutoff':str(cutoff),'dataset_sha256':sha(DATA),'parquet_sha256':sha(parquet),'source_hashes':{str(x.relative_to(BASE)):sha(x) for x in [GATE/'metrics.csv',GATE/'test_predictions.csv',GATE/'validation_scores.csv',BASE/'Lai-ML-Retrain/src/run_prototype.py']},'versions':{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__},'bootstrap':{'seed':42,'replicates':2000,'weeks':len(weeks),'delta_ewma_minus_frozen_mae':delta,'ci_95':interval.tolist()}}
 (OUT/'metadata.json').write_text(json.dumps(metadata,indent=2),encoding='utf8')
 print('validation',scores.to_string(index=False)); print('test',metrics(p).to_string(index=False)); print('bootstrap',metadata['bootstrap'])
if __name__=='__main__': run()
