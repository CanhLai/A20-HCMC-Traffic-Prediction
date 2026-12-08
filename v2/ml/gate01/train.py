from pathlib import Path
import argparse, csv, hashlib, json, math, platform, sys
import numpy as np
import pandas as pd
import joblib
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error

ROOT = Path(__file__).resolve().parent
FEATURES = ['od_pair_id','hour','weekday','is_weekend','hour_sin','hour_cos','month_sin','month_cos']

def save_json(name, value):
    (ROOT / 'reports' / name).write_text(json.dumps(value, indent=2, default=str), encoding='utf-8')

def features(df):
    d = pd.to_datetime(df.departure_utc, utc=True).dt.tz_convert('Europe/Lisbon')
    return pd.DataFrame({'od_pair_id':df.od_pair_id, 'hour':d.dt.hour, 'weekday':d.dt.weekday,
        'is_weekend':(d.dt.weekday>=5).astype(int), 'hour_sin':np.sin(2*np.pi*d.dt.hour/24),
        'hour_cos':np.cos(2*np.pi*d.dt.hour/24), 'month_sin':np.sin(2*np.pi*(d.dt.month-1)/12),
        'month_cos':np.cos(2*np.pi*(d.dt.month-1)/12)}, index=df.index)[FEATURES]

class HistoricalMedian:
    def fit(self,df):
        self.global_median=float(df.travel_time_min.median())
        self.od=df.groupby('od_pair_id').travel_time_min.median().to_dict()
        t=df.assign(slot=df.hour//2)
        g=t.groupby(['od_pair_id','is_weekend','slot']).travel_time_min.agg(['median','count'])
        self.bins={k:float(v['median']) for k,v in g.iterrows() if v['count']>=10}
        return self
    def predict(self,df):
        return np.array([self.bins.get((r.od_pair_id,int(r.is_weekend),int(r.hour)//2),self.od.get(r.od_pair_id,self.global_median)) for r in df.itertuples()])

def train(df):
    tr=df[df.split=='train'].copy(); va=df[df.split=='validation'].copy(); te=df[df.split=='test'].copy()
    # Every fitted label must be complete before the earliest validation forecast (60-min lead).
    cutoff=pd.to_datetime(va.departure_utc,utc=True).min()-pd.Timedelta(minutes=60)
    complete=pd.to_datetime(tr.departure_utc,utc=True)+pd.to_timedelta(tr.travel_time_min,unit='m')
    fit=tr[complete<cutoff].copy()
    fit[['trip_id']].to_csv(ROOT/'data/processed/fit_trip_ids.csv',index=False)
    xv=features(va); xt=features(te); xf=features(fit)
    models={}; candidates=[]; failures=[]
    base=HistoricalMedian().fit(fit)
    models['HistoricalMedian']=base
    candidates.append({'model':'HistoricalMedian','config':'OD x weekend x 2-hour; bin n>=10, OD fallback','validation_mae':mean_absolute_error(va.travel_time_min,base.predict(xv))})
    joblib.dump(base,ROOT/'models/HistoricalMedian.joblib')
    pd.DataFrame(candidates).to_csv(ROOT/'reports/validation_scores.csv',index=False)
    print('BASELINE VALIDATION',candidates[-1],flush=True)
    for name in ['Ridge','XGBoost']:
        best=None; bestscore=float('inf')
        try:
            for config in ([1.,10.,100.] if name=='Ridge' else [2,3]):
                pre=ColumnTransformer([('cat',OneHotEncoder(handle_unknown='ignore',sparse_output=False),['od_pair_id','hour','weekday','is_weekend']),('num',StandardScaler(),['hour_sin','hour_cos','month_sin','month_cos'])])
                if name=='Ridge': estimator=Ridge(alpha=config)
                else:
                    from xgboost import XGBRegressor
                    estimator=XGBRegressor(n_estimators=150,max_depth=config,learning_rate=.05,min_child_weight=10,subsample=1,colsample_bytree=1,reg_lambda=10,objective='reg:squarederror',random_state=42,n_jobs=2,tree_method='hist')
                model=make_pipeline(pre,estimator).fit(xf,fit.travel_time_min)
                score=mean_absolute_error(va.travel_time_min,model.predict(xv))
                candidates.append({'model':name,'config':str(config),'validation_mae':score})
                if score<bestscore: bestscore=score; best=model
            models[name]=best
            joblib.dump(best,ROOT/f'models/{name}.joblib')
            print(name,'VALIDATION',bestscore,flush=True)
        except Exception as e:
            failures.append(f'{name}: {type(e).__name__}: {e}')
        pd.DataFrame(candidates).to_csv(ROOT/'reports/validation_scores.csv',index=False)
        save_json('failures.json',failures)
    selected=min(candidates,key=lambda r:r['validation_mae'])['model']
    pred=te[['trip_id','od_pair_id','departure_utc','departure_datetime_local','travel_time_min','hour','weekday','is_weekend']].copy()
    pred['is_peak']=pred.hour.isin([7,8,9,16,17,18])
    metrics=[]
    for name,model in models.items():
        y=model.predict(xt); assert np.isfinite(y).all()
        pred[name]=y
        groups=[('overall','all',np.ones(len(pred),dtype=bool)),('period','peak',pred.is_peak),('period','off_peak',~pred.is_peak)]
        groups += [('od',od,pred.od_pair_id==od) for od in sorted(pred.od_pair_id.unique())]
        groups += [('horizon_min',str(h),np.ones(len(pred),dtype=bool)) for h in [15,30,45,60]]
        for scope,group,mask in groups:
            metrics.append(dict(model=name,scope=scope,group=group,mae_min=mean_absolute_error(pred.loc[mask,'travel_time_min'],y[np.asarray(mask)]),unique_trips=int(np.sum(mask)),prediction_scenarios=int(np.sum(mask))*(4 if scope!='horizon_min' else 1)))
    pred.to_csv(ROOT/'reports/test_predictions.csv',index=False)
    scenarios=[]
    for h in [15,30,45,60]:
        s=pred.copy(); s['horizon_min']=h
        s['prediction_datetime_utc']=(pd.to_datetime(s.departure_utc,utc=True)-pd.Timedelta(minutes=h)).astype(str)
        scenarios.append(s)
    pd.concat(scenarios).to_csv(ROOT/'reports/horizon_predictions.csv',index=False)
    result=pd.DataFrame(metrics)
    baseline=result[result.model=='HistoricalMedian'].set_index(['scope','group']).mae_min
    result['mae_improvement_vs_median_min']=[baseline.loc[(r.scope,r.group)]-r.mae_min for r in result.itertuples()]
    result.to_csv(ROOT/'reports/metrics.csv',index=False)
    save_json('model_selection.json',{'selected_by_validation':selected,'fit_trips':len(fit),'train_trips_excluded_label_availability':len(tr)-len(fit),'earliest_validation_prediction_utc':cutoff,'latest_fit_label_available_utc':(pd.to_datetime(fit.departure_utc,utc=True)+pd.to_timedelta(fit.travel_time_min,unit='m')).max(),'features':FEATURES,'test_evaluations_per_selected_family_configuration':1,'refit_on_validation':False,'failures':failures})
    print(result[result.scope.isin(['overall','period'])].to_string(index=False),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--stage',choices=['train'],required=True); parser.parse_args()
    for d in ('data/processed','reports','models'): (ROOT/d).mkdir(parents=True,exist_ok=True)
    df=pd.read_csv(ROOT/'data/processed/cleaned_trips.csv',dtype={'trip_id':str})
    train(df)
