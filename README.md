# Zippto Night Owl
Run: `python pipeline.py <raw data folder>`, then `streamlit run app.py`.

## CFO memo: should Zippto continue midnight-to-4 AM delivery?
**Restrict it.** Since launch (28 Sep to 22 Nov 2026) night orders lost ₹6.32 lakh (₹21.52 per order); day orders made ₹140.3 lakh.
- Close night service in Gurugram and Hyderabad (−₹51 and −₹52 per order; ₹5.29 lakh combined loss).
- Keep Bengaluru and Mumbai on review (−₹2 and −₹9 per order) with a volume target.
- End blanket free delivery: night orders rose 14.9%, but contribution per assigned user fell ₹14.16 (95% CI ₹7.93–20.39), and the weekly lift faded from 36.6% to about 0%.
- Break-even is about 47 orders per store-night against 33 today (+44%). At +20% volume the loss is still about ₹3.46 lakh.

Risks: closing may affect daytime retention (not measured); 8 weeks of data; refunds are not deducted in the base margin, per the stated formula.

## Assumptions
`Z` timestamps are UTC, others IST. Duplicates share order_id and status. Refunds take the original order's time. Store cost covers every night-enabled store-night.

## Repository
`sql/queries.sql` answers the 12 questions (`python run_sql.py <raw folder>`). `pipeline.py` builds the cleaned data and experiment tables. `app.py` is the Streamlit dashboard. `Zippto_report.pdf` is the report.
