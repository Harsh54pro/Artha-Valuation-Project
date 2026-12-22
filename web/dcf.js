// Discounted cash flow arithmetic. Rates and shares of sales are fractions, money is in rupees. A missing input gives null, never zero.
// CHOICES: how many years growth may take to slow to its long-run rate. The first is the starting choice.
const CHOICES=[10,15,20],YEARS=CHOICES[0],SETTLE=5,CAP=.2,GROWTH=.05,EDGE=.05,LEAP=.15
// About how fast India's economy has grown a year over the last 5 to 15 years, before inflation is taken out (World Bank). Checked against filed sales, never against share prices.
const ECONOMY=.1
const ok=(...v)=>v.every(x=>x!=null&&Number.isFinite(x)),mean=v=>v.length?v.reduce((a,b)=>a+b,0)/v.length:null
const mid=v=>{const s=[...v].sort((a,b)=>a-b),m=s.length>>1;return !s.length?null:s.length%2?s[m]:(s[m-1]+s[m])/2}
// Free cash flow for a past year needs the balance sheet before it, for the change in working capital.
function past(years,tax){
 return years.map((y,i)=>{
  const b=years[i+1],moved=ok(y.working,b?.working)?y.working-b.working:null,after=ok(y.ebit)?y.ebit-Math.max(0,y.ebit)*tax:null
  const flow=ok(after,y.depreciation,y.capex,moved)?after+y.depreciation-y.capex-(y.leases||0)-moved:null
  const other=ok(y.operating,y.capex)?y.operating-y.capex-(y.leases||0):null
  return {...y,moved,after,flow,other,gap:ok(flow,other)&&y.revenue>0?(flow-other)/y.revenue:null,growth:ok(b?.revenue)&&b.revenue>0?y.revenue/b.revenue-1:null}
 })
}
function assume(d,forecast,capital,riskfree,debt,tax,years=YEARS){
 const ys=d.years,now=ys[0],share=(k,n)=>ys.slice(0,n).filter(y=>ok(y[k])&&y.revenue>0).map(y=>y[k]/y.revenue),out={}
 const span=Math.min(5,ys.length-1),cagr=span>=3&&ys[span].revenue>0?(now.revenue/ys[span].revenue)**(1/span)-1:null
 const f=(forecast||[]).filter(x=>x.average>0&&x.before>0),same=f[0]&&Math.abs(f[0].before/now.revenue-1)<.25&&(!f[0].end||(new Date(f[0].end)-new Date(now.end))/864e5<370)
 const g=Math.min(GROWTH,ok(riskfree)?riskfree:GROWTH),own=cagr==null?null:Math.max(g,(Math.min(CAP,cagr)+ECONOMY)/2),put=(k,value,why,extra)=>{out[k]={value,why,...extra}}
 const told=n=>n+' analyst'+(n===1?'':'s')+' on average, from Yahoo',mine='The last '+span+' years averaged '+(cagr*100).toFixed(1)+'% a year'+(cagr>CAP?', counted as 20%':'')+'. Fast or slow growth rarely lasts, so this is averaged with '+ECONOMY*100+'%, about how fast India’s economy grows with inflation'+(own===g?', then raised to long-run growth':'')+'.'
 // A leap far beyond the past, after a deal was announced, is probably sales being bought. The cost is not in these accounts, so the sales are left out too.
 const leap=same&&d.deal&&cagr!=null?f.findIndex(x=>x.average/x.before-1>Math.max(CAP,cagr+LEAP)):-1,clean=leap<0?f:f.slice(0,leap),bought=i=>'Analysts expect '+((f[i].average/f[i].before-1)*100).toFixed(1)+'%, but a deal was announced after these accounts (“'+d.deal.text+'”, '+d.deal.date+'). Its sales are left out, because its cost is not in the accounts. '+mine
 const one=same&&clean[0]?clean[0].average/clean[0].before-1:own,two=same&&clean[1]?clean[1].average/clean[1].before-1:leap>=0?own:one
 put('g1',one,leap===0?bought(0):same?told(f[0].analysts):cagr==null?'No forecasts and under four years of sales. Enter your own.':mine)
 put('g2',two,leap>=0&&f[1]?bought(1):same&&f[1]?told(f[1].analysts):'Same as year 1')
 const three=two==null?null:own==null?Math.max(g,Math.min(CAP,two)):same&&leap<0?Math.max(g,Math.min(CAP,(two+cagr)/2)):own
 put('g3',three,(same&&leap<0&&own!=null?'Midway between year 2 and the '+span+'-year average of '+(cagr*100).toFixed(1)+'%':'Same as year 2')+(three===CAP?', held to 20%':three===g?', at least long-run growth':'')+'. It then slows evenly to year '+years+'.')
 const margins=share('ebit',5)
 put('margin',mean(margins),'Average of '+margins.length+' year'+(margins.length===1?'':'s')+'. Last year was '+(margins[0]*100).toFixed(1)+'%. Reached by year '+SETTLE+'.')
 const spend=ys.slice(0,3).filter(y=>ok(y.capex)&&y.revenue>0),rents=spend.filter(y=>y.leases!=null)
 put('capex',spend.length?mean(spend.map(y=>y.capex/y.revenue))+(mean(rents.map(y=>y.leases/y.revenue))||0):null,'Average of '+spend.length+' year'+(spend.length===1?'':'s')+', less asset sales, plus lease payments. Moves by year '+years+' to what long-run growth needs.')
 const worn=share('depreciation',3);put('depreciation',mean(worn),'Average of '+worn.length+' year'+(worn.length===1?'':'s'))
 const tied=mid(share('working',3));put('working',tied==null?null:Math.max(0,tied),tied<0?'Was '+(tied*100).toFixed(1)+'%, so suppliers fund the business. Set to zero, as that may not grow for ever.':'Middle of the last three years. Growth needs this share of each extra rupee of sales.')
 put('g',g,'About India’s long-run inflation plus a little growth. It should not pass the risk-free rate'+(ok(riskfree)?' of '+(riskfree*100).toFixed(2)+'%':'')+'.')
 const b=now.bridge,used=b&&ok(now.equity,debt)?now.equity+debt-b.cash-b.current-b.noncurrent-b.associates:null,earned=ok(used,now.ebit)&&used>0?now.ebit*(1-tax)/used:null
 put('roic',ok(capital)?earned==null?capital+(used!=null&&used<=0&&now.ebit>0?EDGE:0):Math.max(capital,Math.min(capital+EDGE,earned)):null,(earned==null?'Its own return could not be worked out':'It earned '+(earned*100).toFixed(1)+'% last year')+'. Kept between the cost of capital and 5 points above, because competition wears high returns down.')
 return {values:out,earned,cagr,leap:leap>=0,alone:one!=null&&!(same&&clean[0])}
}
const gapDays=(a,b)=>(new Date(b)-new Date(a))/864e5
// The balance sheet the value starts from: the newest one filed, or the annual one.
const sheetOf=d=>d.held?{end:d.held.end,...d.held}:{end:d.base,...d.years[0].bridge}
// a: assumptions, m: {tax, capital, equity, years}. Year 1 is the year after the last annual balance sheet. The part of it before a newer balance sheet is already in that sheet's cash and debt, so only the rest is counted.
function project(d,a,m){
 const now=d.years[0],w=m.capital,last=m.years||YEARS
 if(!ok(now.revenue,now.ebit,a.g1,a.g2,a.g3,a.g,a.margin,a.capex,a.depreciation,a.working,a.roic,w,m.tax)||now.revenue<=0||w<=a.g||a.roic<=0)return null
 const first=now.ebit/now.revenue,keep=a.margin-Math.max(0,a.margin)*m.tax,end=a.depreciation+keep*a.g/a.roic-a.working*a.g/(1+a.g),rows=[],gone=d.held?gapDays(d.base,d.held.end)/365:0
 let sales=now.revenue
 for(let t=1;t<=last;t++){
  const growth=t===1?a.g1:t===2?a.g2:a.g3+(a.g-a.g3)*(t-3)/(last-3),before=sales;sales*=1+growth
  const margin=first+(a.margin-first)*Math.min(t,SETTLE)/SETTLE,ebit=sales*margin,taxed=Math.max(0,ebit)*m.tax,depreciation=sales*a.depreciation,capex=sales*(a.capex+(end-a.capex)*(t-1)/(last-1)),working=a.working*(sales-before)
  const flow=ebit-taxed+depreciation-capex-working,part=t===1?1-gone:1,factor=(1+w)**-(t===1?part/2:t-.5-gone)
  rows.push({t,growth,revenue:sales,margin,ebit,tax:taxed,depreciation,capex,working,flow,part,factor,present:flow*part*factor})
 }
 const z=rows.at(-1),next=(z.ebit-z.tax)*(1+a.g)*(1-a.g/a.roic),terminal=next/(w-a.g),later=terminal*z.factor,sum=rows.reduce((s,r)=>s+r.present,0)
 return {rows,sum,terminal,later,enterprise:sum+later,share:(later)/(sum+later),exit:z.ebit+z.depreciation>0?terminal*Math.sqrt(1+w)/(z.ebit+z.depreciation):null}
}
function value(d,a,m,debt){
 const p=project(d,a,m),b=d.years[0].bridge&&sheetOf(d)
 if(!p||!b||!ok(debt,m.equity)||!d.shares)return p&&{...p,each:null}
 const equity=p.enterprise+b.cash+b.current+b.noncurrent+b.associates-debt-b.minority,after=x=>gapDays(b.end,x),days=d.price?after(d.price.date):0
 // Cash from shares sold since the balance sheet, taken back to its date so that everything moves forward together.
 const raised=(d.raised||[]).reduce((s,r)=>s+r.cash/(1+m.equity)**(after(r.date)/365),0)
 const count=d.shares.count*d.shares.dilution,then=(equity+raised)/count,each=then*(1+m.equity)**(days/365)-d.paid
 return {...p,equity,raised,count,then,days,each}
}
// How much faster or slower than assumed sales would have to grow, in every early year, to match today's price.
function impliedShift(d,a,m,debt){
 const at=s=>value(d,{...a,g1:a.g1+s,g2:a.g2+s,g3:a.g3+s},m,debt)?.each,goal=d.price?.close
 let lo=-.2,hi=.3;if(!ok(at(lo),at(hi),goal)||at(lo)>goal||at(hi)<goal)return null
 for(let i=0;i<50;i++){const c=(lo+hi)/2;at(c)<goal?lo=c:hi=c}
 return (lo+hi)/2
}
const PULLS=[-.02,-.01,0,.01,.02],STEPS=[-.01,-.005,0,.005,.01],PUSHES=[-.04,-.02,0,.02,.04],SCALES=[.8,.9,1,1.1,1.2]
// Values with the rates moved, and with the business doing better or worse. The range is the middle nine cells of each.
function around(d,a,m,debt){
 const each=(x,y)=>value(d,{...a,...x},{...m,...y},debt)?.each??null
 const rates=PULLS.map(w=>STEPS.map(g=>each({g:a.g+g},{capital:m.capital+w}))),deals=PUSHES.map(g=>SCALES.map(s=>each({g1:a.g1+g,g2:a.g2+g,g3:a.g3+g,margin:a.margin*s},{})))
 const near=[rates,deals].flatMap(t=>t.slice(1,4).flatMap(r=>r.slice(1,4))).filter(x=>x!=null)
 return {rates,deals,low:near.length?Math.min(...near):null,high:near.length?Math.max(...near):null}
}
// The same assumptions with each choice of years.
const spansOf=(d,a,m,debt)=>CHOICES.map(years=>{const v=value(d,a,{...m,years},debt);return {years,each:v?.each??null,tenth:v?.rows[9].growth??null,share:v?.share??null}})
const pace=rows=>(rows.at(-1).revenue/(rows[0].revenue/(1+rows[0].growth)))**(1/rows.length)-1
if(typeof module!=='undefined')module.exports={past,assume,project,value,impliedShift,around,pace,sheetOf,spansOf,CHOICES,YEARS}
