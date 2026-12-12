'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),{compile,csv}=require('./service-engine.js');
require('./service-data.js');const c=globalThis.SERVICE_CUBE;
test('regenerated 240-cohort cube reconciles to native full-year source',()=>{
  assert.equal(c.rows.length,240);const t=compile(c).totals;
  assert.deepEqual(t,{journeys:240000,touches:357860,laborCents:495037699,repeatJourneys:89185,repeatLaborCents:197732067,savingsHundredths:0,scenarioHundredths:49503769900});
});
test('simultaneously filtered H2 Digital access/self-service cohort matches source',()=>{
  const out=compile(c,{period:'H2',service:4,entry:1,cut:25});
  assert.equal(out.totals.journeys,10949);assert.equal(out.totals.repeatJourneys,7353);
  assert.equal(out.totals.laborCents,25915764);assert.equal(out.totals.repeatLaborCents,19410111);
  assert.equal(out.totals.savingsHundredths,485252775);
  assert.equal(out.totals.scenarioHundredths,2106323625);
  assert.deepEqual(out.monthly.map(x=>x.month),['2025-07','2025-08','2025-09','2025-10','2025-11','2025-12']);
  assert.equal(out.monthly.reduce((s,x)=>s+x.scenarioHundredths,0),out.totals.scenarioHundredths);
});
test('what-if changes labor only and scales linearly with the slider',()=>{
  const a=compile(c,{cut:0}).totals,b=compile(c,{cut:25}).totals,d=compile(c,{cut:50}).totals;
  for(const k of ['journeys','touches','repeatJourneys','laborCents','repeatLaborCents'])assert.equal(a[k],d[k]);
  assert.equal(d.savingsHundredths,b.savingsHundredths*2);
  assert.equal(d.savingsHundredths+d.scenarioHundredths,a.scenarioHundredths);
});
test('monthly CSV carries filters and values; invalid cuts cannot execute',()=>{
  const src=csv(compile(c,{period:'H1',service:2,entry:3,cut:9}));
  const lines=src.trim().split('\r\n');assert.equal(lines.length,7);
  assert.match(lines[1],/^H1,2,3,9,2025-01,/);
  assert.match(lines[6],/^H1,2,3,9,2025-06,/);
  assert.throws(()=>compile(c,{cut:51}),RangeError);
  assert.throws(()=>compile(c,{period:'other'}),RangeError);
});
