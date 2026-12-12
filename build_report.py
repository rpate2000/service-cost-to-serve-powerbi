"""Builds specific PBIR pages atop the checked-in Microsoft CLI scaffold."""
import hashlib,json,argparse
from pathlib import Path
from model_source import build_model,js,put
ROOT=Path(__file__).parent
BLUE='#075BA8'
INK='#172A42'
MUTED='#415D76'
ACCENT='#006978'
PAPER='#EFF8FC'
SCHEMA='item/report/definition/'
SIZE=(1440,900)
THEME='GlacierCircuit-3e71c220.json'

def literal(s):return {"expr":{"Literal":{"Value":s}}}
def string(s):return literal("'"+s.replace("'","''")+"'")
def color(hex_):return {"solid":{"color":string(hex_)}}
def form(**props):return [{"properties":props}]
def field(kind,table,prop):
    return {kind:{"Expression":{"SourceRef":{"Entity":table}},"Property":prop}}
def proj(table,prop,kind):
    return {"field":field(kind,table,prop),"queryRef":f"{table}.{prop}","nativeQueryRef":prop}
def column(t,p):return proj(t,p,"Column")
def measure(p):return proj("Journey",p,"Measure")

def build(root):
    report=root/'ServiceCost.Report'
    base=report/'definition'
    def title(s):return form(show=literal("true"),text=string(s),fontSize=literal("14D"),fontColor=color(INK))
    def wrap(name):
        return {"title":title(name),"padding":form(top=literal("8D"),bottom=literal("8D"),left=literal("8D"),right=literal("8D"))}
    def visual(page,key,kind,box,roles=None,objects=None,name=None,order=0,sort=None):
        aid=hashlib.sha1((page+key).encode()).hexdigest()[:20]
        x,y,w,h=box
        v=dict(visualType=kind)
        if roles:
            v["query"]={"queryState":{r:{"projections":ps} for r,ps in roles.items()}}
            if sort:v["query"]["sortDefinition"]={"sort":[{"field":sort["field"],"direction":"Ascending"}]}
        if objects:v["objects"]=objects
        if name:v["visualContainerObjects"]=wrap(name)
        if kind=="textbox":
            v["visualContainerObjects"]={"background":form(show=literal("false")),"border":form(show=literal("false"))}
        js(base/'pages'/page/'visuals'/aid/'visual.json',SCHEMA+'visualContainer/2.9.0',
            name=aid,position=dict(x=x,y=y,z=1000+order,tabOrder=1000+order,width=w,height=h),visual=v)
    def text(page,key,box,value,px,c=INK,order=0):
        props={"paragraphs":[{"textRuns":[{"value":value,"textStyle":{"fontFamily":"Segoe UI Semibold","fontSize":f"{px}px","color":c}}],"horizontalTextAlignment":"left"}]}
        visual(page,key,"textbox",box,objects={"general":[{"properties":props}]},order=order)
    def slicer(page,key,x,dim,col):
        visual(page,key,"slicer",(x,146,262,77),{"Values":[column(dim,col)]},
            objects={"data":form(mode=string("Dropdown")),"header":form(show=literal("true"),text=string(key))},order=x)
    first=json.loads((base/'pages'/'pages.json').read_text())["pageOrder"][0]
    second,third="0d4176ef9bb2aa9f32ae","051121dc8d4811ac2e10"
    pages={first:('01   Cost observatory','Are cheaper entry channels actually lowering service costs?'),second:('02   Variance bridge','Separate changes in volume, mix and unit cost before taking action.'),third:('03   Repeat-contact evidence','Find concentrated follow-up cost, then check the denominator.')}
    js(base/'pages'/'pages.json',SCHEMA+'pagesMetadata/1.1.0',pageOrder=list(pages),activePageName=first)
    for page,(heading,subtitle) in pages.items():
        js(base/'pages'/page/'page.json',SCHEMA+'page/2.1.0',name=page,displayName=heading,displayOption="FitToPage",width=SIZE[0],height=SIZE[1],objects={"background":form(color=color(PAPER),transparency=literal("0D"))})
        text(page,"kicker",(36,6,1320,38),"SERVICE ECONOMICS LAB  /  SYNTHETIC PORTFOLIO CASE  /  2025",13,ACCENT,1)
        text(page,"heading",(36,40,1350,75),heading,37,INK,2)
        text(page,"subtitle",(36,102,1350,47),subtitle,19,MUTED,3)
        slicer(page,"Entry channel",36,"Origin","EntryChannel")
        slicer(page,"Service family",313,"Service","ServiceName")
        if page!=second:slicer(page,"Opening half",590,"Month","PeriodGroup")
        text(page,"footer",(36,845,1350,45),
         "Model scope: labor only · opening-month cohorts · repeat ≠ avoidable cost · see the GitHub project for lineage and tests.",15,MUTED,990)
    for i,metric in enumerate(["Journeys","Labor cost","Cost per journey","7-day repeat rate"]):
        visual(first,metric,"card",(36,250+146*i,280,128),{"Values":[measure(metric)]},name=metric,order=400+i)
    month=column("Month","MonthName")
    visual(first,"trend","lineChart",(340,250,1064,350),{"Category":[month],"Y":[measure("Cost per journey")]},name="01 / Monthly cost per journey · USD",order=500,sort=month)
    visual(first,"cost channels","clusteredBarChart",(340,620,1064,216),{"Category":[column("Origin","EntryChannel")],"Y":[measure("Repeat labor cost")]},name="02 / Seven-day repeat labor by entry channel · USD",order=501)
    for i,metric in enumerate(["H1 labor cost","H2 labor cost","Cost change","Bridge tie-out"]):
        visual(second,metric,"card",(36+344*i,216,326,116),{"Values":[measure(metric)]},name=metric,order=400+i)
    visual(second,"bridge","waterfallChart",(36,350,864,476),{"Category":[column("BridgeStage","StageName")],"Y":[measure("Bridge step")]},name="01 / H2 minus H1 · additive USD bridge",order=500)
    visual(second,"bridge groups","tableEx",(920,350,484,476),{"Values":[column("Service","ServiceName")]+[measure(m) for m in ["Mix effect","Unit cost effect","Cost change"]]},name="02 / Variance drivers by service family",order=501)
    visual(third,"repeat rate","clusteredBarChart",(36,235,490,437),{"Category":[column("Origin","EntryChannel")],"Y":[measure("7-day repeat rate")]},name="01 / Share of journeys with a follow-up in 7 days",order=500)
    visual(third,"cohort evidence","tableEx",(546,235,858,437),{"Values":[column("Origin","EntryChannel"),column("Service","ServiceName")]+[measure(m) for m in ["Journeys","Repeat journeys","7-day repeat rate","Repeat labor cost","Cost tie-out"]]},name="02 / Cohort evidence · cost tie-out should be zero",order=501)
    text(third,"interpretation",(36,690,1300,75),"Action: start with Digital access journeys that enter through self-service. Read a sample before calling the follow-ups avoidable.",20,INK,900)
    r=json.loads((base/'report.json').read_text())
    r["themeCollection"]["customTheme"]={"name":THEME,"reportVersionAtImport":r["themeCollection"]["baseTheme"]["reportVersionAtImport"],"type":"RegisteredResources"}
    r["resourcePackages"]=[p for p in r["resourcePackages"] if p["name"]!="RegisteredResources"]
    r["resourcePackages"].append({"name":"RegisteredResources","type":"RegisteredResources","items":[{"name":THEME,"path":THEME,"type":"CustomTheme"}]})
    put(base/'report.json',json.dumps(r,indent=2)+'\n')
    theme_dir=report/'StaticResources'/'RegisteredResources'
    retired=theme_dir/'Instrument-4da63425.json'
    retired.unlink(missing_ok=True)
    put(theme_dir/THEME,json.dumps({"name":THEME,"dataColors":[BLUE,"#007C8F","#4A6AAC","#2175A2","#5B598A"],"background":"#FFFFFF","foreground":INK,"tableAccent":BLUE,"good":"#006978","bad":"#4D4B95","neutral":"#536984","textClasses":{"label":{"fontFace":"Segoe UI","fontSize":11},"title":{"fontFace":"Segoe UI Semibold","fontSize":14},"callout":{"fontFace":"Segoe UI Semibold","fontSize":26}}},indent=2)+'\n')
    build_model(root)
if __name__=="__main__":
    args=argparse.ArgumentParser();args.add_argument("--root",type=Path,default=ROOT/"native");a=args.parse_args();build(a.root)
