'use strict';
const $=id=>document.getElementById(id),c=globalThis.SERVICE_CUBE,E=globalThis.ServiceEngine;
const digits=new Intl.NumberFormat('en-US'),usd=new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'});
const months=new Intl.DateTimeFormat('en-US',{month:'short',timeZone:'UTC'});
const val=(id,key)=>$(id).value=String(key);
function choices(id,label,rows){$(id).append(new Option(label,0),...rows.map(([k,l])=>new Option(l,k)))}
choices('service','All services',c.services);
choices('entry','All channels',c.entry);
function node(tag,cls,txt){const e=document.createElement(tag);if(cls)e.className=cls;if(txt!==undefined)e.textContent=txt;return e}
function choiceText(id){return $(id).selectedOptions[0].text}
let result;
function render(){
  result=E.compile(c,{period:$('period').value,service:Number($('service').value),entry:Number($('entry').value),cut:Number($('cut').value)});
  const {totals:t,cut,monthly}=result;
  $('cut-pct').value=cut+'%';$('cut').setAttribute('aria-valuetext',cut+' percent less handling time');
  $('summary').textContent=choiceText('period')+' · '+choiceText('service')+' · '+choiceText('entry')+' · Modeled savings: '+usd.format(t.savingsHundredths/10000)+'.';
  $('journeys').textContent=digits.format(t.journeys);$('repeat').textContent=t.journeys?(t.repeatJourneys/t.journeys*100).toFixed(1)+'%':'—';
  $('baseline').textContent=usd.format(t.laborCents/100);$('scenario').textContent=usd.format(t.scenarioHundredths/10000);
  $('trend-note').textContent=cut?'Two costs at the same volume; scenario assumes '+cut+'% less repeat handling time.':'No scenario adjustment selected. Move the slider to test a change.';
  const top=Math.max(1,...monthly.map(x=>x.laborCents));
  const rows=monthly.map(row=>{
    const label=months.format(new Date(row.month+'-01T00:00:00Z'));
    const r=node('div','m-row'),track=node('div','bar-track'),baseline=node('div','bar old'),scenario=node('div','bar new');
    baseline.style.setProperty('--w',(row.laborCents/top*100)+'%');scenario.style.setProperty('--w',(row.scenarioHundredths/100/top*100)+'%');
    track.setAttribute('aria-hidden','true');track.append(baseline,scenario);
    const br=usd.format(row.laborCents/100),sr=usd.format(row.scenarioHundredths/10000);
    r.setAttribute('aria-label',label+': baseline '+br+', scenario '+sr);
    r.append(node('span','m-label',label),track,node('span','m-text',sr));return r;
  });
  $('trend-rows').replaceChildren(...rows);
}
for(const id of ['service','entry','period'])$(id).addEventListener('change',render);
$('cut').addEventListener('input',render);
$('reset').addEventListener('click',()=>{val('period','All');val('service',0);val('entry',0);val('cut',0);render()});
$('export').addEventListener('click',()=>{
  const u=URL.createObjectURL(new Blob([E.csv(result)],{type:'text/csv;charset=utf-8'}));
  const a=node('a');a.href=u;a.download='service-cost-'+result.period.toLowerCase()+'-s'+result.service+'-e'+result.entry+'-r'+result.cut+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);
});
render();
