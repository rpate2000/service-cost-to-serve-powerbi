"""Deterministic service episodes and activity-based costs. Python 3.10+, stdlib."""
import argparse,csv,datetime as dt,json,random
from pathlib import Path
ORIG=[(1,"Self-service"),(2,"Messaging"),(3,"Phone"),(4,"Branch")]
SERV=[(1,"Cards"),(2,"Deposits"),(3,"Merchant support"),(4,"Digital access"),(5,"Transfers")]
RATE={1:16,2:64,3:123,4:172} # synthetic US cents per handling minute
PERIODS=[f"2025-{m:02d}" for m in range(1,13)]
N_MONTH=20000
SEED=190503
FIELDS={
"Origin":["OriginID","EntryChannel"],"Service":["ServiceID","ServiceName"],
"Month":["MonthID","MonthName","PeriodGroup"],"BridgeStage":["StageID","StageName"],
"Journey":["JourneyID","MonthID","OriginID","ServiceID","TouchCount","Repeat7Day","CostCents","RepeatCostCents"],
"Touch":["JourneyID","MonthID","OriginID","ServiceID","TouchSeq","HandlingChannel","LagDays","HandleMinutes","RateCents","LaborCents","IsRepeat7Day"]}
def rows(per_month=N_MONTH,seed=SEED):
    rng=random.Random(seed)
    key=0
    for month in range(1,13):
        for _ in range(per_month):
            key+=1
            service=rng.choices([1,2,3,4,5],[25,22,11,23,19])[0]
            weights=[26,31,34,9] if month<7 else [40,30,23,7]
            origin=rng.choices([1,2,3,4],weights)[0]
            friction=(.17,.12,.23,.30,.21)[service-1]+(.18 if origin==1 else .01)
            if month>=7 and service in (3,4) and origin==1: friction+=.13
            total=1+(rng.random()<friction)+(rng.random()<friction*.55)+(rng.random()<.06)
            lag=0; output=[]
            for n in range(total):
                if n: lag+=rng.choices([1,2,3,5,8],[28,25,22,14,11])[0]
                channel=origin if n==0 else rng.choices([1,2,3,4],[8,16,65,11])[0]
                mins=max(1,round(rng.triangular(1,26,[3,7,11,14][channel-1])+service*.8+(n>0)*2))
                rate=RATE[channel]+((7 if channel>=3 else 3) if month>=7 else 0)
                output.append((key,month,origin,service,n+1,ORIG[channel-1][1],lag,mins,rate,mins*rate,int(n>0 and lag<=7)))
            cost=sum(t[-2] for t in output)
            repeatcost=sum(t[-2] for t in output if t[-1])
            yield (key,month,origin,service,total,int(repeatcost>0),cost,repeatcost),output

def stat():
    return dict(cases=0,cost_cents=0,repeat_cases=0,repeat_cost_cents=0,touches=0)
def generate(folder=None,per_month=N_MONTH):
    facts={}
    dims={"BridgeStage":[(1,"Volume"),(2,"Entry & service mix"),(3,"Within-cohort unit cost")],"Origin":ORIG,"Service":SERV,"Month":[(i,m,"H1" if i<=6 else "H2") for i,m in enumerate(PERIODS,1)]}
    fds=[]
    def open_writer(table):
        fp=(folder/(table+".csv")).open("w",newline="",encoding="utf-8")
        fds.append(fp)
        w=csv.writer(fp)
        w.writerow(FIELDS[table])
        return w
    if folder is not None:
        folder.mkdir(parents=True,exist_ok=True)
        for t, rs in dims.items():open_writer(t).writerows(rs)
        jw,tw=open_writer("Journey"),open_writer("Touch")
    for j, ts in rows(per_month):
        _,m,o,s,n,rep,c,rc=j
        if folder is not None: jw.writerow(j);tw.writerows(ts)
        for k in [(0,0,0),(m,0,0),(m,o,s),(1 if m<=6 else 2,o,s,"half"),(1 if m<=6 else 2,o,0,"half"),(1 if m<=6 else 2,0,s,"half"),(1 if m<=6 else 2,0,0,"half")]:
            d=facts.setdefault(k,stat());d["cases"]+=1;d["cost_cents"]+=c;d["repeat_cases"]+=rep;d["repeat_cost_cents"]+=rc;d["touches"]+=n
    for fp in fds:fp.close()
    return facts

def bridge(facts,origin=0,service=0):
    groups=[(o,s) for o,_ in ORIG for s,_ in SERV if (not origin or origin==o) and (not service or service==s)]
    a=[facts.get((1,o,s,"half"),stat()) for o,s in groups]
    b=[facts.get((2,o,s,"half"),stat()) for o,s in groups]
    n1=sum(d["cases"] for d in a); n2=sum(d["cases"] for d in b)
    if not n1 or not n2: return None
    c1=sum(d["cost_cents"] for d in a); c2=sum(d["cost_cents"] for d in b)
    baseline=[x["cost_cents"]/x["cases"] if x["cases"] else (y["cost_cents"]/y["cases"] if y["cases"] else 0) for x,y in zip(a,b)]
    mix=sum(y["cases"]*p for y,p in zip(b,baseline))
    volume=(n2-n1)*c1/n1
    return dict(change_cents=c2-c1,volume_cents=volume,mix_cents=mix-c1-volume,unit_cost_cents=c2-mix)
def main():
    p=argparse.ArgumentParser();p.add_argument("--data",default="./data");p.add_argument("--per-month",type=int,default=N_MONTH);a=p.parse_args()
    if a.per_month < 1: p.error("--per-month must be positive")
    data=Path(a.data).resolve(); f=generate(data,a.per_month)
    print(json.dumps({"totals":f[0,0,0],"H1":f[1,0,0,"half"],"H2":f[2,0,0,"half"],"bridge":bridge(f),"data":str(data)},indent=2))
if __name__=="__main__":main()
