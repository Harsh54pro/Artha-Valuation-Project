const assert=require('node:assert/strict'),{presume,residual,solve,solveCost,plot}=require('../web/residual.js')
const near=(a,b,e=1e-9)=>assert.ok(a!=null&&Math.abs(a-b)<=e*Math.max(1,Math.abs(b)),a+' is not '+b)
const year=(end,equity,profit,dividends,roe,other=0)=>({end,equity,profit,dividends,roe,other,sold:false})
const d=(more={})=>({base:'2026-03-31',book:100,count:10,paid:0,moved:null,alone:null,price:{date:'2026-03-31',close:150},industry:{name:'Soap',region:'India',roe:.16},told:[{end:'2027-03-31',average:20,analysts:5},{end:'2028-03-31',average:22,analysts:4}],years:[year('2026-03-31',1000,180,90,.2),year('2025-03-31',900,150,75,.1875),year('2024-03-31',800,100,50,null,null)],...more})
const a={e1:20,e2:22,roe:.18,payout:.5,g:.05,lasts:.6},ke=.12
// Residual income must equal the present value of the dividends, plus what the shares are worth after the last year.
for(const x of [a,{...a,roe:.08},{...a,lasts:1},{...a,lasts:0,payout:0},{...a,e1:-5}]){const p=plot(d(),x,ke),z=p.rows.at(-1),after=z.close+z.extra*x.lasts/(1+ke-x.lasts);near(p.then,p.rows.reduce((s,r)=>s+r.dividend*r.factor,0)+after*z.factor)}
// A return equal to its cost is worth exactly book value.
near(residual(d(),{...a,e1:12,e2:12*1.06,roe:.12},ke).each,100);assert.ok(residual(d(),{...a,e1:9,e2:9.4,roe:.09},ke).each<100)
// By hand, for the first two years and the last.
const p=residual(d(),a,ke);near(p.rows[0].extra,8);near(p.rows[0].close,110);near(p.rows[1].roe,.2);near(p.rows[1].extra,22-13.2);near(p.rows[4].roe,.18);near(p.rows[9].growth,.05);near(p.later,p.rows[9].extra*.6/.52/1.12**10)
// Extra profit that never fades is a level payment for ever.
near(plot(d(),{...a,lasts:1},ke).later,p.rows[9].extra/ke/1.12**10)
// Moved to the price date at the cost of equity, less dividends paid on the way.
near(residual(d({price:{date:'2027-03-31',close:1},paid:7}),a,ke).each,p.then*1.12-7)
near(residual(d(),{...a,roe:solve(d(),a,ke,'roe',-.5,3)},ke).each,150,1e-6);near(residual(d(),a,solveCost(d(),a)).each,150,1e-6);assert.equal(solve(d({price:{date:'2026-03-31',close:1e6}}),a,ke,'roe',-.5,3),null);assert.equal(solveCost(d({price:null}),a),null)
// Missing or impossible figures give nothing.
for(const [k,v] of [['roe',null],['e1',null],['payout',undefined],['g',.12],['lasts',1.1]])assert.equal(residual(d(),{...a,[k]:v},ke),null,k)
assert.equal(residual(d({book:-5}),a,ke),null);assert.equal(residual(d(),a,null),null)
// Starting figures: past return is all profit over all opening book value, and the middle of three views is used.
let q=presume(d(),ke,.07);near(q.past,330/1700);near(q.soon,22/110);near(q.values.roe.value,330/1700);near(q.values.payout.value,.5);near(q.values.g.value,.05);near(presume(d(),ke,.04).values.g.value,.04)
q=presume(d({years:[year('2026-03-31',1000,180,90,.2,300),...d().years.slice(1)]}),ke,.07);assert.equal(q.past,null) // a year of large share issues says little
assert.equal(presume(d({moved:{}}),ke,.07).past,null)
q=presume(d({told:[]}),ke,.07);near(q.values.roe.value,(330/1700+.16)/2);near(q.values.e1.value,q.values.roe.value*100);assert.ok(residual(d({told:[]}),Object.fromEntries(Object.entries(q.values).map(([k,v])=>[k,v.value])),ke).each>0)
q=presume(d({told:[],industry:null,years:[year('2026-03-31',1000,null,null,null,null)]}),ke,.07);assert.equal(q.values.roe.value,null);assert.equal(q.values.e1.value,null);assert.equal(q.values.payout.value,null)
// Without yearly dividends, those of the last 12 months are used. None paid is a payout of zero, and unknown stays unknown.
const bare=x=>presume(d({years:[year('2026-03-31',1000,null,null,null,null)],...x}),ke,.07).values.payout.value
near(bare({recent:6,trailing:20}),.3);assert.equal(bare({recent:0,trailing:-2}),0);assert.equal(bare({recent:6,trailing:-2}),null);assert.equal(bare({recent:null,trailing:20}),null)
console.log('Residual income, dividends check, fading, implied figures and missing inputs passed')
