"""Create data-backed SVG previews from real PBIR positions and synthetic facts.
These are not captures of Power BI Desktop or its renderer.
"""
import html,json,math
from pathlib import Path
from simulate import ORIG,SERV,generate,bridge
HERE=Path(__file__).resolve().parent
ROOT=HERE/'native'/'ServiceCost.Report'/'definition'/'pages'
INK='#172a42'; BLUE='#075ba8'; CYAN='#006978'; MUTED='#415d76'; LINE='#c5dce9'; PANEL='#fcfeff'; PALE='#e9f5fb'; LILAC='#4d4b95'
F=generate()
fmt=lambda x:f"${x:,.2f}" if x>=0 else f"−${abs(x):,.2f}"
compact=lambda x:f"${x/1000:,.0f}k" if x>=0 else f"−${abs(x)/1000:,.0f}k"
pct=lambda x:f"{100*x:.1f}%"
def read(p):return json.loads(p.read_text())
def attr(v):return html.escape(str(v),quote=True)
def tag(name,**kwargs):
    return '<'+name+' '+' '.join(f'{k.replace("_","-")}="{attr(v)}"' for k,v in kwargs.items())+'/>'
class Draw:
    def __init__(self):self.s=[]
    def r(self,x,y,w,h,fill=PANEL,stroke=None,rad=0):
        self.s.append(tag('rect',**dict(x=x,y=y,width=w,height=h,fill=fill,rx=rad,**({'stroke':stroke} if stroke else {}))))
    def l(self,x1,y1,x2,y2,color=LINE,sw=1):
        self.s.append(tag('line',x1=x1,x2=x2,y1=y1,y2=y2,stroke=color,stroke_width=sw))
    def t(self,x,y,s,size=16,color=INK,w=400,align='start'):
        self.s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{w}" text-anchor="{align}">{attr(s)}</text>')
    def title(self,x,y,s):self.t(x,y,s,17,INK,700)
    def circ(self,x,y,r,color=BLUE):
        self.s.append(tag('circle',cx=x,cy=y,r=r,fill=color))
def literal(o):return o['expr']['Literal']['Value'].strip("'")
def table(d,x,y,w,h,headers,rows,widths):
    top=y+52; d.r(x+10,top-18,w-20,30,PALE,None,6)
    ax=[x+20+sum(widths[:i])*(w-40) for i in range(len(widths))]
    for xp,k in zip(ax,headers):d.t(xp,top+2,k,13,MUTED,650)
    for i,row in enumerate(rows):
        yp=top+34+i*31
        if yp>y+h-22:break
        if i%2:d.r(x+10,yp-19,w-20,30,'#f0f8fc',None,3)
        d.l(x+12,yp+12,x+w-12,yp+12,LINE,.55)
        for xp,p in zip(ax,row):d.t(xp,yp,p,14,INK,550 if xp==ax[0] else 400)
def hbars(d,x,y,w,h,values,labels,format_):
    left=x+132; right=x+w-66; yt=y+55
    gap=(h-68)/len(values); mx=max(values)*1.1
    for i,(v,k) in enumerate(zip(values,labels)):
        yy=yt+gap*i; length=(right-left)*v/mx
        d.t(left-12,yy+15,k,14,MUTED,550,'end')
        d.r(left,yy,right-left,19,PALE,None,5)
        d.r(left,yy,max(1,length),19,BLUE if i else CYAN,None,5)
        d.t(min(right+8,left+length+8),yy+15,format_(v),14,INK,600)
def trend(d,x,y,w,h):
    vals=[F[m,0,0]['cost_cents']/F[m,0,0]['cases']/100 for m in range(1,13)]
    lo=math.floor(min(vals)*2)/2-.5; hi=math.ceil(max(vals)*2)/2+.5
    l=x+70;r=x+w-40;t=y+66;b=y+h-42
    ys=lambda v:b-(v-lo)/(hi-lo)*(b-t)
    xs=lambda i:l+i*(r-l)/11
    for i in range(5):
        v=lo+(hi-lo)*i/4; p=ys(v); d.l(l,p,r,p)
        d.t(l-12,p+4,fmt(v),12,MUTED,500,'end')
    for i,m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()):
        d.t(xs(i),b+24,m,13,MUTED,500,'middle')
    pts=' '.join(f'{xs(i)},{ys(v)}' for i,v in enumerate(vals))
    d.s.append(tag('polyline',points=pts,fill='none',stroke=BLUE,stroke_width=3,stroke_linejoin='round'))
    for i,v in enumerate(vals):d.circ(xs(i),ys(v),4)
    d.l((xs(5)+xs(6))/2,t,(xs(5)+xs(6))/2,b,CYAN,1)
    d.t(xs(5)-4,t-7,'H1',12,CYAN,600,'end'); d.t(xs(6)+4,t-7,'H2',12,CYAN,600)
def waterfall(d,x,y,w,h):
    f=bridge(F); steps=[f[k]/100 for k in ('volume_cents','mix_cents','unit_cost_cents','change_cents')]
    stages=[0,steps[0],steps[0]+steps[1],steps[3]]
    lo=min(stages)-24000;hi=max(stages)+27000
    l=x+83;r=x+w-30;t=y+56;b=y+h-69
    ys=lambda v:b-(v-lo)/(hi-lo)*(b-t)
    for v in [-200_000,-150_000,-100_000,-50_000,0]:
        p=ys(v);d.l(l,p,r,p,LINE,1 if v else 2)
        d.t(l-10,p+4,compact(v),12,MUTED,500,'end')
    span=(r-l)/4; box=span*.55
    for i,(v,k) in enumerate(zip(steps,['Volume','Entry & service mix','Within-cohort cost','Net change'])):
        cx=l+(i+.5)*span; a=stages[i] if i<3 else 0; dest=a+v
        bar_top=min(ys(a),ys(dest));bh=max(2,abs(ys(a)-ys(dest)))
        d.r(cx-box/2,bar_top,box,bh,(CYAN if i<3 and v<0 else LILAC if i<3 else BLUE),None,3)
        if i<3:d.l(cx+box/2,ys(dest),cx+span-box/2,ys(dest),MUTED)
        d.t(cx,b+26,k,13,MUTED,600,'middle')
        d.t(cx,b+47,fmt(v),14,INK,650,'middle')
def render(pid,output):
    page=read(ROOT/pid/'page.json'); d=Draw(); d.r(0,0,page['width'],page['height'],'#eff8fc')
    d.r(0,0,8,page['height'],CYAN)
    d.r(1130,14,275,25,PALE,LINE,4); d.t(1393,31,'ILLUSTRATED PREVIEW  ·  NOT A SCREENSHOT',10,CYAN,700,'end')
    visuals=map(read,(ROOT/pid/'visuals').glob('*/visual.json'))
    vals=F[0,0,0]
    for v in sorted(visuals,key=lambda v:v['position']['z']):
        pos=v['position'];x,y,w,h=[pos[k] for k in ('x','y','width','height')]; q=v['visual']; kind=q['visualType']; order=pos['z']-1000
        if kind=='textbox':
            p=q['objects']['general'][0]['properties']['paragraphs'][0]['textRuns'][0]; st=p['textStyle']; size=int(st['fontSize'][:-2]); d.t(x+1,y+min(h-6,size+7),p['value'],size,st['color'],700 if size>30 else 540); continue
        if kind=='slicer':
            name=literal(q['objects']['header'][0]['properties']['text'])
            d.r(x,y,w,h,PANEL,LINE,7);d.t(x+13,y+24,name,13,MUTED,650)
            d.r(x+11,y+35,w-22,31,'#f5fbfe',LINE,5);d.t(x+21,y+56,'All',14);d.t(x+w-22,y+55,'▾',13,CYAN,750,'end');continue
        d.r(x,y,w,h,PANEL,LINE,9)
        name=literal(q['visualContainerObjects']['title'][0]['properties']['text'])
        d.title(x+16,y+29,name)
        if kind=='card':
            mapping={'Journeys':f"{vals['cases']:,}",'Labor cost':fmt(vals['cost_cents']/100),'Cost per journey':fmt(vals['cost_cents']/100/vals['cases']),'7-day repeat rate':pct(vals['repeat_cases']/vals['cases']),'H1 labor cost':fmt(F[1,0,0,'half']['cost_cents']/100),'H2 labor cost':fmt(F[2,0,0,'half']['cost_cents']/100),'Cost change':fmt(bridge(F)['change_cents']/100),'Bridge tie-out':'$0.00'}
            d.t(x+16,y+81,mapping[name],34,BLUE,710)
        elif kind=='lineChart':trend(d,x,y,w,h)
        elif kind=='waterfallChart':waterfall(d,x,y,w,h)
        elif kind=='clusteredBarChart':
            fs=[[sum(F[m,o,s][k] for s,_ in SERV for m in range(1,13)) for k in ('cases','repeat_cases','repeat_cost_cents')] for o,_ in ORIG]
            use_pct='repeat' in name.lower() and 'share' in name.lower()
            hbars(d,x,y,w,h,[v[1]/v[0] if use_pct else v[2]/100 for v in fs],[k for _,k in ORIG],pct if use_pct else compact)
        elif kind=='tableEx':
            if 'Variance' in name:
                rows=[]
                for sk,label in SERV:
                    v=bridge(F,service=sk)
                    rows.append((label,compact(v['mix_cents']/100),compact(v['unit_cost_cents']/100),fmt(v['change_cents']/100)))
                table(d,x,y,w,h,['Service','Mix','Unit cost','Net change'],rows,[.33,.19,.19,.29])
            else:
                rows=[]
                for oid,label in ORIG:
                    for sid,service in SERV:
                        f=[sum(F[m,oid,sid][k] for m in range(1,13)) for k in ('cases','repeat_cases','repeat_cost_cents')]
                        rows.append((label,service,f'{f[0]:,}',f'{f[1]:,}',pct(f[1]/f[0]),compact(f[2]/100),'$0.00'))
                table(d,x,y,w,h,['Entry channel','Service','Journeys','Repeats','7d rate','Repeat labor','Tie-out'],rows,[.18,.21,.105,.115,.095,.15,.145])
    title=page['displayName']
    output.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {page["width"]} {page["height"]}" role="img" aria-labelledby="title description" font-family="Segoe UI,Arial,sans-serif"><title id="title">{attr(title)} modeled preview</title><desc id="description">Data-backed reconstruction of the Power BI page from its project files. Not an application screenshot.</desc>{"".join(d.s)}</svg>\n',encoding='utf-8')
if __name__=='__main__':
    for pid,slug in zip(read(ROOT/'pages.json')['pageOrder'],['cost-observatory','variance-bridge','repeat-contact-evidence']):
        render(pid,HERE/f'preview-{slug}.svg')
