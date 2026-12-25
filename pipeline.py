"""Zippto Night Owl. Usage: python pipeline.py <folder with raw files>"""
import sys, json, numpy as np, pandas as pd
from scipy import stats
R=sys.argv[1]; rd=lambda f: pd.read_csv(f"{R}/{f}")
raw=rd("orders.csv"); cost=json.load(open(f"{R}/cost_sheet.json"))
rider=rd("cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
stores,exp=rd("stores.csv"),rd("experiment_assignment.csv")

# Cleaning. 'Z' stamps (legacy_pos) are UTC; all others are already IST.
o=raw.copy(); utc=o.created_at.str.endswith("Z")
t=pd.to_datetime(o.created_at.str.rstrip("Z"),format="mixed")
o["ist"]=t+pd.to_timedelta(np.where(utc,330,0),unit="min")
o["city"]=o.city.str.strip().str.lower().replace({"bombay":"mumbai","bangalore":"bengaluru","blr":"bengaluru","gurgaon":"gurugram","hyd":"hyderabad"}).str.title()
dup=o.duplicated(["order_id","status"])
# guard: copies must agree on everything that matters
assert (o.groupby(["order_id","status"])[["ist","gmv","discount","customer_id","city"]].nunique()<=1).all().all()
o=o[~dup]; test=o.is_test; o=o[~test]
o["key"]=o.order_id.str.removesuffix("-R")
d=o[o.status=="DELIVERED"].copy(); ref=o[o.status=="REFUNDED"]
# refunds inherit the ORIGINAL order's time and city
d["refund"]=d.key.map(-ref.groupby("key").gmv.sum()).fillna(0)
unmatched=int((~ref.key.isin(d.key)).sum())
d["hour"]=d.ist.dt.hour; d["night"]=d.hour<4; d["date"]=d.ist.dt.normalize()
d["post"]=d.ist>="2026-09-28"; d["on_time"]=d.delivered_minutes<=d.promised_minutes

# Unit economics. Store-nights include nights with zero orders.
nights=pd.date_range("2026-09-28",d.date.max())
sn=pd.MultiIndex.from_product([stores[stores.night_enabled].store_id,nights],names=["store_id","date"]).to_frame(index=False)
n=d[d.night&d.post].groupby(["store_id","date"]).size().rename("orders").reset_index()
sn=sn.merge(n,how="left").fillna({"orders":0}).merge(stores[["store_id","city"]])
sn["cost"]=cost["night_store_cost_per_store_per_night_inr"]
d=d.merge(sn.assign(store_cost=sn.cost/sn.orders.where(sn.orders>0))[["store_id","date","store_cost"]],how="left")
d.loc[~(d.night&d.post),"store_cost"]=0
outside=int((d.night&d.post&d.store_cost.isna()).sum()); d["store_cost"]=d.store_cost.fillna(0)
d["revenue"]=cost["gross_margin_on_goods"]*(d.gmv-d.discount)+d.delivery_fee
d["rider"]=d.hour.map(rider); d["pack"]=cost["packaging_cost_per_order"]
d["cm_pre_store"]=d.revenue-d.rider-d["pack"]

def cm(x,s):  # contribution including every store-night
    return x.cm_pre_store.sum()-s
p=d[d.post]; N,D=p[p.night],p[~p.night]; A=[]
def add(q,m,v): A.append((q,m,round(float(v),4) if not isinstance(v,str) else v))
add(1,"delivered orders",len(d))
g=p.groupby("city")[["gmv","refund"]].sum(); g=(g.gmv-g.refund).sort_values(ascending=False)
for c,v in g.items(): add(2,f"net GMV INR {c}",v)
add(3,"night share %",100*p.night.mean())
for lab,x,s in (("night",N,sn.cost.sum()),("day",D,0)):
    add(4,f"AOV {lab} INR",x.gmv.mean()); add(5,f"on-time {lab} %",100*x.on_time.mean())
    add(6,f"CM/order {lab} INR",cm(x,s)/len(x)); add(9,f"refund rate {lab} %",100*x.refund.sum()/x.gmv.sum())
    add(6,f"CM/order {lab} if refunds deducted (sensitivity)",(cm(x,s)-cost["gross_margin_on_goods"]*x.refund.sum())/len(x))
city=pd.DataFrame({"night_orders":N.groupby("city").size(),"night_cm":N.groupby("city").cm_pre_store.sum()-sn.groupby("city").cost.sum()})
city["per_order"]=city.night_cm/city.night_orders
add(7,"worst city",city.per_order.idxmin())
for c,v in city.per_order.items(): add(7,f"night CM/order {c}",v)
k=N.groupby("customer_id").size(); add(8,"night repeat %",100*(k>=2).mean())
add(10,"duplicate rows removed",dup.sum()); add(11,"raw UTC rows",utc.sum())

# Experiment: every assigned user, zeros included
def per_user(x): return x.reindex(exp.customer_id,fill_value=0).to_numpy()
pre=d[~d.post]
u=exp.copy()
for name,x in (("night",N),("day",D),("orders",p),("pre",pre)): u[name]=per_user(x.groupby("customer_id").size())
u["converted"]=(u.orders>0).astype(float)
u["cm"]=per_user(p.assign(v=p.cm_pre_store-p.store_cost).groupby("customer_id").v.sum())
E=[]
T,C=(u[u.experiment_group==a] for a in ("free_delivery","control"))
for m in ["night","day","orders","converted","cm","pre"]:
    a,b=T[m],C[m]; diff=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b))
    E.append(dict(metric=m,free=a.mean(),control=b.mean(),diff=diff,lo=diff-1.96*se,hi=diff+1.96*se,
      lift_pct=100*diff/abs(b.mean()),p=stats.ttest_ind(a,b,equal_var=False).pvalue,smd=diff/np.sqrt((a.var()+b.var())/2),n_free=len(a),n_control=len(b)))
E=pd.DataFrame(E)
for _,r in E[E.metric=="night"].iterrows():
    add(12,"night orders/user free",r.free); add(12,"night orders/user control",r.control); add(12,"lift %",r.lift_pct)
w=N.merge(exp).assign(week=lambda x:(x.date-nights[0]).dt.days//7+1).groupby(["week","experiment_group"]).size().unstack()
w=w/exp.experiment_group.value_counts(); w["lift_pct"]=100*(w.free_delivery/w.control-1)

pd.DataFrame(A,columns=["question","measure","value"]).to_csv("answer_table.csv",index=False)
E.to_csv("experiment.csv",index=False); w.to_csv("experiment_weekly.csv")
sn.to_csv("store_nights.csv",index=False)
d.drop(columns="customer_id").to_csv("orders_clean.csv.gz",index=False)
q=dict(raw_rows=len(raw),duplicates_removed=int(dup.sum()),exact_duplicates=int(raw.duplicated().sum()),test_removed=int(test.sum()),
 refund_rows=len(ref),unmatched_refunds=unmatched,cancelled_excluded=int((o.status=="CANCELLED").sum()),delivered=len(d),utc_rows=int(utc.sum()),
 zero_order_store_nights=int((sn.orders==0).sum()),store_nights=len(sn),night_orders_at_non_night_stores=outside,last_date=str(d.date.max().date()))
json.dump(q,open("data_quality.json","w"),indent=1)
print(q); print(pd.DataFrame(A).to_string(index=False)); print(E.round(4).to_string(index=False)); print(w.round(3))
h=p.groupby("hour").agg(n=("gmv","size"),cm=("cm_pre_store","sum"),s=("store_cost","sum")); print(((h.cm-h.s)/h.n).round(1).head(8).to_dict())
print(city.round(1), "night total",cm(N,sn.cost.sum()),"day total",cm(D,0),"breakeven/store-night",sn.cost.iloc[0]/N.cm_pre_store.mean())
