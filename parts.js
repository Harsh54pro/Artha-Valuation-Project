// Sum of the parts. Each business is priced on its own multiple, then shared costs, debt and outside owners are taken off. A missing input gives null, never zero.
const WHERE=['India','Emerging','Global'],SWING=.2,BOUNDS={profit:[1,3,60],sales:[2,.1,20],book:[3,.3,15]},MIX='Total Market (without financials)'
const PLACES=place=>place?[place,...WHERE.filter(p=>p!==place)]:WHERE
const known=(...v)=>v.every(x=>x!=null&&Number.isFinite(x))
// India's average, unless it rests on too few companies or is extreme. Then emerging markets, then the world.
function typical(s,industry,way,first){
 const [at,low,high]=BOUNDS[way]
 for(const name of [industry,MIX])for(const place of PLACES(first)){const r=s.tables?.[name]?.[place];if(r&&r[0]>=s.few&&known(r[at])&&r[at]>=low&&r[at]<=high)return {value:r[at],place,firms:r[0],industry:name}}
 return null
}
function sumParts(s,picks={},scale=1,discount=picks.discount??0){
 const half=picks.basis==='half'&&s.rows.every(r=>r.half!=null||r.quarters<4)&&s.shared_half!=null
 const rows=s.rows.map(r=>{
  const p=picks.rows?.[r.key]||{},profit=half&&r.half!=null?r.half*2:r.result,way=p.way||(r.lends||!(profit>0)?'book':'profit'),industry=p.industry||r.industry
  // Capital in an ordinary business is taken at cost. Only a lender's is priced on what investors pay for lenders.
  const found=way==='book'&&!r.lends?{value:1}:typical(s,industry,way,picks.place),multiple=p.multiple??found?.value??null,base=way==='profit'?profit:way==='sales'?r.revenue:r.capital
  return {...r,profit,way,industry,found,multiple,base,mine:p.multiple!=null,value:known(multiple,base)&&base>0?multiple*scale*base:multiple===0?0:null}
 })
 const priced=rows.filter(r=>r.way==='profit'&&r.value>0),worth=priced.reduce((t,r)=>t+r.value,0),earned=priced.reduce((t,r)=>t+r.profit,0),average=earned>0?worth/earned:null
 const cost=half?s.shared_half*2:s.shared,shared=cost==null?null:cost<=0?0:average==null?null:cost*average
 const m=s.money,lender=rows.find(r=>r.lends)
 // A lender's own loans are already inside its capital. The group's debt cannot be split, so the unallocated lines of the segment note are used instead.
 const held=lender?s.free&&s.free.assets:m&&m.cash+m.current+m.noncurrent+m.associates,cash=known(held)?held+(s.raised||0):held,debt=lender?s.free&&s.free.liabilities:m&&m.loans+(m.lease||0)
 const extra=picks.extra??0
 const missing=[...rows.filter(r=>r.value==null).map(r=>r.name),shared==null&&'shared costs',!known(cash,debt)&&'cash and debt',!m&&'outside shareholders',!s.shares&&'the number of shares'].filter(Boolean)
 const count=s.shares?s.shares.count*(s.shares.dilution||1):null,gross=rows.some(r=>r.value==null)?null:rows.reduce((t,r)=>t+r.value,0)
 const whole=missing.length?null:gross-shared+cash-debt
 // Outside owners hold part of the subsidiaries, so they get a slice of the value and not just their book figure. With a lender, they are mostly its shareholders.
 const slice=m&&m.minority>0&&m.equity>0?m.minority/m.equity:0,outside=!m||whole==null?null:m.minority<=0?0:lender?m.minority*Math.max(1,lender.multiple??1):Math.max(m.minority,slice*Math.max(0,whole))
 const before=whole==null?null:whole-outside+extra,cut=before==null?null:Math.max(0,before)*discount,equity=before==null?null:before-cut
 return {rows,half,average,cost,shared,cash,debt,outside,slice,extra,gross,before,cut,equity,count,each:equity==null||!count?null:equity/count,missing,lent:!!lender,book:m?.minority}
}
// What today's price pays for the largest business when every other part is worth what the table says.
function impliedMultiple(v,price,discount=0){
 const top=[...v.rows].filter(r=>r.way==='profit').sort((a,b)=>b.value-a.value)[0]
 if(!top||v.each==null||!known(price)||discount>=1)return null
 // Shared costs move with the average multiple, so solve for the multiple by halving the gap.
 const at=x=>{const rows=v.rows.map(r=>r===top?x*r.profit:r.value),on=v.rows.map((r,i)=>[r,rows[i]]).filter(([r])=>r.way==='profit'),earned=on.reduce((t,[r])=>t+r.profit,0),average=on.reduce((t,[,y])=>t+y,0)/earned,shared=v.cost>0?v.cost*average:0
  const whole=rows.reduce((t,y)=>t+y,0)-shared+v.cash-v.debt,outside=v.lent||!v.slice?v.outside:Math.max(v.book,v.slice*Math.max(0,whole))
  return (whole-outside+v.extra)*(1-discount)/v.count}
 let low=0,high=200;if(at(low)>price||at(high)<price)return {name:top.name,multiple:null,below:at(low)>price}
 for(let i=0;i<60;i++){const mid=(low+high)/2;at(mid)<price?low=mid:high=mid}
 return {name:top.name,multiple:(low+high)/2,used:top.multiple}
}
if(typeof module!=='undefined')module.exports={sumParts,typical,impliedMultiple}
