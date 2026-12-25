from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import pandas as pd
for n,f in (("R","DejaVuSans"),("B","DejaVuSans-Bold")): pdfmetrics.registerFont(TTFont(n,f"/usr/share/fonts/truetype/dejavu/{f}.ttf"))
pdfmetrics.registerFontFamily("R",normal="R",bold="B")
S=getSampleStyleSheet()
for k in ("Title","Heading2","BodyText"): S[k].fontName="R" if k=="BodyText" else "B"
story=[]
H=lambda t:story.append(Paragraph(t,S["Heading2"]))
P=lambda *t:story.extend(Paragraph(x,S["BodyText"]) for x in t)
def T(rows): story.append(Table([[Paragraph(str(c),S["BodyText"]) for c in r] for r in rows],style=[("GRID",(0,0),(-1,-1),.4,"grey"),("VALIGN",(0,0),(-1,-1),"TOP")]))
story.append(Paragraph("Should Zippto continue midnight-to-4 AM delivery?",S["Title"]))
P("CFO memo. Period: 28 Sep to 22 Nov 2026.")
H("Recommendation"); P("<b>Restrict it.</b> Night delivery destroys value as run today. Close it in Gurugram and Hyderabad, keep Bengaluru and Mumbai on a volume target, and end blanket free delivery.")
H("Evidence"); P("1. Night orders lost ₹6.32 lakh (₹21.52 per order); day orders earned ₹140.3 lakh (₹97.17 per order).",
"2. A night store needs about 47 orders a night to break even and gets about 33.",
"3. Free delivery raised night orders 14.9% but cut contribution per assigned user by ₹14.16.")
H("Financial and city view"); P("Gurugram (−₹50.65 per night order) and Hyderabad (−₹52.14) lost ₹5.29 lakh combined. Mumbai (−₹9.41) and Bengaluru (−₹1.77) are closer to break-even. At 20% more volume the network would still lose about ₹3.46 lakh.")
H("Actions"); P("Review Bengaluru and Mumbai store by store after four weeks; close any night store that stays below 47 orders a night. Track daytime retention in the closed cities.")
H("Experiment"); P("Users were assigned to groups, and pre-period order counts were balanced (standardized difference −0.002). The weekly night-order lift faded from 36.6% to about zero, which points to a novelty effect.")
H("Risks and decision"); P("The closure saving assumes night customers in those cities do not reduce daytime orders; this is untested. Only 8 weeks of post-launch data exist. <b>Decision: restrict, do not expand.</b>")
story.append(PageBreak()); H("The 12 answers (queries: sql/queries.sql)")
T([["Q","Measure","Answer"],[1,"Delivered orders, 16 weeks","316,981"],[2,"Net GMV since launch","Bengaluru ₹32,123,772; Mumbai ₹29,164,027; Gurugram ₹17,017,373; Hyderabad ₹16,815,853"],[3,"Night order share","16.89%"],[4,"AOV night / day","₹475.08 / ₹575.30"],[5,"On time night / day","80.31% / 66.58%"],[6,"Contribution per order night / day","−₹21.52 / ₹97.17"],[7,"Worst city per night order","Hyderabad, −₹52.14"],[8,"Night repeat rate","85.72%"],[9,"Refund rate night / day","2.72% / 1.81%"],[10,"Duplicate rows removed","3,702"],[11,"Raw UTC rows","102,224"],[12,"Night orders per assigned user","Free 0.7467, control 0.6501, lift 14.86%"]])
H("Data cleaning")
T([["Issue","Rows","Treatment"],["Duplicate order_id and status",3702,"Removed one copy; copies agreed after time and city fixes"],["Test orders",900,"Removed after deduplication"],["Non-standard city spellings (raw)","102,359","Mapped to 4 cities"],["UTC timestamps (legacy_pos, Z suffix)","102,224","Added 5 h 30 min"],["Refund rows (negative)","10,005","Linked to the original order; all matched"],["Cancelled orders","8,661","Excluded from delivered analysis"],["Missing promo code (raw)","280,899","Kept: no promo"],["Missing delivery time (raw)","18,921","Cancelled and refund rows; none delivered"]])
P("340,249 raw − 3,702 duplicates − 900 test = 335,647 rows: 316,981 delivered, 10,005 refunds, 8,661 cancelled.")
H("Unit economics"); P("Contribution = 22% × (GMV − discount) + delivery fee − hourly rider cost − ₹7 packaging − night store cost. Store cost is ₹2,300 for each of 16 night stores on each of 56 nights (896 store-nights, none empty). Night hours 0 to 3 each lose about ₹21 to ₹22 per order. Refunds are not deducted, following the stated formula; deducting 22% of refunds gives −₹24.36 night and ₹94.88 day.")
H("Experiment results per assigned user, since launch"); e=pd.read_csv("experiment.csv")
T([["Metric","Free","Control","Difference (95% CI)","p"]]+[[r.metric,f"{r.free:.3f}",f"{r.control:.3f}",f"{r['diff']:.3f} ({r.lo:.3f} to {r.hi:.3f})",f"{r.p:.3g}"] for _,r in e.iterrows()])
P("cm is contribution in ₹; pre is pre-launch orders. Welch t-tests on all 42,000 assigned users.")
H("Weekly night-order lift"); w=pd.read_csv("experiment_weekly.csv"); T([["Week"]+list(w.week),["Lift %"]+[f"{v:.1f}" for v in w.lift_pct]])
H("Limitations"); P("City recommendations are observational. Not yet done: demand forecast, daytime-behaviour study, chatbot, AOV significance test and city balance check.")
SimpleDocTemplate("Zippto_report.pdf",leftMargin=45,rightMargin=45,topMargin=36,bottomMargin=36).build(story)
