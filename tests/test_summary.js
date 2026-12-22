const assert=require('node:assert/strict'),{judge,blend,gaps}=require('../web/summary.js')
const near=(a,b)=>assert.ok(a!=null&&Math.abs(a-b)<1e-9*Math.max(1,Math.abs(b)),a+' is not '+b),fit=(k,f)=>judge(k,f).fit
const dcf={value:100,loss:false,years:7,fall:.1,late:.6,bought:false,split:false},res={lender:true,extra:.02,past:3,wild:false,moved:false,told:2},comps={used:6,other:.2,apart:1.2,loss:false,mixed:false},parts={cost:.1,top:.6,count:4,vague:0,idle:0,cap:1e12,odd:false}
// Nothing wrong is a good fit. One or two small faults are usable, three are weak, and one serious fault is enough.
for(const [k,f] of [['dcf',dcf],['residual',res],['comps',comps],['parts',parts]]){assert.equal(fit(k,f),'good',k);assert.ok(judge(k,f).plus.length&&!judge(k,f).against.length)}
assert.match(judge('dcf',{...dcf,late:.9,horizon:20}).against[0],/after year 20/);assert.match(judge('dcf',dcf).plus.join(),/after year 10/);assert.equal(fit('dcf',{...dcf,bought:true}),'fair');assert.equal(fit('dcf',{...dcf,bought:true,split:true}),'fair');assert.equal(fit('dcf',{...dcf,bought:true,split:true,late:.9}),'weak')
assert.equal(fit('dcf',{...dcf,loss:true}),'weak');assert.equal(fit('dcf',{...dcf,years:2}),'weak');assert.equal(fit('dcf',{...dcf,years:4}),'fair');assert.equal(fit('dcf',{...dcf,fall:-.13}),'fair');assert.equal(fit('dcf',{...dcf,fall:null}),'good')
assert.deepEqual(judge('dcf',{...dcf,value:-5,loss:true,late:2.5}).against.length,1) // below zero, the other tests mean nothing
assert.equal(fit('residual',{...res,extra:.2}),'good');
// Residual income is set aside for anyone but a lender, however good or bad its facts are. The reasons are still given.
for(const extra of [-.05,.07,.2])assert.equal(fit('residual',{...res,lender:false,extra}),'aside');assert.match(judge('residual',{...res,lender:false,extra:.2}).against.join(),/only for banks.*20 points/)
assert.equal(fit('residual',{...res,past:0}),'fair')
assert.equal(fit('comps',{...comps,used:2}),'weak');assert.equal(fit('comps',{...comps,other:.5}),'weak');assert.equal(fit('comps',{...comps,used:4}),'fair')
assert.equal(fit('parts',{...parts,cost:.5}),'weak');assert.equal(fit('parts',{...parts,cap:5e10}),'fair');assert.equal(fit('parts',{...parts,top:.97,vague:.97,cap:5e10}),'weak')
// The share price cannot change a judgement, because it is not one of the facts.
assert.deepEqual(judge('dcf',{...dcf,price:1}),judge('dcf',{...dcf,price:1e6}))
const row=(key,mid,f,low=mid*.8,high=mid*1.2)=>({key,mid,low,high,fit:f})
let b=blend([row('dcf',100,'good'),row('residual',50,'fair'),row('comps',400,'weak'),{key:'parts',why:'none'}]);near(b.value,(100+25)/1.5);assert.deepEqual([b.low,b.high,b.on.length,b.none],[50,100,2,false]);near(b.spread,2)
b=blend([row('dcf',100,'fair'),row('residual',10,'aside')]);near(b.value,100);assert.deepEqual([b.low,b.high,b.spread,b.rows[1].able,b.rows[1].weight],[80,120,null,true,0]) // set aside: seen, not counted, and not in the range
b=blend([row('dcf',100,'weak'),row('comps',300,'weak'),row('residual',10,'aside')]);assert.equal(b.none,true);near(b.value,200);assert.equal(b.on.length,2) // not even when the rest are weak
b=blend([row('residual',10,'aside')]);assert.deepEqual([b.value,b.none,b.low],[null,false,null]);near(blend([row('residual',10,'aside')],{residual:1}).value,10) // the reader can still count it
b=blend([row('dcf',100,'good')]);assert.deepEqual([b.value,b.low,b.high,b.spread],[100,80,120,null]) // one method keeps its own range
b=blend([row('dcf',-20,'good'),row('comps',60,'weak'),row('parts',100,'weak')]);assert.equal(b.none,true);near(b.value,80);assert.equal(b.rows[0].weight,0) // only weak ones: they count equally, and below zero never counts
b=blend([row('dcf',100,'good'),row('comps',400,'weak')],{comps:1,dcf:0});near(b.value,400);assert.equal(b.on.length,1)
b=blend([row('dcf',100,'good')],{dcf:0});assert.equal(b.value,null);assert.equal(blend([{key:'dcf',why:'x'}],{dcf:1}).value,null)
assert.deepEqual(gaps([row('comps',400,'good'),row('dcf',100,'good'),row('residual',95,'good'),{key:'parts',why:'x'}]).map(g=>[g.low,g.high,g.times]),[['dcf','comps',4]])
console.log('Fit rules, weights, ranges, missing methods and gaps passed')
