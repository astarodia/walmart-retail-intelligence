"""Recompute headline metrics from the self-contained PBIP model (stdlib only).
This does not execute DAX, Power Query or Power BI Desktop, nor validate the raw archive.
Usage: python Codigo/check_embedded.py
"""
import base64, json, pathlib, re, zlib, math
from collections import defaultdict
ROOT = pathlib.Path(__file__).resolve().parents[1]
model = json.loads((ROOT / 'PowerBI/WalmartM5.SemanticModel/model.bim').read_text(encoding='utf-8'))
rows = {}
for table in model['model']['tables']:
    expression = table['partitions'][0]['source']['expression']
    blocks = re.findall(r'"([A-Za-z0-9+/=]+)"', expression[1])
    raw = zlib.decompress(base64.b64decode(''.join(blocks)), -zlib.MAX_WBITS)
    rows[table['name']] = json.loads(raw)
sales = rows['Ventas']
units = sum(int(r[4]) for r in sales)
value = sum(int(r[5]) for r in sales)/100
priced = sum(int(r[6]) for r in sales)
year = {y:sum(int(r[4]) for r in sales if int(r[0])==y) for y in (2014,2015)}
assert units == 66927173 and value == 191577546.04 and priced == units
assert year == {2014:13089776,2015:13800811}
prod = rows['Productos']; cohort = sum(int(r[4]) for r in prod)
assert cohort == 5541400
forecast = defaultdict(lambda:[0.,0.,0.])
for r in rows['Pronostico']:
    a=forecast[(r[2],r[4])]; a[0]+=float(r[7]);a[1]+=float(r[9]);a[2]+=float(r[10])
metrics = {f'{s} / {m}':{'WAPE':a[1]/a[0],'bias':a[2]/a[0]} for (s,m),a in sorted(forecast.items())}
assert len(metrics)==6
assert math.isclose(metrics['Test / Trailing 4 weeks']['WAPE'],.06948060806778703,abs_tol=1e-10)
assert min((v['WAPE'],k) for k,v in metrics.items() if k.startswith('Validation'))[1]=='Validation / Trailing 4 weeks'
result = {'scope':'Embedded-data arithmetic only; not a Desktop or DAX test', 'table_rows':{k:len(v) for k,v in rows.items()}, 'units':units,'estimated_value_usd':value,'price_coverage':priced/units,'2015_growth':year[2015]/year[2014]-1,'units_2015':year[2015],'cohort_units':cohort,'cohort_share_2014_15':cohort/sum(year.values()), 'forecast':metrics}
print(json.dumps(result,indent=2))
