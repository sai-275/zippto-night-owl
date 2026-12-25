"""Run sql/queries.sql on the raw files. Usage: python run_sql.py <raw data folder>"""
import sys, sqlite3, pandas as pd
db=sqlite3.connect(":memory:")
for table,f in [("raw_orders","orders"),("stores","stores"),("rider","cost_rider_by_hour"),("experiment","experiment_assignment")]:
    pd.read_csv(f"{sys.argv[1]}/{f}.csv",dtype=str).to_sql(table,db,index=False)
db.execute("CREATE INDEX i ON experiment(customer_id)")
for s in open("sql/queries.sql").read().split(";"):
    if not s.strip(): continue
    cur=db.execute(s)
    if s.lstrip().startswith("CREATE TABLE d"): db.execute("CREATE INDEX j ON d(customer_id)")
    if cur.description: print(s.strip().split("\n")[0], cur.fetchall())
