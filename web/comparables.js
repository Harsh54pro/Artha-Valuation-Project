// Pricing from what investors pay for similar companies. Multiples are worked out here from their parts, because Yahoo's mix rupee prices with dollar accounts.
const WAYS=[['ebitda','EV / EBITDA','the last 12 months',true],['pe','P/E','the last 12 months',true],['pe1','P/E, this year','forecast earnings',true],['pe2','P/E, next year','forecast earnings',false],['sales','EV / sales','the last 12 months',false],['pb','P/B','book value',false]]
const LEAST=3,TINY=.01
const has=(...v)=>v.every(x=>x!=null&&Number.isFinite(x)),over=(a,b)=>has(a,b)&&a>0&&b>0?a/b:null
function quantile(v,q){const s=[...v].sort((a,b)=>a-b),i=(s.length-1)*q,l=Math.floor(i);return !s.length?null:s[l]+(s[Math.min(l+1,s.length-1)]-s[l])*(i-l)}
// Accounts in dollars are changed to rupees at RBI's rate. Any other currency is left out of the multiples that need it.
function figures(p,dollar,mine){
 const rate=p.financialCurrency==='USD'?dollar:p.financialCurrency==='INR'?1:null,cap=p.marketCap,price=p.currentPrice,money=v=>has(v,rate)?v*rate:null
 const net=has(money(p.totalDebt),money(p.totalCash))?money(p.totalDebt)-money(p.totalCash):null,ev=has(cap,net)?cap+net:null,eps=p.eps||[]
 const same=i=>eps[i]&&(!mine||!mine[i]?.end||!eps[i].end||Math.abs(new Date(eps[i].end)-new Date(mine[i].end))/864e5<46)?eps[i].average:null
 const f={sales:money(p.totalRevenue),ebitda:money(p.ebitda),pe:p.trailingEps,pe1:same(0),pe2:same(1),pb:p.bookValue}
 return {symbol:p.symbol,name:p.longName||p.symbol,cap,price,net,ev,base:f,growth:over(f.pe2,f.pe1)==null?null:f.pe2/f.pe1-1,margin:p.ebitdaMargins,roe:p.returnOnEquity,load:has(net)&&f.ebitda>0?net/f.ebitda:null,
  multiple:{sales:over(ev,f.sales),ebitda:over(ev,f.ebitda),pe:over(price,f.pe),pe1:over(price,f.pe1),pe2:over(price,f.pe2),pb:over(price,f.pb)}}
}
const worth=(way,x,m)=>{if(!has(x,m.base[way])||m.base[way]<=0)return null;if(way!=='ebitda'&&way!=='sales')return x*m.base[way];return has(m.net,m.cap,m.price)&&m.price>0?(x*m.base[way]-m.net)/(m.cap/m.price):null}
// kind: 'lender' has no useful enterprise value. 'mixed' has a lending arm, so its enterprise value is hard to compare.
function comparables(me,peers,dollar,kind='',picks={}){
 const m=figures(me,dollar),rows=peers.map(p=>{const f=figures(p,dollar,me.eps),size=has(f.cap,m.cap)?f.cap/m.cap:null,fit=size!=null&&size>=TINY&&size<=1/TINY;return {...f,size,used:picks.peers?.[p.symbol]??fit}}),used=rows.filter(r=>r.used)
 const ways=WAYS.filter(([k])=>kind!=='lender'||k!=='ebitda'&&k!=='sales').map(([k,label,basis,first])=>{
  const v=used.map(r=>r.multiple[k]).filter(x=>x!=null),[low,mid,high]=[.25,.5,.75].map(q=>quantile(v,q)),price=[low,mid,high].map(x=>worth(k,x,m))
  const normal=kind==='lender'?k!=='pe2':kind==='mixed'?first&&k!=='ebitda':first,can=price[1]!=null
  return {key:k,label,basis,count:v.length,low,mid,high,mine:m.multiple[k],price,can,on:can&&(picks.ways?.[k]??(normal&&v.length>=LEAST))}
 })
 const on=ways.filter(w=>w.on),mean=i=>on.length?on.reduce((s,w)=>s+w.price[i],0)/on.length:null
 return {me:m,rows,used,ways,on,low:mean(0),mid:mean(1),high:mean(2),middle:k=>quantile(used.map(r=>r[k]).filter(x=>has(x)),.5)}
}
if(typeof module!=='undefined')module.exports={comparables,figures,worth,quantile}
