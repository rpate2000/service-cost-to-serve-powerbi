"""Derive the browser cube from the same synthetic source as the Power BI model."""
import json
from pathlib import Path
from simulate import generate, ORIG, SERV, PERIODS, SEED

out=Path(__file__).with_name("service-data.js")
data=generate()
metrics=['cases','touches','cost_cents','repeat_cases','repeat_cost_cents']
rows=[[m,o,s,*[data[m,o,s][k] for k in metrics]] for m in range(1,13) for o,_ in ORIG for s,_ in SERV]
overview=data[0,0,0]
assert all(sum(r[3+i] for r in rows)==overview[k] for i,k in enumerate(metrics))
obj=dict(schema=1,seed=SEED,metrics=metrics,periods=PERIODS,entry=ORIG,services=SERV,rows=rows)
out.write_text('globalThis.SERVICE_CUBE='+json.dumps(obj,separators=(',',':'))+';\n',encoding='utf-8')
print(f'{len(rows)} cohorts; {overview["cases"]:,} journeys; {overview["touches"]:,} handling events')
