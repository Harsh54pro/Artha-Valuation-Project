const assert=require('node:assert/strict'),{comparables,figures,worth,quantile}=require('../web/comparables.js')
const near=(a,b,e=1e-9)=>assert.ok(a!=null&&Math.abs(a-b)<=e*Math.max(1,Math.abs(b)),a+' is not '+b)
const firm=(symbol,more={})=>({symbol,longName:symbol,financialCurrency:'INR',marketCap:1000,currentPrice:10,totalDebt:300,totalCash:100,totalRevenue:600,ebitda:120,trailingEps:.5,bookValue:4,ebitdaMargins:.2,returnOnEquity:.1,eps:[{end:'2027-03-31',average:.6},{end:'2028-03-31',average:.75}],...more})
// Each multiple from its parts.
const f=figures(firm('A'));near(f.ev,1200);near(f.multiple.ebitda,10);near(f.multiple.sales,2);near(f.multiple.pe,20);near(f.multiple.pb,2.5);near(f.multiple.pe2,10/.75);near(f.growth,.25)
// Dollar accounts: the enterprise value and the multiple are the same as for the same company in rupees.
const usd=figures(firm('U',{financialCurrency:'USD',totalDebt:3,totalCash:1,totalRevenue:6,ebitda:1.2}),100);near(usd.multiple.ebitda,10);near(usd.ev,1200)
assert.equal(figures(firm('U',{financialCurrency:'USD'}),null).multiple.ebitda,null);assert.equal(figures(firm('E',{financialCurrency:'EUR'}),100).multiple.sales,null)
// Losses and missing figures give no multiple.
assert.equal(figures(firm('L',{trailingEps:-1})).multiple.pe,null);assert.equal(figures(firm('L',{ebitda:-5})).multiple.ebitda,null);assert.equal(figures(firm('L',{totalCash:null})).ev,null)
// A company priced at its own multiples is worth its own price.
for(const k of ['ebitda','sales','pe','pe1','pe2','pb'])near(worth(k,f.multiple[k],f),10)
assert.equal(worth('pe',20,figures(firm('L',{trailingEps:-1}))),null)
near(quantile([1,2,3,4,5],.25),2);near(quantile([4,1],.5),2.5);assert.equal(quantile([],.5),null)
// Twice the EBITDA multiple does not mean twice the price, because debt stays the same.
near(worth('ebitda',20,f),(20*120-200)/100)
const peers=[8,10,12,14].map((x,i)=>firm('P'+i,{marketCap:x*120-200,ebitda:120,trailingEps:10/(2*x),eps:[]})),c=comparables(firm('ME'),peers)
const way=k=>c.ways.find(w=>w.key===k)
near(way('ebitda').mid,11);near(way('pe').mid,22);assert.deepEqual(c.on.map(w=>w.key),['ebitda','pe']);near(c.mid,(worth('ebitda',11,f)+11)/2)
assert.equal(way('pe1').count,0);assert.equal(way('pe1').can,false);assert.equal(way('sales').on,false)
// The reader's ticks win. A method without a value cannot be ticked.
assert.deepEqual(comparables(firm('ME'),peers,1,'',{ways:{pe:false,pe1:true,sales:true}}).on.map(w=>w.key),['ebitda','sales'])
assert.equal(comparables(firm('ME'),peers,1,'',{peers:{P0:false,P1:false}}).mid,null) // two peers are too few to start with
near(comparables(firm('ME'),peers,1,'',{peers:{P0:false,P1:false},ways:{ebitda:true}}).mid,worth('ebitda',13,f))
// Very different sizes start unticked, and a different year-end is not mixed into forecasts.
const odd=comparables(firm('ME'),[...peers,firm('TINY',{marketCap:5}),firm('NONE',{marketCap:null})]);assert.equal(odd.used.length,4);assert.equal(comparables(firm('ME'),[firm('TINY',{marketCap:5})],1,'',{peers:{TINY:true}}).used.length,1)
assert.equal(comparables(firm('ME'),[firm('D',{eps:[{end:'2026-12-31',average:1},{end:'2028-03-31',average:1}]})]).rows[0].multiple.pe1,null)
// Lenders have no EV multiples. A group with a lending arm starts without them.
const bank=comparables(firm('ME'),peers,1,'lender');assert.ok(!bank.ways.some(w=>w.key==='ebitda'||w.key==='sales')&&bank.on.some(w=>w.key==='pb'))
assert.ok(!comparables(firm('ME'),peers,1,'mixed').on.some(w=>w.key==='ebitda'))
assert.equal(comparables(firm('ME'),[]).mid,null)
console.log('Multiples, currency, value per share, peer choice and missing figures passed')
