// How well each valuation method suits a company, and what the suitable ones say together. The share price is never used to judge a method.
const NAMES={dcf:'DCF',residual:'Residual income',comps:'Comparables',parts:'Sum of the parts'},WEIGHT={good:1,fair:.5,weak:0,aside:0},SMALL=2e11
const real=x=>x!=null&&Number.isFinite(x),part=x=>(x*100).toFixed(0)+'%',points=x=>(x*100).toFixed(0)
// Each finding is [how serious, text]. 2 rules a method out, 1 counts against it, 0 speaks for it.
const FINDINGS={
 dcf:f=>[[f.value<=0&&2,'The assumptions do not support the debt, so the value is zero or less'],[f.loss&&2,'It made an operating loss, so the value rests on a recovery'],[f.years<3&&2,'Under three comparable years of accounts'],[f.years>=3&&f.years<5&&1,'Only '+f.years+' comparable years of accounts'],
  [f.years>=5&&0,f.years+' years of filed cash flow to judge from'],[f.fall<-.1&&1,'It starts from past margins, but analysts expect earnings per share to be '+part(-f.fall)+' lower this year'],[f.late>.8&&1,part(f.late)+' of the value comes from after year '+(f.horizon||10)],[f.bought&&1,'Past growth includes businesses it bought'],[f.split&&1,'It sold or split off a business in the last two years'],[!(f.late>.8)&&real(f.late)&&0,'Less than four fifths of the value comes from after year '+(f.horizon||10)]],
 residual:f=>[[f.lender&&0,'Book value is close to what a lender really owns, so the method suits it'],[!f.lender&&f.extra>.1&&2,'It is expected to earn '+points(f.extra)+' points a year more on book value than owners require, a sign that much of what it owns is not in its accounts'],[!f.lender&&f.extra>.04&&f.extra<=.1&&1,'It is expected to earn '+points(f.extra)+' points a year more on book value than owners require, so some of what it owns is not in its accounts'],[!f.lender&&f.extra<=.04&&0,'Its return is close to or below what owners require, so book value is a fair starting point'],
  [f.wild&&1,'Its return on equity has swung by more than 20 points'],[f.moved&&1,'Yahoo’s yearly statements follow other accounting rules'],[f.told===0&&1,'No analyst forecasts were found'],[f.past===0&&1,'There are no comparable past returns to judge from'],[f.lender&&!f.moved&&0,'Built on analysts’ forecasts and book value, though not yet checked against a filing']],
 comps:f=>[[f.used<3&&2,'Fewer than three peers'],[f.used>=3&&f.used<5&&1,'Only '+f.used+' peers'],[f.other>=.5&&2,part(f.other)+' of the peers used are in a different industry'],[f.other<.5&&f.used>=5&&0,f.used+' peers, mostly in the same industry'],[f.apart>1.5&&1,'Its own multiples disagree by '+f.apart.toFixed(1)+' times'],[f.loss&&1,'It made a loss in the last 12 months'],[f.mixed&&1,'Its lending arm makes it hard to compare']],
 parts:f=>[[f.cost>.4&&2,'Costs outside the segments are '+part(f.cost)+' of segment profit'],[f.cost>.25&&f.cost<=.4&&1,'Costs outside the segments are '+part(f.cost)+' of segment profit'],[f.top>.85&&1,part(f.top)+' of the value is one business, so the parts add little'],[f.top<=.85&&0,f.count+' separate businesses, each priced on its own industry'],[f.vague>.25&&1,part(f.vague)+' of the value is in businesses whose industry is unclear'],[f.idle>.2&&1,part(f.idle)+' of the value is loss-making businesses counted at cost'],[f.cap<SMALL&&1,'It is small, and industry multiples are set by larger companies'],[f.odd&&1,'One quarter looks like a one-off']]}
function judge(key,f){
 const found=(f.value<=0?FINDINGS[key](f).slice(0,1):FINDINGS[key](f)).filter(([n])=>n===0||n>0),bad=found.filter(([n])=>n>0),fit=bad.some(([n])=>n===2)||bad.length>2?'weak':bad.length?'fair':'good'
 // Residual income counts only for lenders. Elsewhere book value misses much of what a company owns, so it is shown for comparison.
 if(key==='residual'&&!f.lender)return {fit:'aside',against:['It counts only for banks and other lenders, whose book value is close to what they really own',...bad.sort((a,b)=>b[0]-a[0]).map(x=>x[1])],plus:[]}
 return {fit,against:bad.sort((a,b)=>b[0]-a[0]).map(x=>x[1]),plus:found.filter(([n])=>n===0).map(x=>x[1])}
}
// rows: {key, mid, low, high, fit}. A method without a value above zero cannot count. One set aside never counts unless the reader chooses it, even when every other method is weak.
function blend(rows,picks={}){
 const can=rows.filter(r=>real(r.mid)&&r.mid>0),main=can.filter(r=>r.fit!=='aside'),none=!main.some(r=>WEIGHT[r.fit]>0)
 const all=rows.map(r=>{const able=can.includes(r),begin=!able||r.fit==='aside'?0:none?.5:WEIGHT[r.fit];return {...r,able,start:begin,weight:!able?0:picks[r.key]??begin}})
 const on=all.filter(r=>r.weight>0),total=on.reduce((s,r)=>s+r.weight,0),mids=on.map(r=>r.mid)
 return {rows:all,on,none:none&&main.length>0,value:total?on.reduce((s,r)=>s+r.weight*r.mid,0)/total:null,low:!on.length?null:on.length>1?Math.min(...mids):on[0].low,high:!on.length?null:on.length>1?Math.max(...mids):on[0].high,spread:on.length>1?Math.max(...mids)/Math.min(...mids):null,total}
}
// Methods in order of value, and each step up that is large enough to explain.
function gaps(rows,least=1.15){
 const v=rows.filter(r=>real(r.mid)&&r.mid>0).sort((a,b)=>a.mid-b.mid)
 return v.slice(1).map((r,i)=>({high:r.key,low:v[i].key,times:r.mid/v[i].mid})).filter(g=>g.times>=least)
}
if(typeof module!=='undefined')module.exports={judge,blend,gaps}
