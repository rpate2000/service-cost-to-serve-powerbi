'use strict';
(function(host){
  const keys=['journeys','touches','laborCents','repeatJourneys','repeatLaborCents'];
  const empty=()=>Object.fromEntries(keys.map(k=>[k,0]));
  const periodMonths={All:Array.from({length:12},(_,i)=>i+1),H1:[1,2,3,4,5,6],H2:[7,8,9,10,11,12]};
  function compile(cube,{period='All',service=0,entry=0,cut=0}={}){
    if(!periodMonths[period]||!Number.isInteger(cut)||cut<0||cut>50||![0,...cube.services.map(x=>x[0])].includes(service)||![0,...cube.entry.map(x=>x[0])].includes(entry))throw new RangeError('Selected filters are outside the cube');
    const totals=empty(), monthly=new Map(periodMonths[period].map(m=>[m,empty()]));
    for(const [m,o,s,...counts] of cube.rows){
      if(!monthly.has(m)||(service&&s!==service)||(entry&&o!==entry))continue;
      keys.forEach((k,i)=>{totals[k]+=counts[i];monthly.get(m)[k]+=counts[i]});
    }
    // Savings are a proportional reduction in the labor minutes of contacts already
    // costing money in the observed 7-day repeat window. No change to touch count,
    // first-contact work, contacts outside seven days, rate, volume or case mix.
    const scenario=x=>{
      const savingsHundredths=x.repeatLaborCents*cut; // 1/100 of one cent
      return {...x,savingsHundredths,scenarioHundredths:x.laborCents*100-savingsHundredths};
    };
    return {period,service,entry,cut,totals:scenario(totals),
      monthly:[...monthly].map(([m,x])=>({month:cube.periods[m-1],...scenario(x)}))};
  }
  const str=(c)=>((c/10000).toFixed(2)); // scenario internal 1/100 cents -> USD
  function csv(result){
    const keys='period_selected,service_id,entry_id,repeat_labor_reduction_pct,month,journeys,touches,repeat_journeys,7_day_repeat_rate_pct,reported_labor_usd,repeat_labor_usd,scenario_labor_usd,modeled_savings_usd';
    return keys+'\r\n'+result.monthly.map(x=>[
      result.period,result.service,result.entry,result.cut,x.month,x.journeys,x.touches,x.repeatJourneys,
      x.journeys?(x.repeatJourneys/x.journeys*100).toFixed(4):'',str(x.laborCents*100),str(x.repeatLaborCents*100),
      str(x.scenarioHundredths),str(x.savingsHundredths)
    ].join(',')).join('\r\n')+'\r\n';
  }
  const api={compile,csv};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  else host.ServiceEngine=api;
})(globalThis);
