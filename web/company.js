// Company page. Opening a company always collects it live. Results appear part by part.
const $=s=>document.querySelector(s),esc=v=>String(v??'—').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const TABS=['Overview','Income statement','Balance sheet','Cash flow','Segments','Notes','Peers','Industry','Valuation inputs','DCF','Residual income','Comparables','Sum of the parts','Valuation summary','News','Prices','Ownership','Filings','Data checks']
const SHORT={'Income statement':'Income','Balance sheet':'Balance','Data checks':'Checks','Valuation inputs':'Inputs','Sum of the parts':'Parts','Residual income':'Residual',Ownership:'Owners','Valuation summary':'Summary'}
const TABLE={'Income statement':'income','Balance sheet':'balance','Cash flow':'cash','Segments':'segments'}
const UNITS={crore:['₹ crore',1e7],million:['₹ million',1e6],rupee:['₹',1]}
const VENDOR={'Income statement':'income','Balance sheet':'balance','Cash flow':'cash'}
let sotp={rows:{}},ri={},mix={},symbol='',data=null,job={},averages=null,reading={},topic='',tab='Overview',view='annual',source='filed',unit='crore',range=1250,message='',making=false,sector=null,area='',about='key',hits=[],at=-1,asked=0,edits={},betaPick='',plan={},comp={peers:{},ways:{}}
const num=(v,d=2)=>v==null?'—':Number(v).toLocaleString('en-IN',{minimumFractionDigits:d,maximumFractionDigits:d})
const day=s=>s?new Date(s+'T00:00:00').toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'}):'—'
const month=s=>new Date(s+'T00:00:00').toLocaleDateString('en-IN',{month:'short',year:'numeric'})
const link=(u,t)=>/^https:\/\//.test(u||'')?'<a href="'+esc(u)+'" target="_blank" rel="noreferrer">'+esc(t)+' ↗</a>':''
const title=(h,sub,tools='')=>'<div class="title"><div><h2>'+esc(h)+'</h2><p>'+esc(sub)+'</p></div><div class="tools">'+tools+'</div></div>'
const pct2=v=>v==null?'—':num(v*100)+'%'
const pct=v=>v==null?'—':num(v*100,1)+'%'
const pickOne=(name,now,options,says=name)=>'<select aria-label="'+says+'" data-set="'+name+'">'+options.map(([k,t])=>'<option value="'+k+'"'+(k===now?' selected':'')+'>'+t+'</option>').join('')+'</select>'
const money=()=>data.profile?.financialCurrency||'INR'
// A vendor statement in another currency keeps that currency. Nothing is converted.
const sign=c=>c==='INR'?'₹':c

const ownBeta=()=>data.capital?.betas.find(b=>b.key==='monthly')?.beta??null
function big(v,c='INR'){return v==null?'—':c==='INR'?'₹'+num(v/1e7,0)+' crore':c+' '+num(v/1e6,0)+' million'}
function statements(){
 const key=TABLE[tab],filed=data.filed?.[view]?.[key],alone=data.standalone?.[view]?.[key],ours=VENDOR[tab],vendor=ours&&data.vendor?.[ours]?.[view]
 const options=[...(filed?[['filed','As filed with NSE'+(alone?' · consolidated':'')]]:[]),...(alone?[['alone','As filed with NSE · standalone']]:[]),...(vendor?[['vendor','Yahoo standardised']]:[])]
 const tools=pickOne('view',view,[['annual','Annual'],['interim',key==='balance'||key==='cash'?'Half-yearly / quarterly':'Quarterly']])
 if(!options.length)return '<article>'+title(tab,'Nothing available for this view',tools)+'<div class="pad"><p>'+(key==='segments'?'The company filed no segment table that could be read, or reports a single segment.':'Neither source gave this statement. Data checks lists what failed.')+'</p></div></article>'
 const use=options.some(o=>o[0]===source)?source:options[0][0],pick=options.length>1?pickOne('source',use,options):''
 return use==='filed'?filedTable(filed,data.filed.basis,tools+pick):use==='alone'?filedTable(alone,'Standalone',tools+pick):vendorTable(vendor,tools+pick)
}
function filedTable(t,basis,tools){
 const div=UNITS[unit][1],per=u=>/share/i.test(u||'')
 const cell=(r,v)=>v==null?'—':per(r.unit)||!/^INR/.test(r.unit||'')?num(v):num(v/div)
 return '<article>'+title(tab,basis+' · '+UNITS[unit][0]+' · '+t.rows.filter(r=>r.role!=='heading').length+' lines as filed, not restated',tools+pickOne('unit',unit,Object.entries(UNITS).map(([k,v])=>[k,v[0]])))+
 '<div class="scroll"><table><thead><tr><th>Line item</th>'+t.cols.map(c=>'<th>'+(c.source?link(c.source,month(c.end)):month(c.end))+'</th>').join('')+'</tr></thead><tbody>'+
 t.rows.map(r=>'<tr class="'+(r.role==='heading'?'head':r.role==='total'?'total':'')+'"><td style="padding-left:'+(14+r.level*14)+'px">'+esc(r.label)+(per(r.unit)?' <small>₹ per share</small>':'')+'</td>'+(r.role==='heading'?'<td></td>'.repeat(t.cols.length):r.values.map(v=>'<td'+(v<0?' class="neg"':'')+'>'+cell(r,v)+'</td>').join(''))+'</tr>').join('')+
 '</tbody></table></div><div class="pad" style="padding-top:12px"><p>'+(view==='interim'&&(TABLE[tab]==='cash')?'Cash flow is the six months to September, or October to March where the company filed that. NSE carries it twice a year. ':'')+'Lines the company filed as zero in every period are hidden. A changed label starts a new row. Select a date to open the filing.</p></div></article>'
}
const TOTAL=/^(Total |Net Income$|Gross Profit|Operating (Income|Expense)$|EBIT|Pretax|Current (Assets|Liabilities)$|Inventory$|Stockholders Equity|Net Property|(Operating|Investing|Financing|Free) Cash Flow|Cost Of Revenue|Change In Working Capital|End Cash)/
function vendorTable(t,tools){
 const c=money(),div=c==='INR'?UNITS[unit][1]:1e6,name=c==='INR'?UNITS[unit][0]:c+' million'
 const cell=(r,v)=>v==null?'—':/EPS|Rate For Calcs/.test(r[1])?num(v):/Number$|Share Issued|Average Shares/.test(r[1])?num(v/1e7)+' cr':num(v/div)
 return '<article>'+title(tab,'Yahoo Finance · '+name+' · '+t.rows.length+' lines, vendor classification',tools+(c==='INR'?pickOne('unit',unit,Object.entries(UNITS).map(([k,v])=>[k,v[0]])):''))+
 (c!=='INR'?'<div class="pad"><p>Yahoo gives this company’s statements in '+esc(c)+'. They are not converted. The NSE filing is in rupees.</p></div>':'')+
 '<div class="scroll"><table><thead><tr><th>Line item</th>'+t.cols.map(x=>'<th>'+month(x)+'</th>').join('')+'</tr></thead><tbody>'+
 t.rows.map(r=>'<tr class="'+(TOTAL.test(r[0])?'total':'')+'"><td>'+esc(r[0])+(/Number$|Share Issued|Average Shares/.test(r[1])?' <small>shares</small>':'')+'</td>'+r.slice(2).map(v=>'<td'+(v<0?' class="neg"':'')+'>'+cell(r,v)+'</td>').join('')+'</tr>').join('')+
 '</tbody></table></div><div class="pad" style="padding-top:12px"><p>Components come before their total. Yahoo regroups what companies file, so use the NSE view where they differ.</p></div></article>'
}
function overview(){
 const p=data.profile||{},c=money(),facts=[['Market value',big(p.marketCap)],['Enterprise value',big(multiples(p).ev)],['P/E',num(p.trailingPE,1)],['P/B',num(p.priceToBook,1)],['EV / EBITDA',num(multiples(p).multiple.ebitda,1)],
  ['Revenue, last 12 months',big(p.totalRevenue,c)],['EBITDA margin',pct(p.ebitdaMargins)],['Net margin',pct(p.profitMargins)],['Return on equity',pct(p.returnOnEquity)],['Total debt',big(p.totalDebt,c)],['Cash',big(p.totalCash,c)],
  ['Free cash flow',big(p.freeCashflow,c)],['Shares outstanding',p.sharesOutstanding?num(p.sharesOutstanding/1e7)+' crore':'—'],['Beta against the Nifty 50',num(ownBeta())],['52-week range',p.fiftyTwoWeekLow?'₹'+num(p.fiftyTwoWeekLow,0)+' – '+num(p.fiftyTwoWeekHigh,0):'—']]
 const have=[['Income statement','income'],['Balance sheet','balance'],['Cash flow','cash']].map(([t,k])=>{const f=data.filed?.annual?.[k],v=data.vendor?.[k]?.annual,q=data.filed?.interim?.[k]
  return '<tr><td>'+t+'</td><td>'+(f?f.rows.filter(r=>r.role!=='heading').length+' lines · '+f.cols.length+' years':'—')+'</td><td>'+(q?q.cols.length+' periods':'—')+'</td><td>'+(v?v.rows.length+' lines · '+v.cols.length+' years':'—')+'</td></tr>'}).join('')
 return '<article>'+title('Key figures','Yahoo Finance · '+(data.parts.profile?.time||'').slice(0,10))+'<div class="facts">'+facts.map(([k,v])=>'<div><small>'+k+'</small><b>'+esc(v)+'</b></div>').join('')+'</div></article>'+
 '<article>'+title('Statements collected','Every line each source gives')+'<div class="scroll"><table><thead><tr><th>Statement</th><th>NSE annual</th><th>NSE interim</th><th>Yahoo annual</th></tr></thead><tbody>'+have+'</tbody></table></div></article>'+
 (p.longBusinessSummary?'<article>'+title('Business',[p.sector,p.industry].filter(Boolean).join(' · '),link(p.website,'Website'))+'<div class="pad"><p>'+esc(p.longBusinessSummary)+'</p></div></article>':'')
}
function peers(){
 const p=data.peers,me=mineNow()
 const cols=[['Market value',r=>r.marketCap&&r.marketCap/1e7,0,'₹ crore'],['P/E',r=>r.trailingPE,1],['P/B',r=>r.priceToBook,1],['EV / EBITDA',r=>multiples(r).multiple.ebitda,1],['Revenue growth',r=>r.revenueGrowth==null?null:r.revenueGrowth*100,1,'%, latest quarter'],
  ['EBITDA margin',r=>r.ebitdaMargins==null?null:r.ebitdaMargins*100,1,'%'],['Net margin',r=>r.profitMargins==null?null:r.profitMargins*100,1,'%'],['Return on equity',r=>r.returnOnEquity==null?null:r.returnOnEquity*100,1,'%'],['Debt / equity',r=>r.debtToEquity,1,'%'],['Beta',r=>r.beta,2,'Nifty 50, 5 years']]
 const rows=p?.rows||[],median=f=>{const v=rows.map(f).filter(x=>x!=null).sort((a,b)=>a-b),m=v.length>>1;return v.length<2?null:v.length%2?v[m]:(v[m-1]+v[m])/2}
 const line=(r,cls,extra)=>'<tr class="'+cls+'"><td>'+extra+'</td>'+cols.map(([,f,d])=>'<td>'+num(f(r),d)+'</td>').join('')
 return '<article>'+title('Peers',(p?.industry?p.industry+' · '+p.in_industry+' NSE companies'+(/, then /.test(p.industry)?' in the first':'')+' · ':'')+'closest in market value first','<input id="addpeer" aria-label="Peer ticker" placeholder="Ticker" size="12"><button data-act="add">Add peer</button>')+
 '<div class="scroll"><table class="pin"><thead><tr><th>Company</th>'+cols.map(c=>'<th>'+c[0]+(c[3]?'<br><small>'+c[3]+'</small>':'')+'</th>').join('')+'<th></th></tr></thead><tbody>'+line(me,'total',esc(data.name))+'<td></td></tr>'+
 rows.map(r=>line(r,'','<a href="/company?symbol='+encodeURIComponent(r.symbol)+'">'+esc(r.longName||r.symbol)+'</a>'+(r.chosen?' <small>added by you</small>':'')+(me.marketCap&&r.marketCap&&r.marketCap<me.marketCap/10?' <small>under a tenth of the size</small>':''))+'<td><button data-act="drop" data-peer="'+esc(r.symbol)+'" aria-label="Remove '+esc(r.symbol)+'" title="Remove">×</button></td></tr>').join('')+
 (rows.length>1?'<tr class="total"><td>Peer median</td>'+cols.map(([,f,d])=>'<td>'+num(median(f),d)+'</td>').join('')+'<td></td></tr>':'')+'</tbody></table></div><div class="pad" style="padding-top:12px"><p>This is a starting list from an industry label and size. Check that the businesses are really alike, then add or remove companies. The median leaves out '+esc(data.name)+'. Figures are Yahoo’s and may use different periods. Beta and EV / EBITDA are worked out here.</p></div></article>'
}
// Yahoo's figures for the company, only where the definition is close to the industry average beside it.
const OWN={'Beta (with debt)':()=>ownBeta(),'Gross margin':p=>p.grossMargins,'EBITDA / sales':p=>p.ebitdaMargins,'Net margin':p=>p.profitMargins,'Return on equity':p=>p.returnOnEquity,'Dividend payout':p=>p.payoutRatio,'P/E, trailing':p=>p.trailingPE,'P/E, forward':p=>p.forwardPE,
 'P/B':p=>money()==='INR'?p.priceToBook:null,'EV / sales':p=>multiples(p).multiple.sales,'EV / EBITDA':p=>multiples(p).multiple.ebitda,'Insider holding':p=>p.heldPercentInsiders,'Institutional holding':p=>p.heldPercentInstitutions}
async function loadSector(){
 const mine=symbol,choice=area
 try{
  const r=await fetch('/company/industry?symbol='+encodeURIComponent(mine)+'&choice='+encodeURIComponent(choice)),d=await r.json()
  if(mine!==symbol||choice!==area)return
  sector=r.ok?d:{error:d.error}
 }catch{sector={error:'The industry averages could not be read. Try again.'}}
 if(tab==='Industry'||tab==='Comparables')render()
 if(sector.running&&!sector.groups)setTimeout(loadSector,1500)
}
function industryView(){
 const s=sector,src=link('https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datacurrent.html','Aswath Damodaran, NYU Stern')
 if(!s?.groups)return '<article>'+title('Industry averages','From Aswath Damodaran’s data page')+'<div class="pad"><p role="status">'+(s?.error&&!s.running?esc(s.error):esc(s?.text||'Reading the industry averages')+'… The first download takes about a minute. After that every company uses the same copy.')+'</p></div></article>'
 const show=(v,k)=>v==null?'—':k==='pct'?num(v*100,1)+'%':num(v),p=data.profile||{},c=s.country,b=s.basis||{},few=s.industry&&s.firms.India<20
 const choose='<select aria-label="Industry" data-set="area"><option value="">'+(s.found?'Matched: '+esc(s.found):'Choose an industry')+'</option>'+s.industries.filter(x=>x!==s.found).map(x=>'<option'+(x===s.industry&&x!==s.found?' selected':'')+'>'+esc(x)+'</option>').join('')+'</select>'
 return '<article>'+title(s.industry||'No industry matched','Damodaran · data of '+day(s.updated)+(s.industry?' · '+num(s.firms.India,0)+' companies in India, '+num(s.firms.Emerging,0)+' in emerging markets, '+num(s.firms.Global,0)+' worldwide':''),choose)+'<div class="pad"><p>'+(s.industry&&s.industry!==s.found?'You chose this industry.'+(s.found?' Damodaran lists the company under '+esc(s.found)+'.':''):esc(s.how))+' Source: '+src+'</p>'+(few?'<div class="notice" style="margin:10px 0 0">Only '+s.firms.India+' Indian '+(s.firms.India===1?'company is':'companies are')+' in this average, so one unusual company can distort it. Compare it with the emerging market and global columns.</div>':'')+'</div></article>'+
 (c?'<article>'+title('India country risk','For a cost of equity · updated '+day(c.updated))+'<div class="facts">'+[['Moody’s rating',c.rating],['Default spread',show(c.spread,'pct')],['Country risk premium',show(c.crp,'pct')],['Mature market premium',show(c.mature,'pct')],['Total equity risk premium',show(c.erp,'pct')],['Corporate tax rate',show(c.tax,'pct')]].map(([k,v])=>'<div><small>'+k+'</small><b>'+esc(v)+'</b></div>').join('')+'</div></article>':'')+
 s.groups.map(g=>'<article>'+title(g.title,'Industry average'+(g.title==='Risk and cost of capital'&&b.riskfree!=null?' · dollar costs use a '+show(b.riskfree,'pct')+' US Treasury rate and a '+show(b.erp,'pct')+' equity premium':''))+'<div class="scroll"><table><thead><tr><th>Measure</th><th>India</th><th>Emerging markets</th><th>Global</th><th>'+esc(symbol)+'<br><small>Yahoo, latest'+(g.title==='Risk and cost of capital'?' · beta measured here':'')+'</small></th></tr></thead><tbody>'+g.rows.map(r=>'<tr><td>'+esc(r.label)+'</td>'+r.values.map(v=>'<td'+(v<0?' class="neg"':'')+'>'+show(v,r.kind)+'</td>').join('')+'<td>'+(OWN[r.label]?show(OWN[r.label](p),r.kind):'')+'</td></tr>').join('')+'</tbody></table></div></article>').join('')+
 '<p style="margin-bottom:14px">These are averages Damodaran calculates about once a year from thousands of companies. His cost of capital for India is in US dollars. The rupee line adds the inflation gap he assumes'+(b.inflation!=null?', '+show(b.inflation,'pct')+' in India against '+show(b.us_inflation,'pct')+' in the US':'')+'. The country risk figures are newer than the table, so they will not reproduce it exactly.</p>'
}
const RBI='https://www.rbi.org.in/'
function inputsView(){
 const c=data.capital,k=costOfCapital(c,edits,betaPick),d=c.debt,co=c.country,own=c.betas.find(b=>b.key==='monthly'),changed=Object.keys(edits).length||betaPick
 const field=(key,label,why,scale=100)=>{const v=key==='beta'?k.beta:k.use[key];return '<tr><td>'+label+'</td><td><input type="number" step="0.01" data-edit="'+key+'" aria-label="'+label+'" value="'+(v==null?'':+(v*scale).toFixed(2))+'" placeholder="—"'+(edits[key]!=null?' class="mine"':'')+'>'+(scale===100?' %':'')+'</td><td>'+(edits[key]!=null?'Your figure. Clear the box to go back.':why)+'</td></tr>'}
 const shown=(label,v,why)=>'<tr class="total"><td>'+label+'</td><td>'+pct2(v)+'</td><td>'+why+'</td></tr>'
 const gone=[!c.bond&&'RBI’s bond yield',!co&&'Damodaran’s country risk',k.beta==null&&'a beta',!c.lender&&!d&&'a filed balance sheet',!c.lender&&k.debt>0&&k.use.margin==null&&'a cost of debt'].filter(Boolean)
 const notes=(data.announcements||[]).filter(x=>x.kind==='Credit ratings'&&x.url).slice(0,4),e=data.estimates,rev=e?.revenue||[],eps=e?.eps||[]
 const range=b=>num(b.beta-2*b.error)+' to '+num(b.beta+2*b.error)
 return '<article>'+title('Cost of capital','In rupees · the return investors and lenders would need',changed?'<button data-act="reset">Undo my changes</button>':'')+
 '<div class="facts">'+[['Cost of equity',pct2(k.equity)],...(c.lender?[]:[['Cost of debt, after tax',k.debt===0?'No debt':pct2(k.after)],['Cost of capital',pct2(k.capital)]])].map(([a,b])=>'<div><small>'+a+'</small><b>'+b+'</b></div>').join('')+'</div>'+
 (gone.length?'<div class="pad" style="padding-top:12px"><div class="notice" style="margin:0">Not complete. Missing: '+gone.join(', ')+'. You can type your own figure below.</div></div>':'')+
 (c.lender?'<div class="pad" style="padding-top:12px"><p>This is a bank, finance company or insurer. Borrowing is its raw material, so only a cost of equity is useful.</p></div>':'')+
 '<div class="scroll"><table class="text inputs"><thead><tr><th>Input</th><th>Value</th><th>Where it comes from</th></tr></thead><tbody>'+
 field('bond','10-year government bond',c.bond?esc(c.bond.name)+', '+day(c.bond.date)+' · '+link(RBI,'RBI'):'RBI could not be read')+
 field('spread','Less India’s default risk',co?'Moody’s '+esc(co.rating)+' · Damodaran, '+day(co.updated)+'. It is taken out here because the risk premium below already has it.':'Damodaran’s file is not loaded yet')+
 shown('Risk-free rate',k.riskfree,'Bond yield less default risk')+
 field('beta','Beta',esc(k.choices.find(x=>x.key===k.picked)?.label||'')+'. Other choices are in the next table.',1)+
 field('erp','Equity risk premium for India',co?'Mature market '+pct2(co.mature)+' plus country risk '+pct2(co.crp)+' · Damodaran, '+day(co.updated):'Damodaran’s file is not loaded yet')+
 shown('Cost of equity',k.equity,'Risk-free rate + beta × risk premium')+
 (c.lender?'':field('margin','Company’s borrowing margin',k.debt===0?'Not needed, as there is no debt':k.rating?'Like a '+esc(k.rating[1])+' rating, from interest cover of '+num(d.cover,1)+' times. Added to the bond yield.':'Interest cover could not be worked out')+
 field('tax','Tax rate','India’s standard company rate with surcharge and cess'+(d?.tax!=null?'. This company paid '+pct(d.tax)+' in the year to '+day(d.end):''))+
 shown('Cost of debt, after tax',k.after,'(Bond yield + margin) × (1 − tax)')+
 field('share','Debt share of capital',d?'Debt '+big(k.debt)+(d.named?'':' (no borrowings line filed)')+(d.lease!=null?', with leases of '+big(d.lease)+(d.lease_source==='Yahoo'?' from Yahoo':''):'. Lease debt was not found, so it is left out')+' · market value '+big(c.cap)+' · balance sheet of '+day(d.end):'No filed balance sheet')+
 shown('Cost of capital',k.capital,'Each cost weighted by its share'))+'</tbody></table></div>'+
 '<div class="pad" style="padding-top:12px"><p>A starting point, not advice. Change any figure and the rest follows. Your changes are kept in this browser.</p></div></article>'+
 '<article>'+title('Which beta',own?'Measured on NSE prices: '+num(own.beta)+', and most likely between '+range(own):'This company has too little price history for its own beta')+
 '<div class="scroll"><table><thead><tr><th>Choice</th><th>Beta</th><th>Cost of equity</th><th></th></tr></thead><tbody>'+k.choices.map(x=>'<tr'+(x.key===k.picked?' class="total"':'')+'><td>'+esc(x.label)+(k.choices[0].of?.includes(x.key)?' <small>in the average</small>':'')+'</td><td>'+num(x.beta)+'</td><td>'+pct2(x.equity)+'</td><td>'+(x.key===k.picked?'In use':'<button data-beta="'+x.key+'">Use</button>')+'</td></tr>').join('')+'</tbody></table></div>'+
 '<div class="pad" style="padding-top:12px"><p>'+(c.lender?'Peer betas are used as measured, because debt is part of a lender’s business':'Peer and industry betas have the effect of their debt removed and this company’s added')+(c.industry&&!c.lender?' · industry: '+esc(c.industry.name)+(c.industry.regions[0]?.region==='India'?', '+c.industry.regions[0].firms+' Indian companies':''):'')+''+(k.choices[0]?.of?'. The average counts each reading marked above once, so an error in one of them matters less':'')+'. A single company’s beta is a rough figure, so a wide gap between these rows is a reason to test more than one.</p></div></article>'+
 (c.betas.length?'<article>'+title('Beta measured different ways','Websites use different periods and indexes, so their figures differ')+'<div class="scroll"><table><thead><tr><th>Period</th><th>Index</th><th>Beta</th><th>Likely range</th><th>Returns used</th><th>Movement explained by the index</th></tr></thead><tbody>'+c.betas.map(b=>'<tr><td>'+b.label+'</td><td>'+esc(b.index)+'</td><td>'+num(b.beta)+'</td><td>'+range(b)+'</td><td>'+b.count+'</td><td>'+pct(b.fit)+'</td></tr>').join('')+'</tbody></table></div></article>':'')+
 (c.peers.some(p=>p.beta!=null)?'<article>'+title('Peer betas','5 years, monthly, against the Nifty 50')+'<div class="scroll"><table><thead><tr><th>Company</th><th>Beta</th><th>Months</th><th>Debt / market value</th>'+(c.lender?'':'<th>Without debt</th>')+'</tr></thead><tbody>'+c.peers.map(p=>'<tr><td>'+esc(p.name||p.symbol)+(p.months&&p.months<36?' <small>under 3 years, not used</small>':'')+'</td><td>'+num(p.beta)+'</td><td>'+(p.months??'—')+'</td><td>'+pct(p.leverage)+'</td>'+(c.lender?'':'<td>'+num(unlever(p.beta,p.leverage,k.use.tax))+'</td>')+'</tr>').join('')+'</tbody></table></div></article>':'')+
 (c.lender?'':'<article>'+title('Borrowing margin','From interest cover, using Damodaran’s table of '+day(c.ratings_date))+'<div class="pad"><p>'+(d?'Operating profit before other income was '+big(d.ebit)+' and finance costs were '+big(d.interest)+' in the year to '+day(d.end)+(d.cover!=null?', so profit covers interest '+num(d.cover,1)+' times':'')+'. '+(k.rating?'Damodaran’s '+(c.size==='large'?'large':'smaller')+' company table reads that as '+esc(k.rating[1])+'.':'')+(d.cover<0?' The company made an operating loss, so this rating is not reliable. Enter your own margin.':'')+' This is an estimate on a world scale. An Indian agency’s AAA is a rating within India only.':'No annual statements filed with NSE could be read.')+'</p>'+(notes.length?'<p>Actual ratings filed by the company: '+notes.map(x=>link(x.url,day(x.time.slice(0,10)))).join(' · ')+'</p>':'')+'</div></article>')+
 '<article>'+title('Analyst forecasts',rev.length||eps.length?'Yahoo’s averages of published forecasts':'None published on Yahoo')+(rev.length||eps.length?'<div class="scroll"><table><thead><tr><th>Forecast</th><th>Average</th><th>Growth</th><th>Lowest</th><th>Highest</th><th>Analysts</th></tr></thead><tbody>'+
 [['Revenue',rev,v=>big(v)],['Earnings per share',eps,v=>v==null?'—':'₹'+num(v)]].flatMap(([t,rows,f])=>rows.map((x,i)=>'<tr><td>'+t+', year to '+(x.end?month(x.end):'—')+'</td><td>'+f(x.average)+'</td><td>'+(x.before>0&&!(c.lender&&t==='Revenue'&&!i)?pct(x.average/x.before-1):'—')+'</td><td>'+f(x.low)+'</td><td>'+f(x.high)+'</td><td>'+x.analysts+'</td></tr>')).join('')+'</tbody></table></div><div class="pad" style="padding-top:12px"><p>'+(e.target?'Average price target ₹'+num(e.target.mean,0)+', from ₹'+num(e.target.low,0)+' to ₹'+num(e.target.high,0)+'. ':'')+'Forecasts tend to be hopeful. Use them as a check on your own growth figures.</p></div>':'<div class="pad"><p>'+(e?'This is common for smaller companies. Use the company’s own history and the Industry tab for growth.':'Yahoo could not be read.')+'</p></div>')+'</article>'
}
const PLAN=[['g1','Sales growth, year 1'],['g2','Sales growth, year 2'],['g3','Sales growth, year 3'],['margin','Operating margin'],['capex','Capital spending, share of sales'],['depreciation','Depreciation, share of sales'],['working','Working capital, share of sales'],['g','Long-run growth, after year #'],['roic','Return on new investment, after year #']]
const horizon=()=>CHOICES.includes(plan.years)?plan.years:YEARS
// Why there is no DCF, or an empty string.
function dcfStop(k){
 const d=data.dcf
 if(data.capital.lender)return 'This method does not suit a bank, finance company or insurer. Its borrowing is part of the business, so there is no useful free cash flow before debt. The Residual and Comparables tabs work for it.'
 if(!d||!d.years.length)return 'No annual statements filed with NSE could be read, so there is no cash flow to start from.'
 const now=d.years[0]
 if(now.lending>.1)return 'Loans to customers are '+pct(now.lending)+' of this group’s assets, so a lending business is mixed into its accounts. One cash flow model for the whole group would mislead. The Parts tab values the lender on its own and adds the rest.'
 if(d.stretched)return 'Sales in the latest annual accounts are '+big(now.revenue)+', but the quarters filed up to '+day(now.end)+' point to about '+big(d.quarters)+' a year. The accounts probably cover more than 12 months, as happens when a company changes its year-end. A yearly projection from them would be wrong, so none is shown until a normal year is filed.'
 const want=[!d.base&&'a balance sheet for the latest year',now.revenue==null&&'sales',now.ebit==null&&'operating profit',now.capex==null&&'capital spending',!d.shares&&'the number of shares',k.capital==null&&'a cost of capital (see Valuation inputs)'].filter(Boolean)
 return want.length?'Not enough data. Missing: '+want.join(', ')+'.':''
}
function dcfModel(){
 const k=costOfCapital(data.capital,edits,betaPick),why=dcfStop(k);if(why)return {k,why}
 const d=data.dcf,debt=d.held?d.held.loans+(d.held.lease??data.capital.debt?.lease??0):k.debt,tax=k.use.tax,A=assume(d,data.estimates?.revenue,k.capital,k.riskfree,k.debt,tax,horizon()),a=Object.fromEntries(PLAN.map(([x])=>[x,plan[x]??A.values[x].value])),m={tax,capital:k.capital,equity:k.equity,years:horizon()}
 return {k,d,debt,tax,A,a,m,v:value(d,a,m,debt)}
}
const lending=()=>data.capital?.lender?'lender':data.dcf?.years[0]?.lending>.1?'mixed':''
const compsModel=()=>comparables(mineNow(),data.peers?.rows||[],data.capital?.dollar,lending(),comp)
function partsModel(){
 const s=data.sum;if(!s||s.why||!s.tables)return null
 return {s,v:sumParts(s,sotp),low:sumParts(s,sotp,1-SWING).each,high:sumParts(s,sotp,1+SWING).each}
}
function residualModel(){
 const d=data.residual,k=costOfCapital(data.capital,edits,betaPick),ke=k.equity;if(!d||d.why||!(d.book>0)||ke==null)return null
 const A=presume(d,ke,k.riskfree),a=Object.fromEntries(RESIDUAL.map(([x])=>[x,ri[x]??A.values[x].value])),v=residual(d,a,ke)
 if(!v)return {d,k,ke,A,a,v}
 const sides=[-.02,.02].flatMap(x=>[0,1].map(lasts=>residual(d,{...a,roe:a.roe+x,lasts},ke).each))
 return {d,k,ke,A,a,v,low:Math.min(...sides),high:Math.max(...sides)}
}
const mineNow=()=>({...data.profile,symbol,longName:data.name,eps:data.estimates?.eps,beta:ownBeta()})
const multiples=p=>figures(p,data.capital?.dollar)
const rs=x=>x==null?'—':(x<0?'−':'')+'₹'+num(Math.abs(x),0)
function dcfView(){
 const {k,why,d,debt,tax,A,a,m,v}=dcfModel(),cr=v=>v==null?'—':num(v/1e7,0),stop=(t,more='')=>'<article>'+title('Discounted cash flow','Value from the cash the business should produce')+'<div class="pad"><p>'+t+'</p>'+more+'</div></article>'
 if(why)return stop(why)
 const now=d.years[0],old=past(d.years,tax),price=d.price?.close,N=m.years
 const table='<article>'+title('Assumptions','Change any of them and everything here follows. Your figures are kept in this browser.',Object.keys(plan).length?'<button data-act="replan">Undo my changes</button>':'')+'<div class="scroll"><table class="text inputs"><thead><tr><th>Assumption</th><th>Value</th><th>Where the starting figure comes from</th></tr></thead><tbody>'+
  '<tr><td>Years for growth to slow</td><td>'+pickOne('horizon',String(N),CHOICES.map(n=>[String(n),n+' years']),'Years for growth to slow')+'</td><td>'+(N===YEARS?'The usual choice for a DCF':'Your choice')+'. A longer period suits a company with a long run of growth ahead and an edge that lasts. Judge it by the business, not by which value is closest to the price.</td></tr>'+
  PLAN.map(([x,t])=>[x,t.replace('#',N)]).map(([x,t])=>'<tr><td>'+t+'</td><td><input type="number" step="0.1" data-plan="'+x+'" aria-label="'+t+'" value="'+(a[x]==null?'':+(a[x]*100).toFixed(2))+'" placeholder="—"'+(plan[x]!=null?' class="mine"':'')+'> %</td><td>'+(plan[x]!=null?'Your figure. Clear the box to go back.':esc(A.values[x].why))+'</td></tr>').join('')+
  '<tr class="total"><td>Cost of capital</td><td>'+pct2(k.capital)+'</td><td>From the Valuation inputs tab, where it can be changed</td></tr></tbody></table></div></article>'
 if(!v||v.each==null)return stop(k.capital<=a.g?'The cost of capital must be above long-run growth, or the value has no limit. Lower the growth or check the cost of capital.':'Fill in the empty boxes below to get a value.')+table
 const shift=impliedShift(d,a,m,debt),speed=pace(v.rows),needed=shift==null?null:pace(project(d,{...a,g1:a.g1+shift,g2:a.g2+shift,g3:a.g3+shift},m).rows),b=sheetOf(d),leases=d.held?.lease??data.capital.debt?.lease,ebitda=now.ebit+now.depreciation
 const today=ebitda>0&&k.debt!=null&&data.capital.cap?(data.capital.cap+debt+b.minority-b.cash-b.current-b.noncurrent-b.associates)/ebitda:null,rivals=mid((data.peers?.rows||[]).map(p=>multiples(p).multiple.ebitda).filter(x=>x!=null))
 const {rates,deals,low:lowest,high:highest}=around(d,a,m,debt)
 const square=(corner,heads,sides,cells)=>'<div class="scroll"><table class="grid"><thead><tr><th>'+corner+'</th>'+heads.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+cells.map((r,i)=>'<tr><td>'+sides[i]+'</td>'+r.map((x,j)=>'<td class="'+(x!=null&&price&&x>=price?'up ':'')+(i===2&&j===2?'base':'')+'">'+rs(x)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'
 const label=e=>month(e),bought=old.slice(0,Math.min(5,old.length-1)).filter(y=>y.acquired>.02*y.revenue),odd=old.slice(0,3).filter(y=>Math.abs(y.gap)>.05),apart=data.profile?.sharesOutstanding?d.shares.count/data.profile.sharesOutstanding-1:null
 const built=d.held&&now.working!=null?d.held.working-now.working:null
 const warn=[now.ebit<=0&&'It made an operating loss last year. The model assumes a recovery to a '+pct(a.margin)+' margin, so the value rests on that.',
  v.each<=0&&'The value is zero or less on these assumptions. That means they do not support the debt, not that the shares are worthless.',
  price&&v.each>0&&Math.abs(v.each/price-1)>.5&&'The value is far from the price. The starting figures are a plain, average case: growth slows to '+pct(a.g)+' within '+N+' years and new investment earns little above its cost. The market may expect strong growth for much longer. Treat the gap as a reason to question the assumptions, not as proof that the shares are mispriced.',
  d.years.length<4&&'Only '+d.years.length+' comparable year'+(d.years.length===1?'':'s')+' of accounts'+(d.broken?', because its year-end changed or a year is missing':'')+'. Averages from so few years are weak.',
  old.slice(0,2).some(y=>y.split)&&'It sold or split off a business recently. Past sales and margins may include what has gone.',
  A.leap&&'Analysts’ sales forecasts were not used. They leap far above its past growth, and it announced a deal after these accounts: “'+esc(d.deal.text)+'”, '+day(d.deal.date)+'. The value is for the business without that deal. To include it, enter your own growth and allow for what it cost.',
  A.alone&&!A.leap&&plan.g1==null&&'There are no analyst forecasts that can be used, so sales growth is a rough estimate from its own past and the economy. Tested on 164 NSE companies, estimates made this way were typically 6 to 11 points a year away from what happened. Try other rates before relying on the value.',
  !A.leap&&d.deal&&/complet/i.test(d.deal.text)&&'It completed a deal after these accounts: “'+esc(d.deal.text)+'”, '+day(d.deal.date)+'. What it paid is not in the balance sheet used here.',
  d.raised?.length>0&&'It sold '+num(d.raised.reduce((s,r)=>s+r.count,0)/1e7)+' crore new shares to large investors on '+d.raised.map(r=>day(r.date)).join(', ')+', after these accounts. The shares are counted. The cash is estimated at '+big(d.raised.reduce((s,r)=>s+r.cash,0))+' from that day’s closing price, and the true price was probably a little lower.',
  bought.length>0&&'It bought businesses in the year to '+bought.map(y=>label(y.end)).join(', ')+'. Past growth includes sales that were bought, and the model does not assume more deals.',
  odd.length>0&&'In the year to '+odd.map(y=>label(y.end)).join(', ')+', free cash flow built from the accounts is far from the filed cash flow. Items may have moved between lines, so check the working capital figure.',
  Math.abs(apart)>.02&&'Shares filed with NSE and Yahoo’s count differ by '+pct(Math.abs(apart))+'. Shares may have been issued or split.',
  b.minority>.05*now.equity&&'Outside shareholders own part of its subsidiaries. That is taken off at book value, '+big(b.minority)+', and may be worth more.',
  d.passed&&'A newer balance sheet, of '+day(d.passed.end)+', was not used because it has no line for '+d.passed.gone.join(' or ')+'.',
  d.held&&d.held.lease==null&&leases!=null&&'The balance sheet of '+day(b.end)+' has no lease line, so the lease debt of '+day(d.base)+' is used.',
  Math.abs(built)>.02*now.revenue&&'Working capital '+(built>0?'rose':'fell')+' by '+big(Math.abs(built))+' between '+day(d.base)+' and '+day(b.end)+'. If that is seasonal, '+(built>0?'cash is low and the value may be slightly low.':'cash is high and the value may be slightly high.'),
  leases==null&&'Lease debt was not found, so the value may be slightly high.',
  k.riskfree!=null&&a.g>k.riskfree+1e-9&&'Long-run growth is above the risk-free rate. No company can outgrow the economy for ever.',
  v.each>0&&v.share>.8&&pct(v.share)+' of the value comes from after year '+N+', so it depends heavily on the long-run figures.',
  old.slice(0,3).some(y=>y.leases==null&&y.capex!=null)&&'It did not file lease payments separately in at least one year, so the other years’ share is used.'].filter(Boolean)
 const rows=[['Sales growth',y=>pct(y.growth)],['Sales',y=>cr(y.revenue)],['Operating margin',y=>pct(y.margin??(y.ebit==null?null:y.ebit/y.revenue))],['Operating profit',y=>cr(y.ebit)],['Less tax on it',y=>cr(y.tax??(y.ebit==null?null:y.ebit-y.after))],['Add depreciation',y=>cr(y.depreciation)],['Less capital spending and leases',y=>cr(y.capex==null?null:y.capex+(y.leases||0))],['Less growth in working capital',y=>cr(y.working==null?null:'t' in y?y.working:y.moved)],['Free cash flow',y=>cr(y.flow),'total'],['Worth today of ₹1',y=>y.factor==null?'':num(y.factor)],['Present value',y=>y.present==null?'':cr(y.present),'total']]
 const before=old.filter(y=>y.capex!=null).slice(0,3).reverse(),end=t=>{const x=new Date(d.base+'T00:00:00');x.setFullYear(x.getFullYear()+t);return x.toLocaleDateString('en-IN',{month:'short',year:'numeric'})}
 const line=(t,x,cls='',why='')=>'<tr class="'+cls+'"><td>'+t+(why?' <small>'+why+'</small>':'')+'</td><td>'+x+'</td></tr>'
 return '<article>'+title('Discounted cash flow',d.basis+' accounts to '+day(d.base)+(d.held?', balance sheet of '+day(b.end):'')+' · value on '+day(d.price?.date))+'<div class="facts">'+[['Value per share',v.each>0?rs(v.each):'Below zero','main'],['Range',highest>0?(lowest>0?rs(lowest):'Below zero')+' to '+rs(highest):'—'],['Price',price?'₹'+num(price):'—'],['Value against price',price&&v.each>0?(v.each>price?'+':'')+pct(v.each/price-1):'—'],['Cost of capital',pct2(k.capital)]].map(([x,y,c])=>'<div class="'+(c||'')+'"><small>'+x+'</small><b>'+y+'</b></div>').join('')+'</div>'+
 '<div class="pad" style="padding-top:12px"><p>This is what the assumptions below imply, not a price forecast or advice. The range covers small changes in growth, margin and cost of capital.</p></div></article>'+
 (warn.length?'<div class="notice"><b>Check before relying on this</b>'+warn.map(x=>'<div style="margin-top:5px">• '+x+'</div>').join('')+'</div>':'')+table+
 '<article>'+title('Does it make sense?','Three tests from outside the model')+'<div class="scroll"><table class="text"><tbody>'+
 '<tr><td><b>What the price assumes</b></td><td>'+(needed==null?'No growth rate between 20 points below and 30 above these assumptions gives today’s price.':'Today’s price fits sales growing about '+pct(needed)+' a year for '+N+' years, with everything else unchanged. This model assumes '+pct(speed)+'.'+(A.cagr==null?'':' The last '+Math.min(5,d.years.length-1)+' years averaged '+pct(A.cagr)+'.'))+'</td></tr>'+
 '<tr><td><b>Multiple in year '+N+'</b></td><td>'+(v.exit==null?'Not meaningful, as there is no profit.':'The model values the business at '+num(v.exit,1)+' times EBITDA then. It trades at '+num(today,1)+' times now'+(rivals?', and its peers at about '+num(rivals,1)+' on Yahoo’s figures':'')+'. A slower-growing business should have a lower multiple.')+'</td></tr>'+
 '<tr><td><b>Value after year '+N+'</b></td><td>'+pct(v.share)+' of the total. '+(N===10?'Half to three quarters is common over ten years.':'It is lower than in a ten-year model, because more years are counted one by one.')+'</td></tr></tbody></table></div></article>'+
 '<article>'+title('Cash flows','₹ crore · past years as filed, then the projection')+'<div class="scroll"><table><thead><tr><th>Year to</th>'+before.map(y=>'<th>'+label(y.end)+'</th>').join('')+v.rows.map(y=>'<th>'+end(y.t)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(([t,f,c])=>'<tr class="'+(c||'')+'"><td>'+t+'</td>'+before.map(y=>'<td>'+f(y)+'</td>').join('')+v.rows.map(y=>'<td class="ahead">'+f(y)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div><div class="pad" style="padding-top:12px"><p>Operating profit leaves out other income and one-off items. Cash is assumed to arrive evenly through each year.'+(d.held?' The present value of the first year counts only the cash after '+day(b.end)+', because the rest is already in that balance sheet.':'')+' Capital spending moves towards what long-run growth needs.</p></div></article>'+
 '<article>'+title('From business value to one share','₹ crore, on '+day(b.end))+'<div class="scroll"><table><tbody>'+line('Cash flows to '+end(N),cr(v.sum),'',d.held?'after '+day(b.end):'')+line('Value after year '+N,cr(v.later))+line('Value of the business',cr(v.enterprise),'total')+line('Add cash and bank balances',cr(b.cash))+line('Add investments',cr(b.current+b.noncurrent),'','at book value')+line('Add associates and joint ventures',cr(b.associates),'','at book value')+line('Less debt'+(leases!=null?' and leases':''),cr(debt))+line('Less outside shareholders of subsidiaries',cr(b.minority),'','at book value')+line('Value of the shares',cr(v.equity),'total')+(v.raised>0?line('Add cash from shares sold since',cr(v.raised),'','estimated, taken back to '+day(b.end)):'')+line('Shares, in crore',num(v.count/1e7),'','filed for '+day(d.shares.end)+(d.shares.placed>0?', plus '+num(d.shares.placed/1e7)+' sold since':'')+(d.shares.dilution>1?', with employee options':''))+line('Value per share on '+day(b.end),'₹'+num(v.then))+line('Moved forward '+Math.round(v.days)+' days at the cost of equity'+(d.paid?', less ₹'+num(d.paid)+' of dividends paid':''),'₹'+num(v.each),'total')+'</tbody></table></div></article>'+
 '<article>'+title('If growth lasts longer','The same assumptions, with more years before growth settles at '+pct(a.g))+'<div class="scroll"><table><thead><tr><th>Years for growth to slow</th><th>Value per share</th><th>Against price</th><th>Sales growth in year 10</th><th>Value after that</th></tr></thead><tbody>'+spansOf(d,a,m,debt).map(x=>'<tr class="'+(x.years===N?'total':'')+'"><td>'+x.years+' years'+(x.years===N?' <small>in use</small>':'')+'</td><td>'+rs(x.each)+'</td><td>'+(price&&x.each>0?(x.each>price?'+':'')+pct(x.each/price-1):'—')+'</td><td>'+pct(x.tenth)+'</td><td>'+pct(x.share)+'</td></tr>').join('')+'</tbody></table></div><div class="pad" style="padding-top:12px"><p>'+(v.exit==null?'':'When growth has slowed, the business is valued at '+num(v.exit,1)+' times EBITDA'+(today==null?'':'. It trades at '+num(today,1)+' times now')+'. ')+'More years of fast growth usually raise the value, but few companies keep it up for 15 or 20 years. The model does not test whether this one can.</p></div></article>'+
 '<article>'+title('If the rates are different','Value per share · green is at or above today’s price')+square('Cost of capital ↓ · long-run growth →',STEPS.map(g=>pct(a.g+g)),PULLS.map(w=>pct(k.capital+w)),rates)+'</article>'+
 '<article>'+title('If the business does better or worse','Value per share · green is at or above today’s price')+square('Growth in years 1 to 3 ↓ · operating margin →',SCALES.map(s=>pct(a.margin*s)),PUSHES.map(g=>g?(g>0?'+':'−')+num(Math.abs(g*100),0)+' points a year':'As assumed'),deals)+'</article>'
}
// Low, middle and high of each row on one scale, with today's price as a dashed line.
function spans(bars,price){
 const ends=bars.flatMap(b=>b.v).concat(price).filter(x=>x!=null),top=Math.max(...ends)*1.04,floor=Math.max(0,Math.min(...ends)*.9),spot=x=>Math.max(0,Math.min(100,(x-floor)/(top-floor)*100))
 return bars.map(b=>{const l=spot(b.v[0]),r=spot(b.v[2]);return '<div class="bar-row '+(b.on?'on':'')+'" title="'+esc(b.t)+': '+rs(b.v[0])+' to '+rs(b.v[2])+(b.v[1]!=null?', middle '+rs(b.v[1]):'')+'"><span>'+b.t+'<small>'+b.s+'</small></span><div class="track"><div class="span" style="left:'+l+'%;width:'+(r-l)+'%">'+(b.v[1]!=null&&r>l?'<i style="left:'+(spot(b.v[1])-l)/(r-l)*100+'%"></i>':'')+'</div><div class="now" style="left:'+spot(price)+'%"></div></div><span>'+rs(b.v[0])+' – '+rs(b.v[2])+'</span></div>'}).join('')
}
const spansKey=price=>'<div class="key" style="margin-top:10px"><span><b style="background:var(--accent)"></b>Counted in the value</span><span><b style="background:#a9b6c2"></b>For comparison</span><span><b style="background:#172b40;width:3px;height:14px;vertical-align:-3px"></b>Middle</span><span><b style="background:none;border-left:2px dashed #ae3240;border-radius:0;width:2px;height:14px;vertical-align:-3px"></b>Price today, ₹'+num(price,0)+'</span></div>'
function compsView(){
 const lender=data.capital?.lender,mixed=lending()==='mixed',c=compsModel(),me=c.me,price=data.prices?.days.at(-1)[1]??me.price,x1=x=>num(x,1),changed=Object.keys(comp.peers).length||Object.keys(comp.ways).length
 if(!c.rows.length||!has(price,me.cap))return '<article>'+title('Comparable companies','Value from what investors pay for similar businesses')+'<div class="pad"><p>'+(c.rows.length?'Yahoo gave no price or market value for this company.':'There are no peers yet. Add some on the Peers tab.')+'</p></div></article>'
 const names=c.ways.filter(w=>w.can),mids=c.on.map(w=>w.price[1]),t=data.twelve,mine=mineNow(),dcf=dcfModel(),model=dcf.v?.each>0?around(dcf.d,dcf.a,dcf.m,dcf.debt):null
 const off=t?.ebitda>0&&me.base.ebitda>0&&!lender?me.base.ebitda/t.ebitda-1:null,tiny=c.used.filter(r=>r.size!=null&&(r.size<.1||r.size>10)),left=c.rows.filter(r=>!r.used&&comp.peers[r.symbol]==null)
 const jump=has(me.base.pe,me.base.pe1)&&me.base.pe>0?me.base.pe1/me.base.pe-1:null
 const other=(data.peers?.rows||[]).filter(p=>c.used.some(r=>r.symbol===p.symbol)&&p.industry&&data.profile?.industry&&p.industry!==data.profile.industry)
 const warn=[other.length>0&&other.length*2>=c.used.length&&other.length+' of the '+c.used.length+' peers used are in a different industry from '+esc(data.profile.industry)+' ('+esc([...new Set(other.map(p=>p.industry))].join(', '))+'). Investors may pay very different multiples there, so this value can be badly wrong. Untick those that are not alike.',
  c.mid>0&&Math.abs(c.mid/price-1)>.5&&'The value is far from the price. That more often means the peers are not alike than that the shares are mispriced.',
  c.mid>0&&dcf.v?.each>0&&(c.mid>1.5*dcf.v.each||dcf.v.each>1.5*c.mid)&&'The DCF gives '+rs(dcf.v.each)+', which is very different. The DCF starts from this company’s own cash flows with plain growth, while this method takes on whatever growth the market is paying for in the peers.',
  c.used.length<4&&'Only '+c.used.length+' peer'+(c.used.length===1?' is':'s are')+' used. A good comparison needs about five or more. Add closer ones on the Peers tab.',
  tiny.length>0&&tiny.map(r=>esc(r.name)).join(', ')+(tiny.length===1?' is':' are')+' more than ten times smaller or larger. Size alone can explain a different multiple.',
  left.length>0&&left.map(r=>esc(r.name)).join(', ')+(left.length===1?' was':' were')+' left out for being about a hundred times smaller or larger, or having no market value. Tick to include.',
  mids.length>1&&Math.max(...mids)>1.5*Math.min(...mids)&&'The methods disagree: the middle values run from '+rs(Math.min(...mids))+' to '+rs(Math.max(...mids))+'. Find out why before using the average.',
  t&&t.before>0&&Math.abs(t.exceptional)>.1*t.before&&'One-off '+(t.exceptional<0?'losses':'gains')+' were '+big(Math.abs(t.exceptional))+' in the last four quarters, so P/E on past earnings is distorted. Prefer forecast earnings.',
  Math.abs(jump)>.3&&'Analysts expect this year’s earnings per share to be '+pct(Math.abs(jump))+' '+(jump>0?'higher':'lower')+' than the last 12 months. The two P/E methods will differ for that reason.',
  Math.abs(off)>.1&&'Yahoo’s EBITDA for the last 12 months is '+pct(Math.abs(off))+' '+(off>0?'above':'below')+' the figure from the NSE filings ('+big(t.ebitda)+').',
  mixed&&'This group has a lending arm, so its debt is not like that of its peers. EV / EBITDA is not ticked for that reason.',
  me.base.pe<=0&&'It made a loss in the last 12 months, so P/E on past earnings cannot be used.'].filter(Boolean)
 const bars=[...names.map(w=>({t:w.label,s:w.count+' peer'+(w.count===1?'':'s')+' · '+x1(w.low)+' to '+x1(w.high)+' times',v:w.price,on:w.on})),...(model?[{t:'DCF',s:'from the DCF tab',v:[model.low,dcf.v.each,model.high]}]:[]),...(has(mine.fiftyTwoWeekLow,mine.fiftyTwoWeekHigh)?[{t:'Share price, 52 weeks',s:'lowest to highest',v:[mine.fiftyTwoWeekLow,null,mine.fiftyTwoWeekHigh]}]:[])]
 const field=spans(bars,price)
 const show=c.ways.map(w=>w.key),label=k=>WAYS.find(w=>w[0]===k)[1],fy=i=>mine.eps?.[i]?.end?' to '+month(mine.eps[i].end):''
 const tests=[['Forecast earnings growth, next year','growth',pct,1],...(lender?[]:[['EBITDA margin','margin',pct,1]]),['Return on equity','roe',pct,1],...(lender?[]:[['Debt less cash, times EBITDA','load',x1,-1]])].map(([t,k,f,s])=>({t,mine:me[k],mid:c.middle(k),f,s})).filter(x=>has(x.mine,x.mid)),better=tests.filter(x=>(x.mine-x.mid)*x.s>0).length
 const areas=sector?.groups?.flatMap(g=>g.rows)||[],his=[['EV / EBITDA','EV / EBITDA'],['P/E, total value over total profit','P/E'],['P/B','P/B']].map(([a,b])=>[b,areas.find(r=>r.label===a)?.values]).filter(([b,v])=>v&&!(lender&&b[0]==='E'))
 return '<article>'+title('Comparable companies','Value from what investors pay for similar businesses · prices of '+day(data.prices?.days.at(-1)[0]),changed?'<button data-act="recomp">Undo my changes</button>':'')+'<div class="facts">'+[['Value per share',rs(c.mid),'main'],['Range',c.mid==null?'—':rs(c.low)+' to '+rs(c.high)],['Price','₹'+num(price)],['Value against price',c.mid>0?(c.mid>price?'+':'')+pct(c.mid/price-1):'—'],['DCF value',dcf.v?.each>0?rs(dcf.v.each):'—']].map(([a,b,k])=>'<div class="'+(k||'')+'"><small>'+a+'</small><b>'+b+'</b></div>').join('')+'</div>'+
 '<div class="pad" style="padding-top:12px"><p>'+(c.mid==null?'No method has at least three peers with a usable figure. Add peers, or tick a method below.':'The average of the ticked methods, using the middle peer. The range runs from the lower quarter to the upper quarter of peers. This shows how the market prices similar companies today, which can be wrong for all of them at once. It is not advice.')+'</p></div></article>'+
 (warn.length?'<div class="notice"><b>Check before relying on this</b>'+warn.map(x=>'<div style="margin-top:5px">• '+x+'</div>').join('')+'</div>':'')+
 '<article>'+title('All methods side by side','Value per share')+'<div class="field">'+field+spansKey(price)+'</div></article>'+
 '<article>'+title('Methods','Tick the ones to count')+'<div class="scroll"><table><thead><tr><th>Method</th><th>'+esc(symbol)+'</th><th>Lower quarter</th><th>Middle peer</th><th>Upper quarter</th><th>Peers</th><th>Value per share</th></tr></thead><tbody>'+c.ways.map(w=>'<tr class="'+(w.on?'':'off')+'"><td><label><input type="checkbox" data-useway="'+w.key+'"'+(w.on?' checked':'')+(w.can?'':' disabled')+'> '+w.label+' <small>'+w.basis+(w.key==='pe1'?fy(0):w.key==='pe2'?fy(1):'')+'</small></label></td><td>'+x1(w.mine)+'</td><td>'+x1(w.low)+'</td><td>'+x1(w.mid)+'</td><td>'+x1(w.high)+'</td><td>'+w.count+'</td><td>'+rs(w.price[1])+'</td></tr>').join('')+'</tbody></table></div><div class="pad" style="padding-top:12px"><p>EV is market value plus debt less cash. A multiple is left blank when profit is negative or a figure is missing. Peers with a different year-end are left out of forecast P/E. '+(lender?'EV multiples are left out, because debt is a lender’s raw material.':'EV / sales and P/B start unticked, because they ignore differences in margin and return.')+'</p></div></article>'+
 '<article>'+title('Peers used','Tick the ones to count. Add or remove companies on the Peers tab.')+'<div class="scroll"><table><thead><tr><th>Company</th><th>Market value<br><small>₹ crore</small></th>'+show.map(k=>'<th>'+label(k)+'</th>').join('')+'</tr></thead><tbody><tr class="total"><td>'+esc(data.name)+'</td><td>'+num(me.cap/1e7,0)+'</td>'+show.map(k=>'<td>'+x1(me.multiple[k])+'</td>').join('')+'</tr>'+c.rows.map(r=>'<tr class="'+(r.used?'':'off')+'"><td><label><input type="checkbox" data-usepeer="'+esc(r.symbol)+'"'+(r.used?' checked':'')+'> '+esc(r.name)+'</label></td><td>'+num(has(r.cap)?r.cap/1e7:null,0)+'</td>'+show.map(k=>'<td>'+x1(r.multiple[k])+'</td>').join('')+'</tr>').join('')+
 his.map(([,],i)=>i?'':['India','emerging markets','worldwide'].map((n,j)=>'<tr class="off"><td>Damodaran’s average, '+n+' <small>'+esc(sector.industry)+', January</small></td><td></td>'+show.map(k=>'<td>'+x1(his.find(h=>h[0]===label(k))?.[1][j])+'</td>').join('')+'</tr>').join('')).join('')+'</tbody></table></div></article>'+
 (tests.length?'<article>'+title('Should it be above or below the middle?','A better business deserves a higher multiple')+'<div class="scroll"><table><thead><tr><th>Measure</th><th>'+esc(symbol)+'</th><th>Middle peer</th><th></th></tr></thead><tbody>'+tests.map(x=>'<tr><td>'+x.t+'</td><td>'+x.f(x.mine)+'</td><td>'+x.f(x.mid)+'</td><td>'+((x.mine-x.mid)*x.s>0?'Better':'Weaker')+'</td></tr>').join('')+'</tbody></table></div><div class="pad" style="padding-top:12px"><p>'+esc(data.name)+' is better than the middle peer on '+better+' of '+tests.length+'. '+(better*2>tests.length?'That supports a value in the upper half of the range.':better*2<tests.length?'That supports a value in the lower half of the range.':'That supports a value near the middle.')+' These figures are Yahoo’s and say nothing about brand, governance or risk.</p></div></article>':'')
}
// One business on each row, priced on its own multiple.
function partsView(){
 const s=data.sum,head='Sum of the parts',sub='Value from pricing each business on its own',stop=(t,more='')=>'<article>'+title(head,sub)+'<div class="pad"><p>'+t+'</p>'+more+'</div></article>'
 if(!s)return stop('The filings have not been read yet.')
 if(s.why)return stop(esc(s.why))
 if(!s.tables)return stop('Damodaran’s industry multiples are still being downloaded. Open this tab again in a minute.')
 const cut=sotp.discount??0,{v,low,high}=partsModel(),price=data.prices?.days.at(-1)[1],cr=x=>x==null?'—':num(x/1e7,0),x1=x=>x==null?'—':num(x,1),per=x=>x==null||!v.count?null:x/v.count
 const model=dcfModel(),like=compsModel().mid
 const changed=Object.keys(sotp.rows).length||sotp.basis||sotp.discount!=null||sotp.extra!=null||sotp.place,places={India:'India',Emerging:'emerging markets',Global:'worldwide'},top=[...v.rows].sort((a,b)=>(b.value||0)-(a.value||0))[0],lender=v.rows.find(r=>r.lends)
 const move=r=>r.half!=null&&r.before>0?r.half/r.before-1:null,swing=v.rows.filter(r=>r.result>.15*s.result&&Math.abs(move(r))>.15),vague=v.rows.filter(r=>!r.mine&&r.way!=='book'&&!sotp.rows[r.key]?.industry&&!/^Matched/.test(r.how)&&r.value>.1*v.gross),loss=v.rows.filter(r=>!(r.profit>0)&&!r.lends),short=v.rows.filter(r=>r.quarters<4&&!r.gone),gone=v.rows.filter(r=>r.gone),names=l=>l.map(r=>esc(r.name)).join(', '),implied=impliedMultiple(v,price,cut),net=v.rows.reduce((t,r)=>t+(r.profit||0),0)-v.cost,whole=v.each!=null&&price&&net>0&&!lender?(price*v.count/(1-cut)-v.extra)/(1-v.slice)-v.cash+v.debt:null,trades=whole>0?whole/net:null
 const warn=[v.missing.length>0&&'No total can be given. Missing: '+v.missing.map(esc).join(', ')+'. Where it is a business, choose another way to price it or type a multiple.',
  v.each>0&&price&&Math.abs(v.each/price-1)>.4&&'The value is far from the price. Check the multiples first: an industry average may be for faster-growing or better companies than this one.',
  swing.length>0&&swing.map(r=>esc(r.name)+' earned '+pct(Math.abs(move(r)))+(move(r)<0?' less':' more')).join(', ')+' in the last two quarters than in the same two a year before. '+(v.half?'Profit here is the last two quarters doubled, which ignores seasons.':'The last 12 months mix both. Switch profit to the last two quarters to see the difference.'),
  vague.length>0&&'The names of '+names(vague)+' do not settle which industry to compare with. Choose the closest one below.',
  loss.length>0&&names(loss)+(loss.length===1?' makes':' make')+' a loss, so no profit multiple fits. The capital invested is used instead, which is generous if the losses go on.',
  ...v.rows.filter(r=>r.odd&&!v.half).map(r=>esc(r.name)+' '+(r.odd.value<0?'lost ':'made ')+big(Math.abs(r.odd.value))+' in the quarter to '+day(r.odd.end)+', against the other three. That looks like a one-off, or a cost moved between lines.'),
  short.length>0&&names(short)+(short.length===1?' was':' were')+' reported separately in only part of the 12 months. The rest is inside another segment, so the total is complete but the split is not.',
  gone.length>0&&names(gone)+' had no profit figure in the latest quarter. It may have been renamed, joined to another or sold. Set its multiple to 0 only if it was sold.',
  v.cost>.15*s.result&&'Costs and income outside the segments come to '+big(v.cost)+' a year, '+pct(v.cost/(v.half?v.rows.reduce((t,r)=>t+(r.profit||0),0):s.result))+' of segment profit. This includes depreciation if the segments file profit before it, and assumes all other income sits outside them. If some is inside, the true cost is lower and the value higher.'+(v.cost>.4*s.result?' At this size, the value is not reliable.':''),
  s.ended?.length>0&&s.ended.map(esc).join(', ')+' '+(s.ended.length===1?'is':'are')+' left out, because the group no longer counts '+(s.ended.length===1?'it':'them')+' in its own profit.',
  s.raised>0&&'It sold new shares after its last balance sheet. They are counted, with '+big(s.raised)+' of cash estimated from that day’s closing price.',
  s.shared<=0&&'The filings show no net cost outside the segments, so nothing is taken off for a head office.',
  lender&&'The lender’s own loans are inside its capital. The rest of the group’s cash and debt come from the unallocated lines of the segment note. Outside shareholders are taken off at the lender’s multiple of book value, as most of them usually own part of the lender.',
  !lender&&v.slice>.03&&'Outside shareholders own '+pct(v.slice)+' of the group’s book equity, so that slice of the value is taken off. If they own part of its best businesses, the true amount is higher.',
  s.money?.associates>.05*v.gross&&'Associates and joint ventures are counted at book value, '+big(s.money.associates)+'. Listed ones may be worth far more. Add the difference as your own adjustment.',
  !lender&&s.money&&s.money.lease==null&&'Lease debt was not found, so the value may be slightly high.',
  Math.abs(s.apart)>.03&&'Sales in the segment note differ from the income statement by '+pct(Math.abs(s.apart))+'.',
  top?.value>.85*v.gross&&pct(top.value/v.gross)+' of the value is '+esc(top.name)+'. This is close to a single business, so the parts add little to the other methods.'].filter(Boolean)
 // The steps from the businesses to one share, drawn as bars that start where the last one ended.
 const steps=v.each==null?[]:[...v.rows.filter(r=>r.value).map(r=>[r.name,r.value]),['Costs outside the segments',-v.shared],['Cash and investments',v.cash],['Debt'+(lender?' and other items':' and leases'),-v.debt],['Outside shareholders',-v.outside],['Your adjustment',v.extra],['Holding company discount',-v.cut]].filter(([,x])=>Math.abs(x)>=.002*Math.abs(v.gross))
 const chart=ladder(steps.map(([t,x])=>[t,per(x)]),v.each,price)
 const ways=r=>pickOne('way:'+r.key,r.way,[['profit','Profit'],['sales','Sales'],['book',r.lends?'Net assets':'Capital invested']],'How to price '+esc(r.name)),label={profit:'EV / EBIT',sales:'EV / sales',book:'of capital'},options=Object.keys(s.tables).filter(n=>!/^Total Market$/.test(n)).sort().map(n=>[esc(n),esc(n===MIX?'All companies, without financials':n)])
 const rows=v.rows.map(r=>'<tr><td><b>'+esc(r.name)+'</b></td><td>'+cr(r.revenue)+'</td><td'+(r.profit<0?' class="neg"':'')+'>'+cr(r.profit)+'</td><td>'+(move(r)==null?'—':(move(r)>0?'+':'')+pct(move(r)))+'</td><td>'+cr(r.capital)+'</td><td class="stack">'+ways(r)+(r.way==='book'&&!r.lends?'':pickOne('like:'+r.key,esc(r.industry),options,'Industry to compare '+esc(r.name)+' with'))+'</td><td class="times"><input type="number" step="0.1" min="0" data-times="'+esc(r.key)+'" aria-label="Multiple for '+esc(r.name)+'" value="'+(r.multiple==null?'':+r.multiple.toFixed(2))+'"'+(r.mine?' class="mine"':'')+'><br><small>'+label[r.way]+(r.mine?' · yours':r.found?.place?' · '+places[r.found.place]+', '+r.found.firms+' companies'+(r.found.industry!==r.industry?', all industries':''):'')+'</small></td><td>'+cr(r.value)+'</td><td>'+(r.value!=null&&v.gross>0?pct(r.value/v.gross):'—')+'</td></tr>').join('')
 const line=(t,x,cls='',why='')=>'<tr class="'+cls+'"><td>'+t+(why?' <small>'+why+'</small>':'')+'</td><td>'+x+'</td></tr>',box=(k,x,unit,t)=>'<input type="number" step="1" data-part="'+k+'" aria-label="'+t+'" value="'+x+'"'+(sotp[k]!=null?' class="mine"':'')+'> '+unit
 const cuts=[0,.1,.2,.3],scales=[.8,.9,1,1.1,1.2],near=x=>Math.abs(x-cut)<1e-9
 return '<article>'+title(head,s.basis+' accounts · four quarters to '+day(s.end),(changed?'<button data-act="reparts">Undo my changes</button> ':'')+pickOne('place',sotp.place||'India',[['India','Multiples: India'],['Emerging','Multiples: emerging markets'],['Global','Multiples: worldwide']],'Where multiples come from')+pickOne('basis',v.half?'half':'twelve',[['twelve','Profit: last 12 months'],...(s.rows.some(r=>r.half!=null)&&s.shared_half!=null?[['half','Profit: last two quarters × 2']]:[])]))+'<div class="facts">'+[['Value per share',v.each==null?'—':v.each>0?rs(v.each):'Below zero','main'],['Range',v.each==null||high<=0?'—':(low>0?rs(low):'Below zero')+' to '+rs(high)],['Price',price?'₹'+num(price):'—'],['Value against price',price&&v.each>0?(v.each>price?'+':'')+pct(v.each/price-1):'—'],['DCF value',model.v?.each>0?rs(model.v.each):'—'],['Comparables value',like>0?rs(like):'—']].map(([a,b,k])=>'<div class="'+(k||'')+'"><small>'+a+'</small><b>'+b+'</b></div>').join('')+'</div>'+
 '<div class="pad" style="padding-top:12px"><p>Each business is priced on the average multiple of companies in its own industry. The range is every multiple '+pct(SWING)+' lower and higher. This is what these multiples imply, not a forecast or advice.</p></div></article>'+
 (warn.length?'<div class="notice"><b>Check before relying on this</b>'+warn.map(x=>'<div style="margin-top:5px">• '+x+'</div>').join('')+'</div>':'')+
 (v.each==null?'':'<article>'+title('From the businesses to one share','₹ per share')+'<div class="field">'+chart+ladderKey(price)+'</div></article>')+
 '<article>'+title('The businesses','₹ crore · change how each is priced, what it is compared with, or the multiple')+'<div class="scroll"><table class="parts"><thead><tr><th>Business</th><th>Sales</th><th>Profit before<br>interest and tax</th><th>Last two quarters<br>on a year ago</th><th>Capital<br>invested</th><th>Priced on, and<br>compared with</th><th>Multiple</th><th>Value</th><th>Share</th></tr></thead><tbody>'+rows+'</tbody></table></div><div class="pad" style="padding-top:12px"><p>Multiples are Damodaran’s averages of '+day(s.dated)+'. '+(sotp.place?'Your choice of region':'India’s')+' is used unless it covers under '+s.few+' companies or is extreme.'+' The market has moved since, so replace a multiple when you know a better one.</p></div></article>'+
 '<article>'+title('From the businesses to the shares','₹ crore')+'<div class="scroll"><table class="inputs"><tbody>'+line('All businesses',cr(v.gross),'total')+line('Less costs outside the segments',cr(v.shared),'',v.cost>0?cr(v.cost)+' a year at the average multiple of '+x1(v.average):'')+line('Add cash and investments',cr(v.cash),'',lender?'unallocated assets, '+day(s.end):s.money?'book value, '+day(s.money.end)+(s.raised>0?', plus shares sold since':''):'')+line('Less debt'+(lender?'':' and leases'),cr(v.debt),'',lender?'unallocated liabilities, '+day(s.end):'')+line('Less outside shareholders of subsidiaries',cr(v.outside),'',lender?'book value × '+x1(Math.max(1,lender.multiple??1)):v.slice?pct(v.slice)+' of the value, their part of book equity':'')+line('Your adjustment',box('extra',sotp.extra==null?'':+(sotp.extra/1e7).toFixed(0),'₹ crore','Your adjustment in crore rupees'),'','such as listed stakes worth more than book')+line('Less holding company discount',box('discount',+(cut*100).toFixed(1),'%','Holding company discount in percent'),'','none unless you add one')+line('Value of the shares',cr(v.equity),'total')+line('Shares, in crore',v.count?num(v.count/1e7):'—','',s.shares?'filed for '+day(s.shares.end)+(s.shares.dilution>1?', with employee options':''):'')+line('Value per share',v.each==null?'—':'₹'+num(v.each),'total')+'</tbody></table></div></article>'+
 (implied&&price?'<article>'+title('What the price assumes','Today’s price, with every other part as above')+'<div class="pad"><p>'+(implied.multiple==null?(implied.below?'The other parts alone are worth more than today’s price, so the market is paying nothing for '+esc(implied.name)+' or values the others lower.':'No reasonable multiple for '+esc(implied.name)+' reaches today’s price.'):'At ₹'+num(price)+' the market pays about <b>'+x1(implied.multiple)+' times</b> profit before interest and tax for '+esc(implied.name)+'. The table uses '+x1(implied.used)+'. Decide which of the two is easier to defend.')+(trades>0?' The whole group trades at about '+x1(trades)+' times its profit after shared costs, against '+x1(v.average)+' for the parts.':'')+'</p></div></article>':'')+
 (v.each==null?'':'<article>'+title('If the multiples are different','Value per share · green is at or above today’s price')+'<div class="scroll"><table class="grid"><thead><tr><th>Holding company discount ↓ · all multiples →</th>'+scales.map(x=>'<th>'+(x===1?'As above':(x>1?'+':'−')+num(Math.abs(x-1)*100,0)+'%')+'</th>').join('')+'</tr></thead><tbody>'+(cuts.some(near)?cuts:[...cuts,cut].sort((a,b)=>a-b)).map(c=>'<tr><td>'+pct(c)+'</td>'+scales.map(x=>{const e=sumParts(s,sotp,x,c).each;return '<td class="'+(price&&e>=price?'up ':'')+(x===1&&near(c)?'base':'')+'">'+rs(e)+'</td>'}).join('')+'</tr>').join('')+'</tbody></table></div><div class="pad" style="padding-top:12px"><p>Holding companies often trade below the sum of their parts, because owners cannot reach the parts directly. A group that runs its businesses itself may deserve no discount.</p></div></article>')
}
// Bars that start where the last one ended, then the total.
function ladder(steps,total,price){
 let run=0;const bars=steps.map(([t,x])=>{const from=run;run+=x;return {t,x,a:Math.min(from,run),b:Math.max(from,run)}});bars.push({t:'Value per share',x:total,a:Math.min(0,total),b:Math.max(0,total),end:true})
 const most=Math.max(...bars.map(b=>b.b),price||0)*1.03,least=Math.min(0,...bars.map(b=>b.a)),spot=x=>(x-least)/(most-least)*100
 return bars.map(b=>'<div class="bar-row step '+(b.end?'end':b.x>=0?'on':'')+'" title="'+esc(b.t)+': '+rs(b.x)+' a share"><span>'+esc(b.t)+'</span><div class="track"><div class="span" style="left:'+spot(b.a)+'%;width:'+Math.max(.3,spot(b.b)-spot(b.a))+'%"></div>'+(price?'<div class="now" style="left:'+spot(price)+'%"></div>':'')+'</div><span>'+(b.end||b.x<0?'':'+')+rs(b.x)+'</span></div>').join('')
}
const ladderKey=price=>'<div class="key" style="margin-top:10px"><span><b style="background:var(--accent)"></b>Adds value</span><span><b style="background:#a9b6c2"></b>Takes value away</span><span><b style="background:#172b40"></b>Total</span>'+(price?'<span><b style="background:none;border-left:2px dashed #ae3240;border-radius:0;width:2px;height:14px;vertical-align:-3px"></b>Price today, ₹'+num(price,0)+'</span>':'')+'</div>'
const RESIDUAL=[['e1','Earnings per share, year 1',1],['e2','Earnings per share, year 2',1],['roe','Return on equity from year '+CALM,100],['payout','Share of profit paid as dividends',100],['g','Long-run growth of book value',100],['lasts','Extra profit that lasts each year after year '+SPAN,100]]
// Book value plus the profit earned above what owners require. Works for banks too.
function residualView(){
 const d=data.residual,head='Residual income',sub='Book value plus the profit earned above what owners require',stop=t=>'<article>'+title(head,sub)+'<div class="pad"><p>'+t+'</p></div></article>'
 if(!d)return stop('The accounts have not been read yet.')
 if(d.why)return stop(esc(d.why))
 if(!(d.book>0))return stop('Book value is below zero, so a return on it means nothing. This method cannot value the company.')
 const k=costOfCapital(data.capital,edits,betaPick),ke=k.equity;if(ke==null)return stop('A cost of equity is needed first. See the Inputs tab.')
 const {A,a,v,low,high}=residualModel(),price=d.price?.close,two=x=>num(x),model=dcfModel()
 const table='<article>'+title('Assumptions','Change any of them and everything here follows. Your figures are kept in this browser.',Object.keys(ri).length?'<button data-act="reresidual">Undo my changes</button>':'')+'<div class="scroll"><table class="text inputs"><thead><tr><th>Assumption</th><th>Value</th><th>Where the starting figure comes from</th></tr></thead><tbody>'+
  RESIDUAL.map(([x,t,m])=>'<tr><td>'+t+'</td><td>'+(m===1?'₹ ':'')+'<input type="number" step="0.1" data-res="'+x+'" aria-label="'+t+'" value="'+(a[x]==null?'':+(a[x]*m).toFixed(2))+'" placeholder="—"'+(ri[x]!=null?' class="mine"':'')+'>'+(m===1?'':' %')+'</td><td>'+(ri[x]!=null?'Your figure. Clear the box to go back.':esc(A.values[x].why))+'</td></tr>').join('')+'<tr class="total"><td>Cost of equity</td><td>'+pct2(ke)+'</td><td>What owners require. From the Inputs tab, where it can be changed</td></tr></tbody></table></div></article>'
 if(!v)return stop(a.g>=ke?'Long-run growth must be below the cost of equity. Lower the growth.':a.lasts<0||a.lasts>1?'The share of extra profit that lasts must be between 0% and 100%.':'Fill in the empty boxes below to get a value.')+table
 const need=solve(d,a,ke,'roe',-.5,3),cost=solveCost(d,{...a,lasts:1}),t=data.twelve,first=d.years[0]
 const prior=d.years.filter(y=>y.roe!=null),wild=!d.moved&&prior.length>1&&Math.max(...prior.map(y=>y.roe))-Math.min(...prior.map(y=>y.roe))>.2,moves=d.years.filter((y,i)=>y.other!=null&&d.years[i+1]&&Math.abs(y.other)>.1*d.years[i+1].equity),off=d.before&&d.each>0?d.before/d.each-1:null,share=d.book/v.then
 const warn=[d.moved&&'Yahoo’s yearly statements give a book value of ₹'+num(d.moved.statement,0)+' a share, but its latest figure is ₹'+num(d.moved.now,0)+'. The statements probably follow US accounting rules. Analysts follow the Indian accounts, so the latest figure is used, taken back to '+day(d.base)+'. Its past returns are not comparable and are left out.',
  d.raised?.length>0&&'It sold '+num(d.raised.reduce((s,r)=>s+r.count,0)/1e7)+' crore new shares after its last accounts. Book value includes them, with '+big(d.raised.reduce((s,r)=>s+r.cash,0))+' of cash estimated from that day’s closing price.',
  d.lender&&!d.moved&&'Bank and finance company filings with NSE are not read yet, so these figures are Yahoo’s and have not been checked against a filing.',
  price&&v.each>0&&Math.abs(v.each/price-1)>.4&&'The value is far '+(v.each<price?'below the price. This method gives little credit for growth or for profits after year '+SPAN+', so it is usually the lowest of the methods for strong companies.':'above the price. Check the return on equity first, as the market may expect less.')+' The tests below show what the price needs.',
  share<.35&&'Book value is only '+pct(share)+' of the value. Much of what this company owns, such as brands and know-how, is not in its accounts. The method works best where book value is most of the value, as in banks.',
  a.roe<ke&&'The return on equity is below the cost of equity. Each rupee kept in the business is worth less than a rupee, so the value is below book value.',
  !d.told.length&&'No analyst forecasts were found for these years, so profit comes from the return on equity alone.',
  d.alone&&'Analysts’ earnings of ₹'+num(d.before)+' for last year match the parent company (₹'+num(d.alone)+'), not the group (₹'+num(d.each)+').',
  !d.alone&&Math.abs(off)>.1&&'Analysts put last year’s earnings per share at ₹'+num(d.before)+', but the accounts give ₹'+num(d.each)+'. They may leave out one-off items.',
  wild&&'Its return on equity ran from '+pct(Math.min(...prior.map(y=>y.roe)))+' to '+pct(Math.max(...prior.map(y=>y.roe)))+'. An average of such different years is a weak guide.',
  moves.length>0&&'Book value moved by a tenth or more for reasons other than profit and dividends in the year to '+moves.map(y=>month(y.end)).join(', ')+'. That can be a share issue, a buyback, a merger or a business split off.',
  d.years.some(y=>y.sold)&&'It sold or split off a business. Past profit here is from what is left, but past book value may include what has gone.',
  d.stretched&&'The latest accounts cover more than 12 months, so their profit is left out.',
  t&&t.before>0&&Math.abs(t.exceptional)>.1*t.before&&'One-off '+(t.exceptional<0?'losses':'gains')+' were '+big(Math.abs(t.exceptional))+' in the last four quarters.',
  model.v?.each>0&&v.each>0&&(model.v.each>1.5*v.each||v.each>1.5*model.v.each)&&'The DCF gives '+rs(model.v.each)+'. The two would agree on the same assumptions. '+(model.v.each>v.each?'The DCF lets today’s profits continue for ever, while here extra profit fades after year '+SPAN+'. It also starts from past margins, not from analysts’ earnings.':'The DCF starts from past margins and spending, while this starts from analysts’ earnings and the return on equity.')].filter(Boolean)
 const mine=d.years.filter(y=>y.equity!=null).slice(0,3).reverse(),per=x=>x==null?null:x/d.count,end=t=>{const x=new Date(d.base+'T00:00:00');x.setFullYear(x.getFullYear()+t);return x.toLocaleDateString('en-IN',{month:'short',year:'numeric'})},before=y=>d.years[d.years.indexOf(y)+1]
 const rows=[['Book value at the start',y=>two(per(before(y)?.equity)),r=>two(r.open)],['Earnings per share',y=>two(per(y.profit)),r=>two(r.profit)],['Return on equity',y=>pct(y.roe),r=>pct(r.roe)],['Less what owners require',y=>'',r=>two(r.charge)],['Extra profit',y=>'',r=>two(r.extra),'total'],['Dividends',y=>two(per(y.dividends)),r=>two(r.dividend)],['Book value at the end',y=>two(per(y.equity)),r=>two(r.close)],['Extra profit in today’s money',y=>'',r=>two(r.present),'total']]
 const square=(corner,heads,sides,cells)=>'<div class="scroll"><table class="grid"><thead><tr><th>'+corner+'</th>'+heads.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+cells.map((r,i)=>'<tr><td>'+sides[i]+'</td>'+r.map(([x,on])=>'<td class="'+(x!=null&&price&&x>=price?'up ':'')+(on?'base':'')+'">'+rs(x)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'
 const roes=[-.04,-.02,0,.02,.04].map(x=>a.roe+x),costs=[-.02,-.01,0,.01,.02].map(x=>ke+x),stays=[...new Set([0,.6,.8,1,a.lasts])].sort((x,y)=>x-y),tail=v.each-v.then
 const steps=[['Book value',d.book],['Extra profit, years 1 to '+SPAN,v.sum],['Extra profit after year '+SPAN,v.later],['Moved to today, less dividends',tail]].filter(([,x],i)=>!i||Math.abs(x)>.002*v.then)
 return '<article>'+title(head,d.source+' to '+day(d.base)+' · value on '+day(d.price?.date))+'<div class="facts">'+[['Value per share',v.each>0?rs(v.each):'Below zero','main'],['Range',high>0?(low>0?rs(low):'Below zero')+' to '+rs(high):'—'],['Price',price?'₹'+num(price):'—'],['Value against price',price&&v.each>0?(v.each>price?'+':'')+pct(v.each/price-1):'—'],['Book value per share','₹'+num(d.book)],['DCF value',model.v?.each>0?rs(model.v.each):'—']].map(([x,y,c])=>'<div class="'+(c||'')+'"><small>'+x+'</small><b>'+y+'</b></div>').join('')+'</div>'+
 '<div class="pad" style="padding-top:12px"><p>A company is worth its book value, plus any profit above what its owners could expect elsewhere for the same risk. The range covers a return on equity 2 points lower and higher, with extra profit that stops after year '+SPAN+' or never fades.'+(d.lender?'':' For a company that is not a lender, this value is for comparison and is not in the Summary figure unless you add it there.')+' This is what the assumptions imply, not a forecast or advice.</p></div></article>'+
 (warn.length?'<div class="notice"><b>Check before relying on this</b>'+warn.map(x=>'<div style="margin-top:5px">• '+x+'</div>').join('')+'</div>':'')+table+
 '<article>'+title('What the value is made of','₹ per share')+'<div class="field">'+ladder(steps,v.each,price)+ladderKey(price)+'</div></article>'+
 '<article>'+title('Does it make sense?','What today’s price needs')+'<div class="scroll"><table class="text"><tbody>'+
 '<tr><td><b>Price to book value</b></td><td>'+(price?'It trades at '+num(price/d.book,1)+' times the book value of '+day(d.base)+'. These assumptions support '+num(v.each/d.book,1)+' times.':'No price.')+'</td></tr>'+
 '<tr><td><b>Return the price needs</b></td><td>'+(need==null?'No return on equity up to 300% gives today’s price with everything else unchanged.':'Today’s price needs a return on equity of about '+pct(need)+' from year '+CALM+'. This model uses '+pct(a.roe)+(A.past!=null?', and it earned '+pct(A.past)+' in the past':'')+'.')+'</td></tr>'+
 '<tr><td><b>Cost of equity the price needs</b></td><td>'+(cost==null?'No cost of equity above long-run growth gives today’s price, even if extra profit never fades.':'If the profits here are right and extra profit never fades, buyers at today’s price would earn about '+pct(cost)+' a year. The Inputs tab says they should ask for '+pct(ke)+'.')+'</td></tr></tbody></table></div></article>'+
 '<article>'+title('Year by year','₹ per share, on today’s number of shares · past years as reported, then the projection')+'<div class="scroll"><table><thead><tr><th>Year to</th>'+mine.map(y=>'<th>'+month(y.end)+'</th>').join('')+v.rows.map(r=>'<th>'+end(r.t)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(([t,f,g,c])=>'<tr class="'+(c||'')+'"><td>'+t+'</td>'+mine.map(y=>'<td>'+f(y)+'</td>').join('')+v.rows.map(r=>'<td class="ahead">'+g(r)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div><div class="pad" style="padding-top:12px"><p>'+(d.moved?'Past years follow the other accounting rules, so they do not join up with the projection. ':'')+'A negative dividend means the growth assumed needs new share capital.</p></div></article>'+
 '<article>'+title('If the return or its cost is different','Value per share · green is at or above today’s price')+square('Return on equity ↓ · cost of equity →',costs.map(pct),roes.map(pct),roes.map((r,i)=>costs.map((c,j)=>[residual(d,{...a,roe:r},c)?.each,i===2&&j===2])))+'</article>'+
 '<article>'+title('If extra profit lasts longer','Value per share · green is at or above today’s price')+square('Lasts each year after year '+SPAN+' ↓ · return on equity →',roes.map(pct),stays.map(x=>num(x*100,0)+'%'+(x===0?' <small>stops at once</small>':x===1?' <small>never fades</small>':'')),stays.map(s=>roes.map((r,j)=>[residual(d,{...a,roe:r,lasts:s},ke)?.each,s===a.lasts&&j===2])))+'</article>'
}
// Every method with its value, its range, and the facts that decide how well it suits the company.
function methods(){
 const out=[],p=data.profile||{},lender=!!data.capital?.lender,dcf=dcfModel(),first=data.estimates?.eps?.[0]
 if(dcf.v?.each!=null){
  const d=dcf.d,old=past(d.years,dcf.tax),r=around(d,dcf.a,dcf.m,dcf.debt)
  out.push({key:'dcf',mid:dcf.v.each,low:r.low,high:r.high,model:dcf,...judge('dcf',{value:dcf.v.each,loss:d.years[0].ebit<=0,years:d.years.length,fall:first?.before>0?first.average/first.before-1:null,late:dcf.v.share,horizon:dcf.m.years,bought:old.slice(0,Math.min(5,old.length-1)).some(y=>y.acquired>.02*y.revenue),split:old.slice(0,2).some(y=>y.split)})})
 }else out.push({key:'dcf',why:dcf.why||'Its assumptions are incomplete. See the DCF tab.'})
 const res=residualModel()
 if(res?.v){
  const roe=res.d.years.map(y=>y.roe).filter(x=>x!=null)
  out.push({key:'residual',mid:res.v.each,low:res.low,high:res.high,model:res,...judge('residual',{lender,extra:res.a.roe-res.ke,past:roe.length,wild:!res.d.moved&&roe.length>1&&Math.max(...roe)-Math.min(...roe)>.2,moved:!!res.d.moved,told:res.d.told.length})})
 }else out.push({key:'residual',why:data.residual?.why||(data.residual?.book<=0?'Its book value is below zero.':'Its assumptions are incomplete. See the Residual tab.')})
 const c=compsModel(),mids=c.on.map(w=>w.price[1])
 if(c.mid!=null){
  const rows=(data.peers?.rows||[]).filter(q=>c.used.some(r=>r.symbol===q.symbol)),other=rows.filter(q=>q.industry&&p.industry&&q.industry!==p.industry).length
  out.push({key:'comps',mid:c.mid,low:c.low,high:c.high,model:c,...judge('comps',{used:c.used.length,other:rows.length?other/rows.length:0,apart:mids.length>1?Math.max(...mids)/Math.min(...mids):1,loss:c.me.base.pe<=0,mixed:lending()==='mixed'})})
 }else out.push({key:'comps',why:c.rows.length?'No multiple has three usable peers. Add closer ones on the Peers tab.':'There are no peers yet. Add some on the Peers tab.'})
 const s=partsModel()
 if(s?.v.each!=null){
  const v=s.v,sum=f=>v.rows.filter(f).reduce((t,r)=>t+(r.value||0),0)/v.gross
  out.push({key:'parts',mid:v.each,low:s.low,high:s.high,model:s,...judge('parts',{cost:v.cost/s.s.result,top:Math.max(...v.rows.map(r=>r.value||0))/v.gross,count:v.rows.length,vague:sum(r=>!r.mine&&r.way!=='book'&&!sotp.rows[r.key]?.industry&&!/^Matched/.test(r.how)),idle:sum(r=>r.way==='book'&&!r.lends),cap:p.marketCap,odd:v.rows.some(r=>r.odd)})})
 }else out.push({key:'parts',why:data.sum?.why||(s?'Some figures are missing. See the Parts tab.':'Industry multiples are still being downloaded.')})
 return out
}
// What the Excel workbook is built from: the reader's own choices, and the site's results for the workbook to be checked against.
function sheetState(){
 const k=costOfCapital(data.capital,edits,betaPick),b=blend(methods(),mix),d=dcfModel(),r=residualModel(),why=A=>A?Object.fromEntries(Object.entries(A.values).map(([n,v])=>[n,v.why])):{}
 return {symbol,picks:{edits,betaPick,plan,comp,sotp,ri,mix},methods:b.rows.map(x=>({key:x.key,value:x.mid,low:x.low,high:x.high,fit:x.fit,against:x.against,plus:x.plus,why:x.why})),headline:b.value,equity:k.equity,capital:k.capital,beta:k.beta,why:{dcf:why(d.A),residual:why(r?.A)}}
}
// Why one method gives more than another, in terms of what each assumes.
function whyApart(high,low,by,times){
 const h=by[high],l=by[low],pe=m=>times>0?num(m.mid/times,0)+' times':null,scale=pe(h)?' That is '+pe(h)+' this year’s forecast earnings, against '+pe(l)+'.':'',market=k=>k==='comps'||k==='parts',top=[...(by.parts?.model?.v.rows||[])].sort((a,b)=>(b.value||0)-(a.value||0))[0]
 let t
 if(high==='dcf'&&low==='residual'){const m=l.model,never=residual(m.d,{...m.a,lasts:1},m.ke)?.each;t='The DCF lets today’s profits continue for ever and starts from past margins. Residual income starts from '+(m.d.told.length?'analysts’ earnings':'the return on equity')+(never>1.05*m.v.each?' and lets extra profit fade after year '+SPAN+'. If it never faded, residual income would give '+rs(never)+'.':'. That return is close to what owners require, which leaves little extra profit to add.')}
 else if(high==='residual'&&low==='dcf')t='Residual income starts from '+(l.model.d&&h.model.d.told.length?'analysts’ earnings':'the return on equity')+', while the DCF starts from past margins and spending. Heavy investment lowers cash flow today even when profits hold up.'
 else if(high==='comps'&&low==='parts')t='Comparables prices the whole company like its peers. Sum of the parts gives each business its own multiple'+(top?.way==='profit'?', and its largest, '+esc(top.name)+', gets '+num(top.multiple,1)+' times profit before interest and tax':'')+'.'
 else if(high==='parts'&&low==='comps')t='Sum of the parts uses averages of whole industries, dated '+day(h.model.s.dated)+'. Comparables uses the peers chosen, at today’s prices. The averages may include faster-growing companies.'
 else if(market(high))t=(high==='comps'?'Peers’ prices':'Industry multiples')+' include the growth investors expect. '+(low==='dcf'?'The DCF slows growth to '+pct(l.model.a.g)+' within '+l.model.m.years+' years.':'Residual income gives little credit for growth or for profits after year '+SPAN+'.')
 else t='Investors pay less for '+(low==='comps'?'similar companies':'its industries')+' than this company’s own '+(high==='dcf'?'cash flows':'returns')+' support on these assumptions. Check whether the assumptions are too hopeful.'
 return t+scale
}
function summaryView(){
 const price=data.prices?.days.at(-1)[1],head='Valuation summary';if(!price)return '<article>'+title(head,'All methods side by side')+'<div class="pad"><p>There is no share price yet.</p></div></article>'
 const list=methods(),b=blend(list,mix),by=Object.fromEntries(b.rows.map(r=>[r.key,r])),mine=mineNow(),target=data.estimates?.target,told=data.residual?.told?.[0]?.average??(mine.eps?.[0]?.average||mine.trailingEps),book=data.residual?.book||mine.bookValue,able=b.rows.filter(r=>r.able)
 const FIT={good:'Suits it',fair:'Usable',weak:'Weak fit',aside:'For comparison'},TABOF={dcf:'DCF',residual:'Residual income',comps:'Comparables',parts:'Sum of the parts'},agree=b.spread==null?(b.on.length?'One method':'—'):b.spread<=1.3?'Close':b.spread<=1.8?'Partly':'No',list2=l=>l.length<2?l.join(''):l.slice(0,-1).join(', ')+' and '+l.at(-1)
 const main=able.filter(r=>r.fit!=='aside'||r.weight>0),aside=able.filter(r=>r.fit==='aside'&&!(r.weight>0)).map(r=>NAMES[r.key]),under=main.filter(r=>r.mid>price).length,suits=able.filter(r=>r.fit==='good').map(r=>NAMES[r.key]),usable=able.filter(r=>r.fit==='fair').map(r=>NAMES[r.key]),weak=able.filter(r=>r.fit==='weak').map(r=>NAMES[r.key]),mixed=Object.keys(mix).length>0
 const say=[!able.length?'No method gives a value for this company. The reasons are below.':!main.length?'None of the methods that count gives a value for this company. The reasons are below.':b.none?'No method suits this company well, so '+(main.length===1?'the one available is used':'all '+main.length+' count equally')+'. Treat the result as a rough guide.':[!suits.length&&'No method fits this company fully',suits.length&&list2(suits)+(suits.length===1?' suits':' suit')+' this company and '+(suits.length===1?'counts':'count')+' in full',usable.length&&list2(usable)+(usable.length===1?' is':' are')+' usable and '+(usable.length===1?'counts':'count')+' half',weak.length&&list2(weak)+(weak.length===1?' is a weak fit and does':' are weak fits and do')+' not count'].filter(Boolean).join('. ')+'.',
  aside.length>0&&list2(aside)+' is shown for comparison only.',
  mixed&&b.on.length>0&&'You have changed what counts, so the figure follows your choice.',
  main.length>0&&(under===0?'Every'+(aside.length?' other':'')+' method gives less than today’s price.':under===main.length?'Every'+(aside.length?' other':'')+' method gives more than today’s price.':under+' of the'+(aside.length?' other ':' ')+main.length+' methods '+(under===1?'gives':'give')+' more than today’s price.'),
  agree==='No'&&'The methods that count are '+num(b.spread,1)+' times apart, so the average hides a real disagreement. Read why below before using it.'].filter(Boolean).join(' ')
 const bars=[...able.map(r=>({t:NAMES[r.key],s:FIT[r.fit]+(r.weight===1?' · counts in full':r.weight>0?' · counts half':' · not counted'),v:[Math.max(0,r.low??r.mid),r.mid,Math.max(r.high??r.mid,r.mid)],on:r.weight>0})),...(target?.low!=null&&target.high!=null?[{t:'Analysts’ targets',s:'lowest, average, highest',v:[target.low,target.mean,target.high]}]:[]),...(has(mine.fiftyTwoWeekLow,mine.fiftyTwoWeekHigh)?[{t:'Share price, 52 weeks',s:'lowest to highest',v:[mine.fiftyTwoWeekLow,null,mine.fiftyTwoWeekHigh]}]:[])]
 const table=b.rows.map(r=>'<tr class="'+(r.weight>0?'':'off')+'"><td><button data-tab="'+TABOF[r.key]+'">'+NAMES[r.key]+'</button></td>'+(r.able?'<td>'+rs(r.mid)+'</td><td>'+(r.mid>price?'+':'')+pct(r.mid/price-1)+'</td><td>'+(told>0?num(r.mid/told,1):'—')+'</td><td>'+(book>0?num(r.mid/book,1):'—')+'</td><td>'+pickOne('mix:'+r.key,String(r.weight),[['1','In full'],['0.5','Half'],['0','No']],'How much '+NAMES[r.key]+' counts')+'</td><td class="wrap"><b>'+FIT[r.fit]+'.</b> '+(r.against.length?r.against.map(esc).join('. ')+'.':'')+(r.plus.length&&r.fit!=='weak'?' '+r.plus.map(esc).join('. ')+'.':'')+'</td>':'<td>'+(r.mid!=null?'Below zero':'—')+'</td><td></td><td></td><td></td><td></td><td class="wrap"><b>Not possible.</b> '+(r.why?esc(r.why):r.against.map(esc).join('. ')+'.')+'</td>')+'</tr>').join('')
 // What the market must believe, one line for each method that has an answer.
 const beliefs=[],m=by.dcf?.model,q=by.residual?.model,c=by.comps?.model,s=by.parts?.model
 if(by.dcf.able){const shift=impliedShift(m.d,m.a,m.m,m.debt),need=shift==null?null:pace(project(m.d,{...m.a,g1:m.a.g1+shift,g2:m.a.g2+shift,g3:m.a.g3+shift},m.m).rows);beliefs.push(['DCF',need==null?'No growth rate in a sensible range reaches today’s price at a '+pct(m.a.margin)+' margin.':'Sales grow about '+pct(need)+' a year for '+m.m.years+' years. The DCF assumes '+pct(pace(m.v.rows))+(m.A.cagr==null?'':', and the past gave '+pct(m.A.cagr))+'.'])}
 if(by.residual.able){const need=solve(q.d,q.a,q.ke,'roe',-.5,3);beliefs.push(['Residual income',need==null?'No return on equity up to 300% reaches today’s price.':'Return on equity settles at about '+pct(need)+'. The model uses '+pct(q.a.roe)+(q.A.past!=null?', and it earned '+pct(q.A.past)+' in the past':'')+'.'])}
 if(by.comps.able){const w=c.on.find(x=>x.key==='pe1')||c.on.find(x=>x.key==='pe')||c.on[0];beliefs.push(['Comparables','It deserves '+num(w.mine,1)+' times '+(w.key==='ebitda'||w.key==='sales'?w.label.split('/ ')[1]:w.key==='pb'?'book value':'earnings')+', against '+num(w.mid,1)+' for its middle peer.'])}
 if(by.parts.able){const i=impliedMultiple(s.v,price,sotp.discount??0);if(i)beliefs.push(['Sum of the parts',i.multiple==null?(i.below?'The other businesses alone are worth more than today’s price.':'No sensible multiple for '+esc(i.name)+' reaches today’s price.'):esc(i.name)+' is worth '+num(i.multiple,1)+' times its profit before interest and tax, against '+num(i.used,1)+' for its industry.'])}
 const apart=gaps(able)
 return '<article>'+title(head,'Prices of '+day(data.prices.days.at(-1)[0])+' · built from the figures on each tab, including your changes',mixed?'<button data-act="remix">Undo my changes</button>':'')+'<div class="facts">'+[['Value per share',rs(b.value),'main'],['Range',b.low==null?'—':rs(Math.max(0,b.low))+' to '+rs(b.high)],['Price','₹'+num(price)],['Value against price',b.value>0?(b.value>price?'+':'')+pct(b.value/price-1):'—'],['Do they agree?',agree],['Methods counted',b.on.length+' of 4']].map(([x,y,k])=>'<div class="'+(k||'')+'"><small>'+x+'</small><b>'+y+'</b></div>').join('')+'</div>'+
 '<div class="pad" style="padding-top:12px"><p>'+say+'</p></div></article>'+
 (bars.length?'<article>'+title('All methods side by side','Value per share')+'<div class="field">'+spans(bars,price)+spansKey(price)+'</div></article>':'')+
 '<article>'+title('Which methods suit this company?','Judged on its accounts, peers and businesses, never on the share price')+'<div class="scroll"><table class="sum"><thead><tr><th>Method</th><th>Value</th><th>Against<br>price</th><th>Times this<br>year’s earnings</th><th>Times<br>book value</th><th>Counts</th><th>How well it fits</th></tr></thead><tbody>'+table+'</tbody></table></div></article>'+
 (apart.length?'<article>'+title('Why do they differ?','From the lowest value to the highest')+'<div class="scroll"><table class="text"><tbody>'+apart.map(g=>'<tr><td><b>'+NAMES[g.high]+' '+rs(by[g.high].mid)+'</b><br>against '+NAMES[g.low]+' '+rs(by[g.low].mid)+'</td><td>'+whyApart(g.high,g.low,by,told)+'</td></tr>').join('')+'</tbody></table></div></article>':'')+
 (beliefs.length?'<article>'+title('What would make today’s price right?','₹'+num(price)+' · one test from each method, with everything else unchanged')+'<div class="scroll"><table class="text"><tbody>'+beliefs.map(([x,y])=>'<tr><td><b>'+x+'</b></td><td>'+y+'</td></tr>').join('')+'</tbody></table></div></article>':'')+
 '<p style="margin-bottom:14px">The value is an average of the methods that count, and the range runs from the lowest of them to the highest. With one method, the range is its own. A method that suits the company counts in full, a usable one counts half, and a weak one does not count. Residual income counts only for banks and other lenders. This is what the assumptions imply, not a forecast or advice.</p>'
}
const newsLine=(x,extra='')=>'<div class="news"><span class="tone '+x.tone+'"'+(x.words?.length?' title="'+esc(x.words.join(' · '))+'"':'')+'>'+x.tone+'</span><div>'+link(x.url,x.title)+'<small>'+esc(x.source)+' · '+day(x.time.slice(0,10))+extra+(x.words?.length?' · “'+esc(x.words.join('”, “'))+'”':'')+'</small></div></div>'
function newsView(){
 const n=data.news,a=data.announcements,own=n?.company||[],count=t=>own.filter(x=>x.tone===t).length,kinds=[...new Set((a||[]).map(x=>x.kind))].sort()
 const rows=(a||[]).filter(x=>about==='all'||(about==='key'?x.kind!=='Routine':x.kind===about)),papers=(a||[]).filter(x=>x.paper&&x.url)
 return '<article>'+title('In the press',n?own.length+' headline'+(own.length===1?'':'s')+' found among '+num(n.read,0)+' recent ones'+(own.length?' · '+['Positive','Negative','Mixed','Unclear'].filter(count).map(t=>count(t)+' '+t.toLowerCase()).join(', '):''):'Not available')+
 (own.map(x=>newsLine(x,x.title_names?'':' · mentioned in the summary')).join('')||'<div class="pad"><p>'+(n?'No publisher feed named '+esc(data.name)+' recently. Feeds hold only the latest stories, mostly the past week, and smaller companies are rarely covered. The company’s own announcements are below.':'The publisher feeds could not be read.')+'</p></div>')+
 '<div class="pad" style="padding-top:12px"><p>'+(own.length||n?.peers.length||n?.sector.length?'Labels come from word rules on the headline, shown in quotes. They say how a headline sounds, not whether the shares are worth buying. Questions, denials and “may” or “could” are left unclear.':'')+(n?.failed.length?' Not read just now: '+esc(n.failed.join(', '))+'.':'')+'</p></div></article>'+
 (papers.length?'<article>'+title('Call transcripts and presentations',papers.length+' filed in the past year')+'<div class="scroll" style="max-height:300px"><table class="text"><tbody>'+papers.map(x=>'<tr><td>'+link(x.url,x.paper)+'</td><td style="white-space:nowrap">'+day(x.time.slice(0,10))+'</td><td>'+esc(x.text||x.subject)+'</td></tr>').join('')+'</tbody></table></div></article>':'')+
 '<article>'+title('Company announcements',a?rows.length+' of '+a.length+' filed with NSE in the past year':'Not available',a?pickOne('about',about,[['key','Without routine notices'],['all','Everything'],...kinds.map(k=>[k,k])]):'')+(rows.length?'<div class="scroll" style="max-height:520px"><table class="text"><thead><tr><th>Announcement</th><th>Date</th><th>Type</th><th>File</th></tr></thead><tbody>'+rows.map(x=>'<tr><td><b>'+esc(x.subject)+'</b>'+(x.text?'<br>'+esc(x.text):'')+'</td><td style="white-space:nowrap">'+day(x.time.slice(0,10))+'</td><td>'+esc(x.kind)+'</td><td>'+(link(x.url,'PDF')||'—')+'</td></tr>').join('')+'</tbody></table></div>':'<div class="pad"><p>'+(a?'None of this type.':'NSE did not give the announcements.')+'</p></div>')+'</article>'+
 (n?.peers.length?'<article>'+title('Peers in the press',n.peers.length+' headlines')+n.peers.map(x=>newsLine(x,' · '+esc(x.names.join(', ')))).join('')+'</article>':'')+
 (n?.sector.length?'<article>'+title('Sector: '+n.area,'Latest from the Economic Times feed')+n.sector.map(x=>newsLine(x)).join('')+'</article>':'')
}
function priceView(){
 const all=data.prices?.days;if(!all)return '<div class="notice">No price history was collected.</div>'
 const d=all.slice(-range),step=Math.max(1,Math.ceil(d.length/600)),s=d.filter((_,i)=>i%step===0||i===d.length-1),v=s.map(x=>x[2]),hi=Math.max(...v),lo=Math.min(...v),X=i=>10+i*880/(s.length-1||1),Y=x=>16+240*(hi-x)/(hi-lo||1),change=(v.at(-1)/v[0]-1)*100
 return '<article>'+title('Price',day(d[0][0])+' to '+day(d.at(-1)[0])+' · adjusted for splits and dividends · '+(change>0?'+':'')+num(change,1)+'%',pickOne('range',String(range),[['250','1 year'],['1250','5 years'],['2500','10 years'],['99999','All']]))+
 '<div class="pad"><svg viewBox="0 0 960 290" role="img" aria-label="Adjusted closing price">'+[0,1,2,3].map(i=>{const p=lo+(hi-lo)*i/3;return '<path d="M10 '+Y(p)+'H890" stroke="#dbe4ea"/><text x="897" y="'+(Y(p)+4)+'" font-size="12" fill="#5a6b7d">'+num(p,0)+'</text>'}).join('')+
 '<polyline fill="none" stroke="#006c62" stroke-width="2" points="'+v.map((x,i)=>X(i)+','+Y(x)).join(' ')+'"/>'+[0,.33,.66,1].map(f=>{const i=Math.round(f*(s.length-1));return '<text x="'+Math.min(X(i),840)+'" y="282" font-size="12" fill="#5a6b7d">'+month(s[i][0])+'</text>'}).join('')+'</svg></div></article>'+
 (data.prices.events.length?'<article>'+title('Dividends and splits',data.prices.events.length+' events')+'<div class="scroll" style="max-height:340px"><table><thead><tr><th>Date</th><th>Event</th><th>₹ per share, or split ratio</th></tr></thead><tbody>'+data.prices.events.map(e=>'<tr><td>'+day(e[0])+'</td><td>'+esc(e[1])+'</td><td>'+num(e[2])+'</td></tr>').join('')+'</tbody></table></div></article>':'')
}
function ownership(){
 const s=data.shareholding||[]
 return '<article>'+title('Shareholding',s.length+' quarters filed with NSE · % of shares')+(s.length?'<div class="scroll"><table><thead><tr><th>Quarter end</th><th>Promoters</th><th>Public</th><th>Employee trusts</th></tr></thead><tbody>'+s.map(r=>'<tr><td>'+day(r.end)+'</td><td>'+num(r.promoters)+'</td><td>'+num(r.public)+'</td><td>'+num(r.trusts)+'</td></tr>').join('')+'</tbody></table></div>':'<div class="pad"><p>Not available.</p></div>')+'</article>'
}
function filings(){
 const r=data.reports||[],f=data.index||[]
 return '<article>'+title('Annual reports',r.length+' on NSE · full notes, schedules and management discussion')+'<div class="pad tools">'+(r.map(x=>link(x.url,x.year)).join(' · ')||'<p>None listed.</p>')+'</div><div class="pad"><p>The Notes tab shows tables from the newest report. Older reports are linked only.</p></div></article>'+
 '<article>'+title('Results filings',f.length+' listed by NSE')+'<div class="scroll"><table class="text"><thead><tr><th>Period end</th><th>Basis</th><th>Filed</th><th>Data file</th><th>Signed PDF</th></tr></thead><tbody>'+f.map(x=>'<tr><td>'+day(x.end)+'</td><td>'+esc(x.basis)+'</td><td>'+day(x.filed)+'</td><td>'+(link(x.xbrl,'XBRL')||'—')+'</td><td>'+(link(x.pdf,'PDF')||'—')+'</td></tr>').join('')+'</tbody></table></div></article>'
}
const BOLD=/^(total|sub-?total|net (block|carrying)|closing|grand)|carrying (value|amount) as at|^$/i
function notes(){
 const n=data.notes
 if(!n)return '<article>'+title('Notes to the accounts','From the annual report')+'<div class="pad"><p role="status">'+(reading.running||job.running?'<span id="reading">'+esc(reading.text||'Waiting for the statements')+'…</span> Annual reports run to several hundred pages, so this takes longer than the rest.':esc(reading.error||'No notes were read.'))+'</p></div></article>'
 const list=n.notes,now=list.find(x=>x.key===topic)||list[0],div={'₹ crore':1e7,'₹ million':1e6,'₹ lakh':1e5,'₹ thousand':1e3}[n.unit]||1
 const page=p=>link(n.source+'#page='+p,'PDF page '+p)
 const badge=now.confirmed?'<p>✓ '+now.ties.map(t=>'The total of '+num(t.value)+' on PDF page '+t.page+' matches “'+esc(t.label)+'” filed with NSE'+(t.both?', and so does the prior year':'')).join('. ')+'.</p>':'<div class="notice" style="margin:8px 0 0">Not confirmed. '+(now.filed.length?'The filed total of '+now.filed.map(f=>num(f.value)).join(' and ')+' was not found in this note, so it may use a different grouping.':'NSE has no single total for this note.')+' It was found by its heading. Check the page before relying on it.</div>'
 return '<article>'+title(now.title,n.basis+' · year to '+day(n.end)+' · '+n.unit+' · annual report '+n.year,'<select aria-label="Note" data-set="topic">'+list.map(x=>'<option value="'+x.key+'"'+(x===now?' selected':'')+'>'+(x.confirmed?'✓ ':'')+esc(x.title)+'</option>').join('')+'</select>')+'<div class="pad">'+badge+(now.said||[]).map(q=>'<p style="margin-top:8px">“'+esc(q.text)+'” '+page(q.page)+'</p>').join('')+'</div></article>'+
 now.tables.map(t=>{
  const head=[t.title,t.over].filter(Boolean).join(' · ')||t.lead||now.title
  return '<article>'+title(head.length>120?now.title:head,t.lead&&t.lead!==head?t.lead:'As printed',page(t.page))+'<div class="scroll"><table class="note"><thead><tr><th></th>'+t.cols.map(c=>'<th>'+esc(c||'')+'</th>').join('')+'</tr></thead><tbody>'+
  t.rows.map(r=>'<tr class="'+(!r.values?'head':BOLD.test(r.label)?'total':'')+'"><td>'+esc(r.label)+'</td>'+(r.values||t.cols.map(()=>'')).map(v=>'<td'+(/^[(-]\d/.test(v||'')?' class="neg"':'')+'>'+esc(v??'')+'</td>').join('')+'</tr>').join('')+'</tbody></table></div></article>'}).join('')+
 '<p style="margin-bottom:14px">Tables are copied by a program from the PDF. Column headings in dense tables can be misplaced, so open the page to check a figure you will rely on. Blank means nothing is printed there.</p>'
}
const PARTS={market:'Nifty history, RBI rate, rating spreads',estimates:'Analyst forecasts',profile:'Company profile',vendor:'Yahoo statements',prices:'Prices',peers:'Peers',index:'NSE filing list',reports:'Annual report list',shareholding:'Shareholding',announcements:'Company announcements',news:'Headlines',imported:'NSE filings read'}
function checks(){
 const c=data.crosscheck||[],i=data.imported,good=c.filter(x=>x.match).length
 return '<article>'+title('Sources','What was collected and what failed')+'<div class="scroll"><table class="text"><thead><tr><th>Source</th><th>Result</th><th>Time (UTC)</th></tr></thead><tbody>'+Object.entries(PARTS).map(([k,t])=>{const p=data.parts[k];return '<tr class="'+(p?.status==='Loaded'?'':'flag')+'"><td>'+t+'</td><td>'+esc(p?p.status+(p.stale?' Showing the copy saved on '+day((p.good||'').slice(0,10))+'.':''):'Not collected')+(k==='imported'&&i?' · '+(i.listed-i.failed.length)+' of '+i.listed+' '+esc(i.basis)+' files usable':'')+(k==='market'&&data.market?.failed.length?' · Not read just now, so the last good copy is used: '+esc(data.market.failed.join(', ')):'')+'</td><td>'+esc((p?.time||'').slice(0,16).replace('T',' '))+'</td></tr>'}).join('')+(()=>{const n=data.notes,good=n?.notes.filter(x=>x.confirmed).length;return '<tr class="'+(n?'':'flag')+'"><td>Annual report notes</td><td>'+(n?good+' of '+n.notes.length+' notes have a total that matches the NSE filing · '+esc(n.year)+' report':esc(reading.running?reading.text+'…':reading.error||'Not read'))+'</td><td>'+esc((n?.time||'').slice(0,16).replace('T',' '))+'</td></tr>'})()+'</tbody></table></div>'+
 (i?.failed.length?'<div class="pad" style="padding-top:12px"><p><b>Files left out</b></p>'+[...i.failed.reduce((m,f)=>m.set(f.reason,(m.get(f.reason)||0)+1),new Map())].map(([r,n])=>'<p>'+n+' × '+esc(r)+'</p>').join('')+'</div>':'')+'</article>'+
 '<article>'+title('Yahoo against the NSE filing',c.length?good+' of '+c.length+' annual figures agree within 0.5% · ₹ crore':'No overlapping figures to compare')+(c.length?'<div class="scroll"><table><thead><tr><th>Figure</th><th>Year end</th><th>NSE</th><th>Yahoo</th><th>Difference</th></tr></thead><tbody>'+[...c].sort((a,b)=>a.match-b.match).map(x=>'<tr class="'+(x.match?'':'flag')+'"><td>'+esc(x.field)+'</td><td>'+month(x.end)+'</td><td>'+num(x.nse/1e7)+'</td><td>'+num(x.yahoo/1e7)+'</td><td>'+num((x.yahoo-x.nse)/1e7)+'</td></tr>').join('')+'</tbody></table></div>':'')+
 '<div class="pad" style="padding-top:12px"><p>'+(money()!=='INR'?'Yahoo gives this company’s statements in '+esc(money())+', so they are not compared.':'A difference is usually a restatement or a different grouping. For example, Yahoo’s revenue often leaves out excise duty and other operating revenue. The filing is the authority. Neither figure is changed.')+'</p></div></article>'
}
const GHOST='<div class="ghost" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div>'
function render(){
 if(!symbol)return home()
 const old=Object.entries(data?.parts||{}).filter(([,p])=>p.stale)
 const status=job.running?'<div class="notice" role="status">Collecting '+esc(symbol)+'. <span id="progress">'+esc(job.text)+'…</span></div>':job.error||message?'<div class="notice" role="alert">'+esc(job.error||message)+'</div>':data&&averages?.running?'<div class="notice" role="status">First use: getting industry and country averages, which the valuations need. This is done once and can take a few minutes. <span id="progress">'+esc(averages.text)+'…</span></div>':data&&averages?.error?'<div class="notice" role="alert">'+esc(averages.error)+'. DCF, Residual income and Sum of the parts need it, so the valuation is not complete. Choose Refresh data to try again.</div>':old.length?'<div class="notice" role="alert">Could not be fetched just now, so a saved copy is shown: '+old.map(([k,p])=>esc(PARTS[k])+' ('+day((p.good||'').slice(0,10))+')').join(', ')+'.</div>':''
 document.title=(data?.name||symbol)+' · Artha'
 if(!data){$('#body').innerHTML='<div class="top"><h1>'+esc(symbol)+'</h1></div>'+(status||'<div class="notice">Not collected yet.</div>')+(job.running?'<article>'+GHOST+'</article>':'')+(job.running?'':'<button class="primary" data-act="collect">Collect data</button>');return}
 const p=data.profile||{},last=data.prices?.days.at(-1),before=data.prices?.days.at(-2),move=last&&before?(last[1]/before[1]-1)*100:null
 if(tab==='Segments'&&!data.filed?.annual?.segments&&data.filed?.interim?.segments)view='interim'
 $('#body').innerHTML='<div class="top"><div><small>NSE · '+esc(symbol)+' · '+esc(data.isin)+'</small><h1>'+esc(data.name)+'</h1><p>'+esc([p.industry,data.nse_industry&&'NSE: '+data.nse_industry].filter(Boolean).join(' · '))+'</p></div><div>'+(last?'<div class="price">₹'+num(last[1])+' <small class="'+(move<0?'neg':'')+'">'+(move>0?'+':'')+num(move)+'%</small></div><small>Close on '+day(last[0])+'</small>':'')+'</div><div><button data-act="collect"'+(job.running?' disabled':'')+'>Refresh data</button> <button class="primary'+(making?' busy':'')+'" data-act="workbook"'+(making||job.running||averages?.running||!data.capital||!data.prices?' disabled':'')+' title="The whole valuation as an Excel model, with your changes">'+(making?'Making…':'Download Excel')+'</button><br><small>'+(data.collected?'Collected '+day(data.collected.slice(0,10)):'Still collecting')+'</small></div></div>'+status+
 '<nav aria-label="Sections">'+TABS.map(t=>'<button data-tab="'+t+'" class="'+(t===tab?'on':'')+'"'+(t===tab?' aria-current="page"':'')+'>'+(SHORT[t]||t)+'</button>').join('')+'</nav>'+
 (averages?.running&&!job.running&&['Valuation inputs','DCF','Residual income','Comparables','Sum of the parts','Valuation summary'].includes(tab)?'<article><div class="pad" style="padding-top:16px"><p>Waiting for the averages.</p></div>'+GHOST+'</article>':job.running&&!(TABLE[tab]?data.vendor||data.filed?.annual?.income:tab==='Overview'?data.profile:tab==='Data checks'||tab==='Notes'||data[{Peers:'peers',Industry:'peers','Valuation inputs':'imported',DCF:'imported','Residual income':'imported',Comparables:'imported','Sum of the parts':'imported','Valuation summary':'imported',News:'announcements',Prices:'prices',Ownership:'shareholding',Filings:'reports'}[tab]])?'<article><div class="pad" style="padding-top:16px"><p>Still being collected.</p></div>'+GHOST+'</article>':TABLE[tab]?statements():{Overview:overview,Notes:notes,Peers:peers,Industry:industryView,'Valuation inputs':inputsView,DCF:dcfView,'Residual income':residualView,Comparables:compsView,'Sum of the parts':partsView,'Valuation summary':summaryView,News:newsView,Prices:priceView,Ownership:ownership,Filings:filings,'Data checks':checks}[tab]())
 if((tab==='Industry'||tab==='Comparables')&&!sector&&!(job.running&&!data.peers)){sector={running:true};loadSector()}
 const on=$('nav .on'),nav=on?.parentElement;if(nav)nav.scrollLeft=on.offsetLeft-nav.offsetLeft-20
}
function home(){
 document.title='Company search · Artha'
 $('#body').innerHTML='<div class="top"><div><h1>Search any NSE company</h1><p>Type a ticker or a name above. The page then collects its statements, filings, prices, ownership, peers and news live, and compares it with its industry.</p></div></div>'
 $('#find').focus()
}
async function read(){
 const r=await fetch('/company/data?symbol='+encodeURIComponent(symbol)),d=await r.json().catch(()=>({}))
 if(!r.ok)throw Error(d.error||'Could not read stored data.')
 data=d.data;job=d.job;reading=d.reading||{};averages=d.averages??null
}
async function send(path,body){
 const r=await fetch(path,{method:'POST',headers:{'X-Artha':'1'},body:JSON.stringify(body)}),d=await r.json().catch(()=>({}))
 if(!r.ok)throw Error(d.error||'The request failed. Try again.')
}
const typing=()=>document.activeElement?.matches('#addpeer,[data-edit],[data-plan],[data-times],[data-part],[data-res]')
async function follow(){
 const mine=symbol
 let have=-1
 while((job.running||reading.running||averages?.running)&&mine===symbol){
  await new Promise(r=>setTimeout(r,900))
  const next=await fetch('/company/data?symbol='+encodeURIComponent(mine)+'&status=1').then(r=>r.json()).catch(()=>job)
  if(!job.running){
   const late=averages?.running,was=reading.running;reading=next.reading||reading;averages='averages' in next?next.averages:averages
   if(late&&!averages?.running){sector=null;await read();if(!typing())render();continue}
   const w=$('#progress');if(w&&averages?.text)w.textContent=averages.text+'…'
   if(!was&&!reading.running)continue
   const p=$('#reading');if(p&&reading.running)p.textContent=reading.text+'…'
   if(!reading.running){await read();if(!typing())render()}
  }else if(next.running){
   job=next
   if(next.have!==have&&next.have>1){have=next.have;if(!typing()){await read();render()}}
   const p=$('#progress');if(p)p.textContent=next.text+'…'
  }
  else{await read();render()}
 }
}
async function collect(again){
 message=''
 try{await send('/company/collect',{symbol,again:!!again});data=null;sector=null;job={running:true,text:'Starting'};render();await follow()}catch(e){message=e.message;job={};render()}
}
// The whole valuation as an Excel workbook, built by the server from the same stored data.
async function workbook(){
 if(making)return
 making=true;message='';render()
 try{
  const r=await fetch('/company/workbook',{method:'POST',headers:{'X-Artha':'1'},body:JSON.stringify(sheetState())})
  if(!r.ok)throw Error((await r.json().catch(()=>({}))).error||'The Excel file could not be made. Try again.')
  const a=document.createElement('a');a.href=URL.createObjectURL(await r.blob());a.download=/filename="([^"]+)"/.exec(r.headers.get('Content-Disposition')||'')?.[1]||'Artha_'+symbol+'.xlsx'
  document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),60000)
 }catch(e){message=e.message}
 making=false;render()
}
async function open_(){
 symbol=(new URLSearchParams(location.search).get('symbol')||'').toUpperCase()
 if(!symbol)return home()
 try{const s=JSON.parse(localStorage.getItem('artha:'+symbol)||'{}');edits=s.edits||{};betaPick=s.betaPick||'';plan=s.plan||{};comp=s.comp||comp;sotp=s.sotp?.rows?s.sotp:sotp;ri=s.ri||{};mix=s.mix||{}}catch{}
 await collect()
 if(job.running||averages?.running)follow()
}
async function changePeers(peer,add){
 message=''
 try{if(!peer)throw Error('Type a ticker first.');await send('/company/peers',{symbol,peer,add});await read()}catch(e){message=e.message}
 render()
}
// The reader's own figures stay in this browser, one set for each company.
function partsChange(t){
 const put=(k,x)=>{const r={...sotp.rows[k],...x};for(const n in r)if(r[n]===undefined)delete r[n];if(Object.keys(r).length)sotp.rows[k]=r;else delete sotp.rows[k]},raw=t.value?.trim(),n=raw===''||!Number.isFinite(+raw)?undefined:+raw,[what,k]=(t.dataset.set||'').split(/:(.*)/s)
 // A new way or industry brings its own multiple, so a typed one is dropped.
 if(what==='mix')mix[k]=+t.value;else if(what==='way')put(k,{way:t.value,multiple:undefined});else if(what==='like')put(k,{industry:t.value,multiple:undefined});else if(what==='place'){if(t.value==='India')delete sotp.place;else sotp.place=t.value}else if(what==='basis'){if(t.value==='half')sotp.basis='half';else delete sotp.basis}
 else if(t.dataset.times!=null)put(t.dataset.times,{multiple:n>=0?n:undefined});else if(t.dataset.res){const m=RESIDUAL.find(r=>r[0]===t.dataset.res)[2];if(n===undefined)delete ri[t.dataset.res];else ri[t.dataset.res]=n/m}
 else if(t.dataset.part==='extra'){if(n===undefined)delete sotp.extra;else sotp.extra=n*1e7}else if(t.dataset.part==='discount'){if(n>0&&n<100)sotp.discount=n/100;else delete sotp.discount}else return false
 const spot=t.dataset.set?'[data-set="'+CSS.escape(t.dataset.set)+'"]':t.dataset.res?'[data-res="'+t.dataset.res+'"]':t.dataset.times!=null?'[data-times="'+CSS.escape(t.dataset.times)+'"]':'[data-part="'+t.dataset.part+'"]';keep();render();document.querySelector(spot)?.focus();return true
}
function keep(){try{const s={edits,betaPick,plan,comp,sotp,ri,mix};[edits,plan,comp.peers,comp.ways,sotp.rows,ri,mix].some(x=>Object.keys(x).length)||betaPick||Object.keys(sotp).length>1?localStorage.setItem('artha:'+symbol,JSON.stringify(s)):localStorage.removeItem('artha:'+symbol)}catch{}}
document.addEventListener('click',e=>{
 const b=e.target.closest('button');if(!b){$('#hits').innerHTML='';return}
 if(b.dataset.tab){tab=b.dataset.tab;message='';render()}
 else if(b.dataset.go)location.href='/company?symbol='+encodeURIComponent(b.dataset.go)
 else if(b.dataset.act==='collect')collect(true)
 else if(b.dataset.act==='workbook')workbook()
 else if(b.dataset.act==='reset'){edits={};betaPick='';keep();render()}
 else if(b.dataset.act==='replan'){plan={};keep();render()}
 else if(b.dataset.act==='recomp'){comp={peers:{},ways:{}};keep();render()}
 else if(b.dataset.act==='remix'){mix={};keep();render()}
 else if(b.dataset.act==='reresidual'){ri={};keep();render()}
 else if(b.dataset.act==='reparts'){sotp={rows:{}};keep();render()}
 else if(b.dataset.beta){delete edits.beta;betaPick=b.dataset.beta;keep();render()}
 else if(b.dataset.act==='add'){const v=$('#addpeer').value.trim();b.disabled=true;changePeers(v,true)}
 else if(b.dataset.act==='drop'){b.disabled=true;changePeers(b.dataset.peer,false)}
})
document.addEventListener('change',e=>{if(partsChange(e.target))return;for(const k of ['peers','ways']){const x=e.target.dataset[k==='peers'?'usepeer':'useway'];if(x){comp[k][x]=e.target.checked;keep();render();document.querySelector('[data-use'+(k==='peers'?'peer':'way')+'="'+CSS.escape(x)+'"]')?.focus();return}}const f=e.target.dataset.edit;if(f){const v=e.target.value.trim();if(v===''||!Number.isFinite(+v))delete edits[f];else edits[f]=f==='beta'?+v:+v/100;keep();render();return}const q=e.target.dataset.plan;if(q){const v=e.target.value.trim();if(v===''||!Number.isFinite(+v))delete plan[q];else plan[q]=+v/100;keep();render();return}const k=e.target.dataset.set,v=e.target.value;if(!k)return;if(k==='horizon'){if(+v===YEARS)delete plan.years;else plan.years=+v;keep();render();document.querySelector('[data-set="horizon"]')?.focus();return}if(k==='view')view=v;if(k==='source')source=v;if(k==='unit')unit=v;if(k==='topic')topic=v;if(k==='range')range=+v;if(k==='about')about=v;if(k==='area'){area=v;loadSector();return}render()})
const show=()=>{$('#hits').innerHTML=hits.map((c,i)=>'<button data-go="'+esc(c.symbol)+'" class="'+(i===at?'at':'')+'"><b>'+esc(c.symbol)+'</b> '+esc(c.name)+(c.industry?' <small>· '+esc(c.industry)+'</small>':'')+'</button>').join('');$('#find').setAttribute('aria-expanded',hits.length>0)}
$('#find').addEventListener('input',async e=>{
 const q=e.target.value.trim(),turn=++asked;at=-1
 const r=q?await fetch('/company/search?q='+encodeURIComponent(q)).then(r=>r.json()).catch(()=>({error:'Search is unavailable.'})):[]
 if(turn!==asked)return
 hits=Array.isArray(r)?r:[];show()
 if(q&&!hits.length)$('#hits').innerHTML='<p style="padding:10px 14px">'+esc(r.error||'No NSE company matches. It may have been renamed.')+'</p>'
})
$('#find').addEventListener('keydown',e=>{
 if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();at=Math.max(-1,Math.min(hits.length-1,at+(e.key==='ArrowDown'?1:-1)));show()}
 if(e.key==='Escape'){hits=[];show()}
 if(e.key==='Enter'){const c=hits[Math.max(0,at)];if(c)location.href='/company?symbol='+encodeURIComponent(c.symbol)}
})
open_()
