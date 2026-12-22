// Residual income: book value plus the profit owners earn above what they require. Per share, in rupees. A missing input gives null, never zero.
const SPAN=10,CALM=5,TOPG=.2,LASTS=.6,STEADY=.05
const set3=(...v)=>v.every(x=>x!=null&&Number.isFinite(x)),avg=v=>v.length?v.reduce((a,b)=>a+b,0)/v.length:null
const centre=v=>{const s=[...v].sort((a,b)=>a-b),m=s.length>>1;return !s.length?null:s.length%2?s[m]:(s[m-1]+s[m])/2}
const words=x=>(x*100).toFixed(1)+'%'
// Starting figures, each with where it came from.
function presume(d,equity,riskfree){
 const out={},put=(k,value,why)=>{out[k]={value,why}},told=d.told||[]
 // A year with large share issues or a merger is left out, as profit on the opening book value means little then.
 const own=d.moved?[]:d.years.filter((y,i)=>set3(y.roe)&&y.roe!==0&&!(set3(y.other)&&d.years[i+1]&&Math.abs(y.other)>.2*d.years[i+1].equity)),put_in=own.reduce((s,y)=>s+y.profit/y.roe,0),past=own.length>=2&&put_in>0?own.reduce((s,y)=>s+y.profit,0)/put_in:null
 const shares=d.years.slice(0,3).filter(y=>y.profit>0&&y.dividends!=null).map(y=>y.dividends/y.profit),fresh=!shares.length&&set3(d.recent,d.trailing)&&(d.trailing>0||d.recent===0),payout=shares.length?Math.max(0,Math.min(1,avg(shares))):fresh?Math.min(1,d.recent===0?0:d.recent/d.trailing):null
 const g=Math.min(STEADY,set3(riskfree)?riskfree:STEADY)
 const one=told[0]?.average??null,two=told[1]?.average??null,open=one!=null&&payout!=null?d.book+one-Math.max(0,one)*payout:null,soon=two!=null&&open>0?two/open:null
 const views=[[past,'its own over '+own.length+' years, all profit over all book value'],[soon,'the forecast for year 2'],[d.industry?.roe,'the '+(d.industry?.region==='India'?'Indian':d.industry?.region==='Emerging'?'emerging market':'world')+' average for '+d.industry?.name]].filter(([x])=>x!=null),roe=centre(views.map(v=>v[0]))
 put('roe',roe,views.length?'The middle of '+views.map(([x,t])=>words(x)+' ('+t+')').join(', ')+'. Reached by year '+CALM+' and held to year '+SPAN+'.':'Nothing to judge it by. Enter your own.')
 const say=r=>(r.analysts?r.analysts+' analyst'+(r.analysts===1?'':'s')+' on average, from Yahoo':'Forecast, from Yahoo')+(d.alone?'. They forecast the parent company alone, so their growth is applied to the group’s profit':''),guess=b=>roe==null||b==null?null:roe*b
 put('e1',one??guess(d.book),one!=null?say(told[0]):'No forecast. Book value times the return below.')
 put('e2',two??(one!=null&&open>0?guess(open):payout!=null?guess(d.book*(1+(roe??0)*(1-payout))):null),two!=null?say(told[1]):'No forecast. Book value times the return below.')
 put('payout',payout,shares.length?'Average of '+shares.length+' year'+(shares.length===1?'':'s')+', dividends paid over profit. It moves by year '+SPAN+' to what long-run growth allows.':fresh?(d.recent===0?'It paid no dividend in the last 12 months':'Dividends of the last 12 months over earnings per share')+'. It moves by year '+SPAN+' to what long-run growth allows.':'No dividends or profit on record. Enter your own.')
 put('g',g,'Growth of book value by year '+SPAN+'. The same as on the DCF tab.')
 put('lasts',LASTS,'The share of extra profit that survives each year after year '+SPAN+'. Studies of listed companies find about 60%, as competition wears it down. Use 100% for a business you believe will never lose its edge.')
 return {values:out,own:own.map(y=>y.roe),past,soon}
}
function plot(d,a,equity){
 if(!set3(d.book,a.e1,a.e2,a.payout,a.roe,a.g,a.lasts,equity)||d.book<=0||equity<=0||a.lasts<0||a.lasts>1||a.g>=equity)return null
 const rows=[];let book=d.book,late=0,start=0
 for(let t=1;t<=SPAN;t++){
  let roe,profit,growth
  if(t<=2){profit=t===1?a.e1:a.e2;roe=profit/book;growth=(profit-Math.max(0,profit)*a.payout)/book;late=roe;start=Math.max(0,Math.min(TOPG,growth))}
  else{roe=late+(a.roe-late)*Math.min(1,(t-2)/(CALM-2));profit=roe*book;growth=start+(a.g-start)*(t-2)/(SPAN-2)}
  if(book<=0)return null
  const charge=equity*book,extra=profit-charge,close=book*(1+growth),factor=(1+equity)**-t
  rows.push({t,open:book,profit,roe,charge,extra,dividend:profit-(close-book),close,growth,factor,present:extra*factor});book=close
 }
 const z=rows.at(-1),later=z.extra*a.lasts/(1+equity-a.lasts)*z.factor,sum=rows.reduce((s,r)=>s+r.present,0)
 return {rows,sum,later,start:d.book,then:d.book+sum+later}
}
function residual(d,a,equity){
 const p=plot(d,a,equity);if(!p)return null
 const days=d.price?(new Date(d.price.date)-new Date(d.base))/864e5:0,each=p.then*(1+equity)**(days/365)-d.paid
 return {...p,days,each}
}
// The cost of equity at which the value equals today's price.
function solveCost(d,a){
 const goal=d.price?.close,at=x=>residual(d,a,x)?.each;let low=(a.g??0)+.002,high=.4;const l=at(low),h=at(high)
 if(!set3(goal,l,h)||goal>l||goal<h)return null
 for(let i=0;i<60;i++){const m=(low+high)/2;at(m)>goal?low=m:high=m}
 return (low+high)/2
}
// The figure for one assumption that gives today's price, or null when none in the range does.
function solve(d,a,equity,key,low,high){
 const goal=d.price?.close,at=x=>residual(d,{...a,[key]:x},equity)?.each,l=at(low),h=at(high)
 if(!set3(goal,l,h)||(l-goal)*(h-goal)>0)return null
 for(let i=0;i<60;i++){const m=(low+high)/2;(at(m)-goal)*(l-goal)>0?low=m:high=m}
 return (low+high)/2
}
if(typeof module!=='undefined')module.exports={presume,residual,solve,solveCost,plot}
