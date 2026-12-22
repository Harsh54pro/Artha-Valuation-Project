const assert=require('node:assert/strict'),{sumParts,typical,impliedMultiple}=require('../web/parts.js')
const near=(a,b,e=1e-6)=>assert.ok(a!=null&&Math.abs(a-b)<=e*Math.max(1,Math.abs(b)),a+' is not '+b)
const all={India:[4000,20,2,3],Emerging:[9000,15,1.5,2],Global:[9999,18,2,2.5]},MIX='Total Market (without financials)'
const tables={Soap:{India:[40,30,4,9],Emerging:[300,25,3,4],Global:[500,20,3,4]},Smoke:{India:[4,21,6,7],Emerging:[30,17,3,4],Global:[48,13,4,5]},Wild:{India:[50,130,7,12],Emerging:[90,12,2,2],Global:[99,12,2,2]},Loans:{India:[200,17,16,2.5],Emerging:[600,17,8,2],Global:[900,50,13,2]},Thin:{India:[2,10,1,1],Emerging:[3,10,1,1],Global:[5,10,1,1]},[MIX]:all}
const row=(key,industry,result,more={})=>({key,name:key,industry,result,revenue:1000,half:result/2,before:result/2,quarters:4,capital:200,lends:false,...more})
const base=(more={})=>({tables,few:10,rows:[row('soap','Soap',100),row('smoke','Smoke',50)],shared:15,shared_half:7.5,money:{cash:100,current:50,noncurrent:30,associates:20,loans:60,lease:40,minority:0,equity:1000},shares:{count:10,dilution:1},...more})
// India first, then wider when it rests on few companies or is extreme.
assert.equal(typical(base(),'Soap','profit').value,30);assert.deepEqual([typical(base(),'Smoke','profit').value,typical(base(),'Smoke','profit').place],[17,'Emerging']);assert.equal(typical(base(),'Wild','profit').value,12)
assert.equal(typical(base(),'Thin','profit').industry,MIX);assert.equal(typical(base(),'Not there','profit').value,20);assert.equal(typical(base(),'Soap','profit','Global').value,20);assert.equal(typical({tables:null,few:10},'Soap','profit'),null)
// By hand: 100×30 + 50×17 = 3,850, average 25.67, less 15×25.67, plus 200, less 100.
let v=sumParts(base());near(v.gross,3850);near(v.average,3850/150);near(v.shared,385);near(v.equity,3850-385+200-100);near(v.each,356.5)
// The market's own multiple for the largest business gives back the price.
const i=impliedMultiple(v,250);assert.equal(i.name,'soap');near(sumParts(base(),{rows:{soap:{multiple:i.multiple}}}).each,250,1e-4);assert.equal(impliedMultiple(v,1).below,true)
// The reader's choices.
near(sumParts(base(),{rows:{soap:{multiple:10}}}).gross,1850);near(sumParts(base(),{rows:{soap:{way:'sales'}}}).gross,4000+850);near(sumParts(base(),{rows:{smoke:{industry:'Soap'}}}).gross,4500);assert.equal(sumParts(base(),{rows:{smoke:{multiple:0}}}).rows[1].value,0)
near(sumParts(base(),{discount:.2}).each,356.5*.8);near(sumParts(base(),{extra:100}).each,366.5);near(sumParts(base(),{},1.2).each,(3850*1.2-385*1.2+100)/10);near(sumParts(base(),{place:'Global'}).rows[0].multiple,20)
near(sumParts(base({rows:[row('soap','Soap',100,{half:80}),row('smoke','Smoke',50)]}),{basis:'half'}).rows[0].profit,160);assert.equal(sumParts(base({shared_half:null}),{basis:'half'}).half,false)
// A loss is priced on capital at cost. Without capital there is no total, rather than a zero.
v=sumParts(base({rows:[row('soap','Soap',100),row('bad','Smoke',-20)]}));assert.equal(v.rows[1].way,'book');assert.equal(v.rows[1].value,200);near(v.average,30)
v=sumParts(base({rows:[row('soap','Soap',100),row('bad','Smoke',-20,{capital:null})]}));assert.equal(v.each,null);assert.deepEqual(v.missing,['bad'])
for(const [k,x] of [['shared',null],['money',null],['shares',null]])assert.equal(sumParts(base({[k]:x})).each,null,k)
assert.equal(sumParts(base({shared:-5})).shared,0)
// Outside owners get their slice of the value, never under book.
const own=m=>sumParts(base({money:{...base().money,...m}}));near(own({minority:200}).outside,.2*3565);near(own({minority:200}).each,356.5*.8);near(impliedMultiple(own({minority:200}),356.5*.8).multiple,30,1e-4);near(own({minority:90,equity:9000}).outside,90)
// A lender is priced on its capital. Its loans are not taken off twice, so the unallocated lines are used.
const group=base({lending:true,free:{assets:500,liabilities:80},rows:[row('soap','Soap',100),row('lend','Loans',60,{lends:true,capital:400})],money:{...base().money,loans:9000,minority:100}});v=sumParts(group)
near(v.rows[1].value,1000);near(v.gross,4000);near(v.average,30);near(v.debt,80);near(v.outside,250);near(v.equity,4000-450+500-80-250);assert.equal(sumParts({...group,free:null}).each,null)
console.log('Multiples, shared costs, lenders, outside owners, reader choices and missing figures passed')
