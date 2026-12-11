import argparse, pathlib, zipfile, json, sqlite3, hashlib
import pandas as pd
import numpy as np
P=pathlib.Path
ap=argparse.ArgumentParser()
ap.add_argument('source',type=P,help='ZIP con los tres archivos M5')
ap.add_argument('out',type=P,help='Carpeta de salida')
a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
z=zipfile.ZipFile(a.source)
def f(name):
    return z.open(next(n for n in z.namelist() if P(n).name==name))
cal=pd.read_csv(f('calendar.csv'),parse_dates=['date'])
price=pd.read_csv(f('sell_prices.csv'))
price['Cents']=np.rint(price.sell_price*100).astype('int32')
assert np.allclose(price.Cents/100,price.sell_price)
keys=['store_id','item_id','wm_yr_wk']
assert not price.duplicated(keys).any()
assert cal.date.is_unique and cal.d.is_unique
price=price[keys+['Cents']].set_index(keys).Cents
hdr=pd.read_csv(f('sales_train_evaluation.csv'),nrows=0).columns
days=[c for c in hdr if c.startswith('d_')]
cal=cal.set_index('d').loc[days].copy()
weeks=pd.Index(cal.wm_yr_wk.drop_duplicates())
months=pd.Index(cal.date.dt.strftime('%Y-%m').drop_duplicates())
dim=cal.reset_index(); dim['Month']=dim.date.dt.strftime('%Y-%m');dim['Day']=dim.date.dt.strftime('%Y-%m-%d')
ag=[]; sku=[]; units_raw=0; panel=0; missing=0; du=0; itemkeys=[]
for chunk in pd.read_csv(f('sales_train_evaluation.csv'),dtype={c:'int16' for c in days},chunksize=500):
    x=chunk[days].to_numpy();assert x.min()>=0
    units_raw+=int(x.sum(dtype=np.int64));panel+=x.size
    ids=chunk[['store_id','item_id']]
    itemkeys.extend(map(tuple,ids.to_numpy()))
    idx=pd.MultiIndex.from_arrays([np.repeat(chunk.store_id,len(weeks)),np.repeat(chunk.item_id,len(weeks)),np.tile(weeks,len(chunk))],names=keys)
    p=price.reindex(idx).to_numpy().reshape(len(chunk),len(weeks))
    daily_p=p[:,weeks.get_indexer(cal.wm_yr_wk)]
    missing+=int(((x>0)&np.isnan(daily_p)).sum());du+=int(x[np.isnan(daily_p)].sum())
    v=x*np.nan_to_num(daily_p,nan=0).astype('int32'); priced=np.where(np.isnan(daily_p),0,x)
    for (store,dept),ix in chunk.groupby(['store_id','dept_id']).indices.items():
        ag.append(pd.DataFrame({'Store':store,'Dept':dept,'Day':dim.Day,'Units':x[ix].sum(axis=0),'ValueCents':v[ix].sum(axis=0),'PricedUnits':priced[ix].sum(axis=0)}))
    # SKU detail for two complete calendar years; count volume and estimated sales independently.
    for yy in [2014,2015]:
        ix=np.flatnonzero(cal.date.dt.year.to_numpy()==yy)
        sku.append(pd.DataFrame({'Store':chunk.store_id,'Dept':chunk.dept_id,'SKU':chunk.item_id,'Year':yy,'Units':x[:,ix].sum(axis=1),'ValueCents':v[:,ix].sum(axis=1)}))
assert len(set(itemkeys))==len(itemkeys)
facts=pd.concat(ag).groupby(['Store','Dept','Day'],as_index=False).sum()
assert int(facts.Units.sum())==units_raw and units_raw-int(facts.PricedUnits.sum())==du
facts['State']=facts.Store.str[:2]
category={'FOODS':'Alimentos','HOBBIES':'Pasatiempos','HOUSEHOLD':'Hogar'}
dl=dict((d,category[d.rsplit('_',1)[0]]) for d in facts.Dept.unique())
facts['Category']=facts.Dept.map(dl)
days_dim=dim[['Day','Month','wm_yr_wk','event_name_1','event_name_2','date']].copy()
days_dim['Weekday']=days_dim.date.dt.dayofweek
facts=facts.merge(days_dim.drop(columns='date'),on='Day',validate='many_to_one')
facts['Year']=facts.Day.str[:4].astype(int)
facts['EventDay']=(facts.event_name_1.notna()|facts.event_name_2.notna())
daily=facts[['Store','State','Dept','Category','Day','Units','ValueCents','PricedUnits','Year','Month','wm_yr_wk']]
# Daily detail is useful for SQL; Power BI uses monthly performance and a separate event page.
monthly=daily.groupby(['Year','Month','State','Store','Category','Dept'],as_index=False)[['Units','ValueCents','PricedUnits']].sum()
by_sku=pd.concat(sku,ignore_index=True);by_sku['State']=by_sku.Store.str[:2];by_sku['Category']=by_sku.Dept.map(dl)
check=monthly.query('Year in (2014, 2015)').groupby('Year')[['Units','ValueCents']].sum()
assert by_sku.groupby('Year')[['Units','ValueCents']].sum().equals(check)
# All holiday observations with >=3 non-event same-weekday controls in the prior 28 days.
events=[]
for k,j in days_dim.iterrows():
    labels=[str(j[c]) for c in ['event_name_1','event_name_2'] if pd.notna(j[c])]
    if not labels or j.date.year not in [2012,2013,2014,2015]:continue
    b=days_dim.loc[(days_dim.date<j.date)&(days_dim.date>=j.date-pd.Timedelta(28,'D'))&(days_dim.Weekday==j.Weekday)&days_dim.event_name_1.isna()&days_dim.event_name_2.isna(),'Day']
    if len(b)<3:continue
    base=daily[daily.Day.isin(b)].groupby(['Store','Dept']).Units.mean()
    for _,row in daily[daily.Day==j.Day].iterrows():
        events.append([j.Day,j.date.year,' / '.join(labels),row.State,row.Store,row.Category,row.Dept,int(row.Units),round(float(base[row.Store,row.Dept]),6),len(b)])
ev=pd.DataFrame(events,columns=['Day','Year','Event','State','Store','Category','Dept','Units','Baseline','Controls'])
# Forecast at store x department level: only full weeks; non-overlapping 4-week windows.
valid=days_dim.groupby('wm_yr_wk').size().loc[lambda s:s==7].index
weekly=daily[daily.wm_yr_wk.isin(valid)].pivot_table(index='wm_yr_wk',columns=['Store','Dept'],values='Units',aggfunc='sum',sort=True)
wkdate=days_dim.groupby('wm_yr_wk').Day.min()
fc=[]
for start in range(len(weekly)-60,len(weekly),4):
    test=weekly.iloc[start:start+4]
    predictions={'Últimas 4 semanas':np.repeat(weekly.iloc[start-4:start].mean().to_numpy()[None,:],4,axis=0),
                 'Misma semana año previo':weekly.iloc[start-52:start-48].to_numpy()}
    predictions['Combinado 50/50']=.5*predictions['Últimas 4 semanas']+.5*predictions['Misma semana año previo']
    for method,pred in predictions.items():
      for ix,w in enumerate(test.index):
        for col,(st,de) in enumerate(test.columns):
          actual=int(test.iloc[ix,col]);predicted=float(pred[ix,col])
          fc.append([wkdate[w],wkdate[weekly.index[start]],'Prueba' if start>=len(weekly)-12 else 'Validación',ix+1,method,st[:2],st,dl[de],de,actual,predicted,abs(predicted-actual),predicted-actual])
ft=pd.DataFrame(fc,columns=['Day','Origin','Sample','Horizon','Method','State','Store','Category','Dept','Actual','Predicted','AbsoluteError','SignedError'])
assert len(ft)==3*60*70 and not ft.duplicated(['Day','Method','Store','Dept']).any()
top=(by_sku.query('Year == 2015').groupby(['SKU','Category']).Units.sum().sort_values(ascending=False))
dim['date']=dim.Day
for d,n in [(monthly,'VentasMes'),(by_sku,'ProductosAnio'),(ft,'Pronostico'),(ev,'Eventos')]:
    d.to_csv(a.out/f'{n}.csv',index=False)
# Aggregate for the portable portfolio project; full SKU data generated locally and not redistributed.
by_sku['Eligible']=by_sku.SKU.isin(top.head(60).index.get_level_values('SKU'))
by_sku[by_sku.Eligible].drop(columns='Eligible').to_csv(a.out/'Productos60.csv',index=False)
db=sqlite3.connect(a.out/'m5_auditoria.sqlite')
for d,n in [(daily,'ventas_dia'),(monthly,'ventas_mes'),(by_sku.drop(columns='Eligible'),'productos_anio'),(ft,'pronostico'),(ev,'eventos'),(dim.drop(columns=['date','month']),'calendario')]:
    d.to_sql(n,db,if_exists='replace',index=False)
db.execute('CREATE INDEX IF NOT EXISTS idx_ventas_dia ON ventas_dia (Store,Dept,Day)')
assert db.execute('SELECT sum(Units),sum(ValueCents) FROM ventas_dia').fetchone()==(units_raw,int(daily.ValueCents.sum()))
assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
db.close()
audit={'archive_sha256':hashlib.file_digest(open(a.source,'rb'),'sha256').hexdigest(),'start':str(dim.Day.iloc[0]),'end':str(dim.Day.iloc[-1]),'days':len(days),'products':by_sku.SKU.nunique(),'stores':int(by_sku.Store.nunique()),'product_store':len(itemkeys),'cells':panel,'units':units_raw,'cents':int(daily.ValueCents.sum()),'positive_cells_no_price':missing,'units_no_price':du,'weekly_full':len(weekly),'event_days':ev.Day.nunique(),'year2015':[int(check.loc[2015,c]) for c in check.columns]}
(a.out/'auditoria.json').write_text(json.dumps(audit,indent=2)+'\n')
print(json.dumps(audit,indent=2))

