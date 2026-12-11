"""Compara agregados calculados con CSV estándar contra SQLite, sin pandas."""
import csv, pathlib, sqlite3, sys, zipfile
from collections import Counter
from io import TextIOWrapper

archive, work = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
totals = Counter()
with zipfile.ZipFile(archive) as z:
    def stream(basename):
        return TextIOWrapper(z.open(next(n for n in z.namelist() if pathlib.Path(n).name == basename)), encoding='utf-8-sig')
    with stream('calendar.csv') as s:
        dates = {r['d']: int(r['date'][:4]) for r in csv.DictReader(s)}
    with stream('sales_train_evaluation.csv') as s:
        rd = csv.reader(s)
        headings = next(rd)
        store = headings.index('store_id')
        samples = {year:[i for i,k in enumerate(headings) if dates.get(k)==year] for year in (2014, 2015)}
        for row in rd:
            for y, ix in samples.items():
                totals[(row[store],y)] += sum(int(row[i]) for i in ix)
with sqlite3.connect(work/'m5_auditoria.sqlite') as db:
    comparison = {(s,y):k for s,y,k in db.execute("SELECT Store,Year,sum(Units) FROM ventas_mes WHERE Year IN (2014,2015) GROUP BY Store,Year")}
    assert dict(totals) == comparison and len(totals)==20
    assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
    sql = "\n".join(l for l in pathlib.Path(__file__).with_name("analisis.sql").read_text().splitlines() if not l.startswith("--"))
    for q in sql.split(";"):
        if q.strip() and not all(l.startswith('--') for l in q.strip().splitlines()):
            assert db.execute(q).fetchone() is not None
print("20 totales tienda-año verificados contra el CSV original; 7 consultas ejecutadas.")
