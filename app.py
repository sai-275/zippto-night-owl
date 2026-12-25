import json, pandas as pd, plotly.express as px, plotly.graph_objects as go, streamlit as st
st.set_page_config("Zippto Night Owl", layout="wide")
d=pd.read_csv("orders_clean.csv.gz",parse_dates=["date"]); sn=pd.read_csv("store_nights.csv",parse_dates=["date"])
st.title("Zippto Night Owl: is night delivery making money?")
city=st.sidebar.multiselect("City",sorted(d.city.unique()),sorted(d.city.unique()))
seg=st.sidebar.radio("Orders",["All","Night","Day"])
a,b=st.sidebar.slider("Hours (IST)",0,23,(0,23))
start=pd.Timestamp(st.sidebar.date_input("From",pd.Timestamp("2026-09-28")))
x=d[d.city.isin(city)&d.hour.between(a,b)&(d.date>=start)]
if seg!="All": x=x[x.night==(seg=="Night")]
s=sn[sn.city.isin(city)&(sn.date>=start)]
if seg=="Day": s=s.iloc[0:0]
# full store cost when all night hours are selected, otherwise the allocated share
store=s.cost.sum() if (a==0 and b>=3) else x.store_cost.sum()
rec,ans,dq,eco,perf,ex,rep=st.tabs(["Recommendations","12 answers","M1 Data quality","M2 Unit economics","Performance","M4 Experiment","Report"])
with rec:
    st.markdown(open("README.md",encoding="utf-8").read().split("## CFO memo")[1].split("## Assumptions")[0].split("\n",1)[1])
with ans:
    A=pd.read_csv("answer_table.csv",dtype=str)
    A["answer"]=A.measure+": "+A.value
    st.table(A.groupby(A.question.astype(int)).answer.agg("; ".join))
with dq:
    st.table(pd.Series(json.load(open("data_quality.json")),name="value").astype(str))
with eco:
    if x.empty: st.info("No orders for these filters.")
    else:
        steps={"GMV":x.gmv.sum(),"Discounts":-x.discount.sum(),"Cost of goods":-0.78*(x.gmv-x.discount).sum(),"Delivery fees":x.delivery_fee.sum(),"Rider":-x.rider.sum(),"Packaging":-x["pack"].sum(),"Night stores":-store}
        st.metric("Contribution margin",f"₹{sum(steps.values()):,.0f}")
        st.plotly_chart(go.Figure(go.Waterfall(x=list(steps)+["Contribution"],y=list(steps.values())+[0],measure=["relative"]*len(steps)+["total"])))
        h=x.groupby("hour")[["cm_pre_store","store_cost"]].mean()
        st.plotly_chart(px.bar(h.cm_pre_store-h.store_cost,title="Contribution per order by hour (₹)"))
        t=x.groupby("city")[["cm_pre_store","store_cost"]].sum()
        st.plotly_chart(px.bar(t.cm_pre_store-t.store_cost,title="Contribution by city (₹)"))
with perf:
    c1,c2,c3=st.columns(3)
    c1.metric("Delivered orders",f"{len(x):,}"); c2.metric("Average order value",f"₹{x.gmv.mean():,.0f}"); c3.metric("On time",f"{x.on_time.mean():.1%}")
    st.plotly_chart(px.line(x.groupby("date").size(),title="Orders per day"))
    st.plotly_chart(px.bar(x.groupby("city").gmv.sum()-x.groupby("city").refund.sum(),title="Net GMV by city (₹)"))
with ex:
    st.caption("All assigned users since launch; sidebar filters do not apply.")
    st.dataframe(pd.read_csv("experiment.csv"))
    st.plotly_chart(px.line(pd.read_csv("experiment_weekly.csv"),x="week",y="lift_pct",title="Night-order lift by week (%)"))
with rep:
    st.download_button("Download report with CFO memo (PDF)",open("Zippto_report.pdf","rb").read(),"Zippto_report.pdf")
