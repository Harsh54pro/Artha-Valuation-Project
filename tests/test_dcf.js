const assert=require('node:assert/strict'),{past,assume,project,value,impliedShift,pace,sheetOf,spansOf,around}=require('../web/dcf.js')
const near=(a,b,e=1e-9)=>assert.ok(Math.abs(a-b)<=e*Math.max(1,Math.abs(b)),a+' is not '+b)
const bridge={cash:50,current:30,noncurrent:20,associates:10,minority:5},T=.25
const year=(end,revenue,more={})=>({end,revenue,ebit:revenue*.2,depreciation:revenue*.05,capex:revenue*.08,leases:revenue*.01,working:revenue*.1,operating:revenue*.2,equity:600,bridge,split:false,...more})
const d={years:[year('2026-03-31',1100),year('2025-03-31',1000),year('2024-03-31',900),year('2023-03-31',800)],base:'2026-03-31',shares:{count:10,dilution:1.02},price:{date:'2027-03-31',close:100},paid:2}
// A past year: profit after tax + depreciation - spending - leases - growth in working capital.
const p=past(d.years,T);near(p[0].flow,220*.75+55-88-11-10);assert.equal(p.at(-1).flow,null);assert.equal(p.at(-1).growth,null);near(p[0].growth,.1)
assert.equal(past([year('2026-03-31',-0,{ebit:-10}),year('2025-03-31',10)],T)[0].after,-10) // no tax credit on a loss
assert.equal(past([year('2026-03-31',10,{capex:null}),year('2025-03-31',10)],T)[0].flow,null)
// With every growth rate equal, the ten years and the rest must add up to one growing perpetuity.
const g=.05,w=.12,roic=.15,keep=.2*.75,flat={g1:g,g2:g,g3:g,g,margin:.2,depreciation:.05,working:.1,roic},end=.05+keep*g/roic-.1*g/(1+g),m={tax:T,capital:w,equity:.13}
const v=project(d,{...flat,capex:end},m),first=1100*(1+g)*keep*(1-g/roic);near(v.enterprise,first/(w-g)*Math.sqrt(1+w));near(v.rows[0].flow,first)
// When new investment only earns the cost of capital, growth adds nothing after year 10.
const plain=x=>{const q=project(d,{...flat,g:x,capex:.1,roic:w},m),z=q.rows.at(-1);return q.terminal/(z.ebit-z.tax)/(1+x)};near(plain(.03),1/w);near(plain(.05),1/w)
// To one share: add what is owned, take off what is owed, move a year forward, less dividends.
const r=value(d,{...flat,capex:end},m,40);near(r.equity,v.enterprise+110-40-5);near(r.each,r.equity/10.2*1.13-2)
near(pace(v.rows),g)
// The growth the price needs gives back that price.
const some={...flat,capex:.09,roic:.2},aim={...d,price:{...d.price,close:value(d,{...some,g1:.08,g2:.08,g3:.08},m,40).each}};near(impliedShift(aim,some,m,40),.03,1e-6)
assert.equal(impliedShift({...d,price:{...d.price,close:1e9}},some,m,40),null)
// No answer rather than a wrong one.
for(const x of [{g1:null},{margin:NaN},{roic:0},{g:.12}])assert.equal(project(d,{...flat,capex:.1,...x},m),null)
assert.equal(value({...d,shares:null},{...flat,capex:.1},m,40).each,null);assert.equal(value(d,{...flat,capex:.1},m,null).each,null)
assert.equal(project(d,{...flat,capex:.1},{...m,capital:null}),null)
// Starting assumptions.
const said=(a,b,n=5)=>[{end:'2027-03-31',average:a,before:1100,analysts:n},{end:'2028-03-31',average:b,before:a,analysts:n}],A=(...x)=>assume(...x).values
let a=A(d,said(1210,1452),.12,.055,100,T);near(a.g1.value,.1);near(a.g2.value,.2);near(a.margin.value,.2);near(a.capex.value,.09);near(a.working.value,.1);near(a.g.value,.05);assert.match(a.g1.why,/5 analysts/)
near(a.g3.value,(.2+(1100/800)**(1/3)-1)/2)
a=A(d,[],.12,.04,100,T);near(a.g1.value,((1100/800)**(1/3)-1+.1)/2);near(a.g3.value,a.g1.value);assert.match(a.g1.why,/averaged 11.2% a year.*averaged with 10%/);near(a.g.value,.04) // held to a low risk-free rate
// Without forecasts, past growth is met halfway by the economy's. Above 20% counts as 20%, and the result is never under long-run growth.
const grew=r=>A({...d,years:d.years.map((y,i)=>({...y,revenue:1100/(1+r)**i}))},[],.12,.055,100,T).g1
near(grew(.6).value,.15);assert.match(grew(.6).why,/counted as 20%/);near(grew(.04).value,.07);near(grew(-.1).value,.05);assert.match(grew(-.1).why,/raised to long-run/)
assert.deepEqual([assume(d,[],.12,.055,100,T).alone,assume(d,said(1210,1452),.12,.055,100,T).alone],[true,false])
a=A({...d,years:d.years.slice(0,2)},[],.12,.055,100,T);assert.equal(a.g1.value,null);assert.match(a.g1.why,/Enter your own/)
assert.match(A(d,[{end:'2027-03-31',average:500,before:300,analysts:9}],.12,.055,100,T).g1.why,/averaged/) // forecasts on a different basis are ignored
assert.equal(A({...d,years:d.years.map(y=>({...y,working:-y.revenue}))},[],.12,.055,100,T).working.value,0)
near(A(d,[],.12,.055,100,T).roic.value,.17);near(A({...d,years:d.years.map(y=>({...y,equity:5000}))},[],.12,.055,100,T).roic.value,.12)
near(A({...d,years:d.years.map((y,i)=>i?y:{...y,leases:null})},[],.12,.055,100,T).capex.value,.09)
// Forecasts that leap after a deal are not used, because what the deal cost is not in the accounts.
const past3=((1100/800)**(1/3)-1+.1)/2,won={...d,deal:{date:'2026-12-11',text:'Completion of a deal'}},leapt=assume(won,said(1500,2500),.12,.055,100,T)
for(const x of ['g1','g2','g3'])near(leapt.values[x].value,past3);assert.equal(leapt.leap,true);assert.match(leapt.values.g1.why,/36.4%.*Completion of a deal/)
a=A(won,said(1210,2500),.12,.055,100,T);near(a.g1.value,.1);near(a.g2.value,past3);assert.match(a.g1.why,/5 analysts/) // only the leap is dropped
assert.equal(assume(d,said(1500,2500),.12,.055,100,T).leap,false);near(A(d,said(1500,2500),.12,.055,100,T).g1.value,1500/1100-1) // no deal, so the forecast stands
near(A(won,said(1210,1452),.12,.055,100,T).g2.value,.2) // a deal without a leap changes nothing
// New shares bring cash. Sold at what the shares are worth, they leave the value as it was.
const calm={...d,paid:0},fair=value(calm,{...flat,capex:end},m,40),half='2026-09-30',at=fair.then*1.13**(183/365),more=5
near(value({...calm,shares:{count:10+more/1.02,dilution:1.02},raised:[{date:half,count:more,cash:more*at}]},{...flat,capex:end},m,40).each,fair.each)
// A newer balance sheet. When the half year went as the model expected, its cash is higher by that half year's flow and the value does not move.
const none={cash:0,current:0,noncurrent:0,associates:0,minority:0},even={tax:T,capital:w,equity:w},bare={...calm,years:[{...d.years[0],bridge:none},...d.years.slice(1)]},sp={...flat,capex:end},march=value(bare,sp,even,0),s=183/365
const later={...bare,held:{...none,end:'2026-09-30',loans:0,cash:march.rows[0].flow*s*(1+w)**(s/2)}},sept=value(later,sp,even,0);near(sept.each,march.each,1e-4)
near(sept.days,182);assert.equal(sheetOf(later).end,'2026-09-30');assert.equal(sheetOf(bare).end,'2026-03-31');near(sept.rows[0].part,1-s);assert.equal(sept.rows[1].part,1);near(sept.rows[0].flow,march.rows[0].flow) // the year itself is unchanged
near(sept.exit,march.exit);near(value(later,sp,even,10).equity,sept.equity-10)
// More years for growth to slow. A business already growing at its long-run rate is worth the same whatever the choice.
near(value(d,{...flat,capex:end},{...m,years:20},40).each,r.each);assert.equal(project(d,some,{...m,years:15}).rows.length,15);near(project(d,some,{...m,years:15}).rows.at(-1).growth,g)
const quick={...some,g1:.2,g2:.2,g3:.2},wide=spansOf(d,quick,m,40);assert.deepEqual(wide.map(x=>x.years),[10,15,20]);near(wide[0].each,value(d,quick,m,40).each);near(wide[0].tenth,g);assert.ok(wide[0].tenth<wide[1].tenth&&wide[1].tenth<wide[2].tenth)
near(around(d,quick,{...m,years:20},40).rates[2][2],wide[2].each);near(value(later,sp,{...even,years:20},0).each,march.each,1e-4) // the tables follow the choice, and so does a newer balance sheet
assert.match(assume(d,[],.12,.055,100,T,15).values.g3.why,/year 15/);assert.match(A(d,[],.12,.055,100,T).capex.why,/year 10/)
console.log('Cash flow, terminal value, value per share, implied growth and missing inputs passed')
