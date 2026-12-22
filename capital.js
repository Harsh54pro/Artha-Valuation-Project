// Cost of capital arithmetic. A missing input gives null, never zero.
const TAX=.25168 // 22% base rate for companies, plus 10% surcharge and 4% cess
const middle=v=>{const s=v.filter(x=>x!=null).sort((a,b)=>a-b),m=s.length>>1;return !s.length?null:s.length%2?s[m]:(s[m-1]+s[m])/2}
const all=(...v)=>v.every(x=>x!=null&&Number.isFinite(x))
// Debt raises the risk of the shares. These take that effect out and put it back.
const unlever=(b,de,tax)=>all(b,de,tax)?b/(1+de*(1-tax)):null
const relever=(b,de,tax)=>all(b,de,tax)?b*(1+de*(1-tax)):null
const rated=(table,cover)=>table&&all(cover)?table.filter(r=>r[0]<=cover).at(-1)||null:null
function betaChoices(c,de,tax){
 const own=c.betas.find(b=>b.key==='monthly'),free=c.peers.filter(p=>p.months>=36).map(p=>c.lender?p.beta:unlever(p.beta,p.leverage,tax)).filter(x=>x!=null),out=[]
 if(own)out.push({key:'own',label:'This company',beta:own.beta,solid:own.count>=36},{key:'blume',label:'This company, moved a third of the way to 1',beta:own.beta*2/3+1/3})
 if(free.length>=3)out.push({key:'peers',label:'Peers, middle of '+free.length,beta:c.lender?middle(free):relever(middle(free),de,tax),solid:true})
 for(const r of c.industry?.regions||[])out.push({key:r.region,label:'Damodaran industry, '+({India:'India',Emerging:'emerging markets'}[r.region]||'global'),beta:relever(r.unlevered,de,tax),solid:r.region==='Global'||r.region==='India'&&r.firms>=20})
 const found=out.filter(x=>x.beta!=null)
 // Three separate readings, each counted once: the company, its peers, and the nearest industry figure that covers enough companies.
 const each=[[['own'],'this company'],[['peers'],'its peers'],[['India','Emerging','Global'],'its industry']].map(([keys,t])=>[found.find(x=>x.solid&&keys.includes(x.key)),t]).filter(([x])=>x)
 if(each.length>1)found.unshift({key:'average',label:'Average of '+each.map(([,t])=>t).join(', ').replace(/, ([^,]*)$/,' and $1'),beta:each.reduce((s,[x])=>s+x.beta,0)/each.length,solid:true,of:each.map(([x])=>x.key)})
 return found
}
function costOfCapital(c,edits={},choice=''){
 const d=c.debt,debt=d?d.loans+(d.lease||0):null,rating=c.lender?null:rated(c.ratings,d?.cover)
 const base={bond:c.bond?.rate,spread:c.country?.spread,erp:c.country?.erp,tax:TAX,margin:rating?.[2],share:all(debt,c.cap)&&c.cap>0?debt/(debt+c.cap):null}
 const use={...base,...edits},de=all(use.share)&&use.share<1?use.share/(1-use.share):null
 const choices=betaChoices(c,de,use.tax),picked=choices.find(x=>x.key===choice)||choices.find(x=>x.solid)||choices[0]
 const beta=edits.beta??picked?.beta??null,riskfree=all(use.bond,use.spread)?use.bond-use.spread:null
 const equityAt=b=>all(riskfree,b,use.erp)?riskfree+b*use.erp:null,equity=equityAt(beta)
 const before=all(use.bond,use.margin)?use.bond+use.margin:null,after=all(before,use.tax)?before*(1-use.tax):null
 const capital=c.lender||!all(equity,use.share)?null:use.share===0?equity:after==null?null:equity*(1-use.share)+after*use.share
 return {base,use,beta,picked:edits.beta==null?picked?.key:'',choices:choices.map(x=>({...x,equity:equityAt(x.beta)})),riskfree,equity,rating,before,after,capital,debt}
}
if(typeof module!=='undefined')module.exports={costOfCapital,betaChoices,unlever,relever,rated,middle,TAX}
