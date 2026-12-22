// Local, English-language event triage. No investment recommendation or model update.
const rules=[
 ['Revenue',1,/\b(?:sales|revenue|revenues|bookings|orders)\s+(?:rose|increased|grew|climbed|accelerated|jumped|surged|up|grows|rise|rises|growth)\b/],
 ['Revenue',-1,/\b(?:sales|revenue|revenues|bookings|orders)\s+(?:fell|declined|shrank|dropped|slowed|down|falls|declines|decline|drop)\b/],
 ['Demand',1,/\b(?:won|wins|secured|secures|signed|signs|awarded)\b.{0,48}?\b(?:contracts?|deals?|orders?|agreement)\b/],
 ['Demand',-1,/\b(?:loses|lost|cancelled|canceled|terminates|terminated)\b.{0,32}?\b(?:customer|client|contract|deal|order)\b|\b(?:deal|contract|order)\s+(?:terminated|cancelled|canceled)\b/],
 ['Profitability',1,/\b(?:profits?|pat|earnings|ebit|eps|margins?)\s+(?:rose|grew|up|expanded|improved|increased|beat|rises|rises by|jumped)\b/],
 ['Profitability',-1,/\b(?:profits?|pat|earnings|ebit|eps|margins?)\s+(?:fell|declined|down|contracted|decreased|missed|dropped|falls|slipped|slid)\b|\bmargin pressure\b/],
 ['Funding risk',-1,/\b(?:negative (?:rating )?watch|watch with negative implications|credit downgrade|rating downgrade|debt (?:rose|increased)|downgraded (?:its |the )?credit rating)\b/],
 ['Funding risk',1,/\b(?:rating upgrade|debt (?:fell|declined)|repaid (?:its )?debt|positive (?:rating )?watch)\b/],
 ['Outlook',1,/\b(?:raised|raises|increases|lifted)\s+(?:(?:its|revenue|earnings|fy\d+|sales)\s+){0,3}(?:guidance|outlook|forecast)\b/],
 ['Outlook',-1,/\b(?:cut|cuts|lowered|lowers|reduced|withdraws)\s+(?:(?:its|revenue|earnings|fy\d+|sales)\s+){0,3}(?:guidance|outlook|forecast)\b/],
 ['Cash generation',1,/\bcash flow\s+(?:rose|grew|increased|improved)\b/],
 ['Cash generation',-1,/\bcash flow\s+(?:fell|declined|dropped|decreased)\b/]
]
function evaluateNews(text){
 const hits=[],ignored=[]
 for(const clause of text.toLowerCase().split(/(?:[;!?\n]|\.(?=\s|$)|\b(?:but|while|however|whereas)\b)/)){
   for(const [driver,sign,rule] of rules){
     const match=clause.match(rule)
     if(!match)continue
     const context=clause.slice(Math.max(0,match.index-55),match.index+match[0].length)
     if(/\b(?:not|no|may|could|might|would|denies|rumou?red|expected|potential|if|neither|without|slower|weak|negative growth|slowing)\b|n['’]t\b/.test(context)||/\bgrowth\s+(?:fell|slowed|eased|declined|decelerated)/.test(clause)){
       ignored.push(match[0]);continue
     }
     if(!hits.some(x=>x.driver===driver&&x.sign===sign))hits.push({driver,sign,phrase:match[0]})
   }
 }
 const up=hits.some(x=>x.sign>0),down=hits.some(x=>x.sign<0)
 return {label:up&&down?'Mixed':up?'Positive':down?'Negative':'Unclear',hits,ignored}
}
const ir='https://www.persistent.com/media/press-releases/'
const stories=[
 ['1 Dec 2026','Persistent Systems','Engineering program with Microsoft Foundry','Persistent launched an engineering program to help clients deploy AI using Azure.','Look for paid deployments, utilization and incremental costs before forecasting additional sales.',ir+'persistent-launches-fde-program-integrated-with-microsoft-foundry/'],
 ['22 Oct 2026','ICRA','Credit review remains open','ICRA reaffirmed AA+ and kept the long-term rating on watch with negative implications.','Monitor refinancing terms and debt service. A watch does not establish that borrowing costs have already risen.','https://www.icra.in/Rating/ShowRationalReportFilePdfViewer/146426#page=1'],
 ['15 Oct 2026','Persistent Systems','Q2 FY27 results show diverging profit measures','INR revenue grew 30.3% year on year and operating PAT rose 5.0%, while reported PAT fell 25.4%.','Reconcile operating and reported earnings before choosing a sustainable margin. Check whether growth translates to cash.',ir+'q2-fy27-results/'],
 ['2 Aug 2026','Persistent Systems','Large multi-year client agreement','Persistent signed a strategic services agreement worth over US$650 million across 6.5 years.','Follow the delivery schedule, contract margins and customer concentration. Contract value is not first-year revenue.',ir+'q1-fy27-results/']
]
const amfiUrl='https://portal.amfiindia.com/spages/AverageMarketCapitalization30Jun2026.pdf'
const vintage='2026-06-30'
const reportingDate='2026-09-30'
const encora='https://news.coforge.com/newsroom/press-release/coforge-announces-the-successful-closure-of-the-encora-acquisition'
// Manually reviewed AMFI rows. Market caps are six-month averages in INR crore.
const membership=[
 ['INE262H01021','Persistent Systems',129,83249.34,'IT services'],
 ['INE591G01025','Coforge',200,47791.08,'IT services'],
 ['INE356A01018','Mphasis',206,45444.65,'IT services'],
 ['INE010V01017','LTTS',231,37673.28,'Engineering R&D'],
 ['INE467B01029','TCS',6,934781.75,'IT services'],
 ['INE009A01021','Infosys',9,536257.83,'IT services']
].map(([isin,name,rank,cap,business])=>({isin,name,rank,cap,business,vintage}))
const results=[
 ['INE262H01021',4663.9,30.3,15,ir+'q2-fy27-results/'],
 ['INE591G01025',6170.8,53.6,16,'https://news.coforge.com/newsroom/press-release/coforge-delivers-an-outstanding-performance-revenue-growth-536-yoy-raises-ebit-margin-guidance-for-the-year'],
 ['INE356A01018',4581,17.4,14.8,'https://www.mphasis.com/content/dam/mphasis-com/global/en/news/news_articles/coverage-report-mphasis-q2fy27-earning.pdf#page=3'],
 ['INE010V01017',3040.4,12.1,16.3,'https://www.ltts.com/press-release/Q2FY27-results']
].map(([isin,revenue,growth,margin,url])=>({isin,revenue,growth,margin,url,period:reportingDate}))
function capClass(rank){
 if(!Number.isInteger(rank)||rank<1)return null
 return rank<=100?'Large-cap':rank<=250?'Mid-cap':'Small-cap'
}
function cohort(anchor,universe,includeEngineering=false){
 const bucket=capClass(anchor?.rank)
 if(!bucket||!anchor.vintage||!anchor.business||!anchor.isin)return []
 return universe.filter(p=>p.isin&&p.isin!==anchor.isin&&p.vintage===anchor.vintage&&
    capClass(p.rank)===bucket&&(p.business===anchor.business||
       (includeEngineering&&anchor.business==='IT services'&&p.business==='Engineering R&D')))
}
function joinResults(group,observations,period){
 return group.flatMap(p=>{
   const matches=observations.filter(x=>x.isin===p.isin&&x.period===period)
   return matches.length===1?[{...p,...matches[0]}]:[]
 })
}
function median(xs){
 const v=xs.filter(Number.isFinite).sort((a,b)=>a-b)
 return v.length?(v[Math.floor((v.length-1)/2)]+v[Math.floor(v.length/2)])/2:null
}
let expandedPeers=false
function peerTable(detail=false){
 const anchor=membership[0],extra=detail&&expandedPeers
 const group=joinResults([anchor,...cohort(anchor,membership,extra)],results,reportingDate)
 const fields=['revenue','growth','margin'],units=['','%','%']
 const display=(n,i)=>Number.isFinite(n)?fmt(n,2)+units[i]:'—'
 const best=fields.map(k=>Math.max(...group.map(p=>p[k]).filter(Number.isFinite)))
 const med=fields.map(k=>median(group.filter(p=>p.isin!==anchor.isin).map(p=>p[k])))
 const leaders=fields.map((k,i)=>group.filter(p=>p[k]===best[i]).map(p=>p.name).join(' & '))
 const control=detail?'<label><input type="checkbox" '+(extra?'checked':'')+' onchange="expandedPeers=this.checked;render()"> Include LTTS · engineering R&D</label>':'<a href="#peers">Peer selection ↗</a>'
 return '<article>'+heading('Mid-cap IT services'+(extra?' & engineering':''),'Q2 FY27 · 30 Sep 2026 · reported INR · '+(group.length-1)+' peers',control)+
 '<div class="scroll"><table><thead><tr><th>Company</th><th>AMFI rank</th><th>Revenue · ₹ crore</th><th>Growth · YoY</th><th>EBIT margin</th></tr></thead><tbody>'+
 group.map(p=>'<tr><td>'+link(p.url,p.name)+'</td><td>'+p.rank+'</td>'+fields.map((k,i)=>'<td class="'+(best[i]===p[k]?'leader':'')+'">'+display(p[k],i)+'</td>').join('')+'</tr>').join('')+
 '<tr class="median"><td>Peer median</td><td>—</td>'+med.map((n,i)=>'<td>'+display(n,i)+'</td>').join('')+'</tr></tbody></table></div>'+
 '<div class="pad"><p>Highest in this sample · Revenue <b>'+leaders[0]+'</b> · Growth <b>'+leaders[1]+'</b> · Margin <b>'+leaders[2]+'</b></p>'+
 '<p>Coforge consolidated '+link(encora,'Encora')+' from May 2026. Its reported growth includes the acquisition. Peer medians exclude Persistent.</p></div></article>'+
 (detail?'<article>'+heading('How we select peers','AMFI · six-month average full market capitalisation · January–June 2026',link(amfiUrl,'Official list'))+
 '<div class="pad"><p>Large-cap ranks 1–100 · Mid-cap 101–250 · Small-cap 251 onward. Every peer must match the subject’s category and classification date. Missing ranks are excluded.</p><p>We selected IT services businesses manually. LTTS has a different engineering mix and is optional. Its cap category still has to match. This is a selected sample, not an industry-wide ranking.</p><p>Quarter-end dates and currencies match. EBIT definitions can differ. Mphasis figures are rounded from company-hosted press coverage. Select a company above for its source.</p></div>'+
 table({cols:['Company','AMFI class','Average cap · ₹ crore','Business'],rows:group.map(p=>[p.name,capClass(p.rank),p.cap,p.business])})+'</article>':'')
}
const nyu='https://pages.stern.nyu.edu/~adamodar/'
const libraryLinks=[
 ['Reinvestment','Capex, depreciation and reinvestment','capexIndia.xls','Compare capital intensity. Check whether acquired assets are included.'],
 ['Reinvestment','Working capital','wcdataIndia.xls','Compare operating working capital relative to sales after excluding financing items.'],
 ['Reinvestment','R&D','R%26DIndia.xls','Review expensed research before making any capitalization adjustment.'],
 ['Reinvestment','Goodwill','goodwillIndia.xls','Separate acquisition-driven expansion from organic investment.'],
 ['Returns','Operating and net margins','marginIndia.xls','Check how far historic margins differ from the broader industry.'],
 ['Returns','Return on equity','roeIndia.xls','Separate operating performance from leverage when comparing ROE.'],
 ['Returns','Economic value added','EVAIndia.xls','Check return on invested capital against the cost of capital.'],
 ['Returns','Employee measures','EmployeeIndia.xls','Test revenue per employee using comparable headcount conventions.'],
 ['Risk','Industry betas','betaIndia.xls','Review unlevered beta before applying target leverage.'],
 ['Risk','Costs of capital','waccIndia.xls','Check currency and nominal basis before comparing to INR WACC.'],
 ['Risk','Tax rates','taxrateIndia.xls','Compare effective tax rates and investigate one-off items.'],
 ['Risk','Debt and leases','debtdetailsIndia.xls','Separate leases from borrowings consistently across peers.'],
 ['Risk','Country premiums · July 2026','ctrypremJuly26.xlsx','Check India country risk assumptions for overlap with the equity premium.']
]
function drivers(income,cash){
 const amount=(t,label,date)=>t.rows.find(r=>r[0]===label)?.[t.cols.indexOf(date)]
 const specs=[['Net margin',income,'Net profit'],['Operating cash / sales',cash,'Operations'],['Capex / sales',cash,'Capex outflow'],['D&A / sales',income,'Depreciation & amortisation']]
 return specs.map(([name,t,key])=>[name,...income.cols.slice(1).map(date=>{
   const sales=amount(income,'Revenue from operations',date),v=amount(t,key,date)
   return Number.isFinite(sales)&&sales>0&&Number.isFinite(v)?v/sales*100:null
 })])
}
function benchmarkView(){
 const rows=drivers(T.income,T.cash).map(([name,...xs])=>[name,...[median(xs),...xs].map(v=>v==null?'—':fmt(v,2)+'%')])
 return '<article>'+heading('Persistent · historical benchmarks','Six consolidated fiscal years · median of available annual ratios','<a href="#financials">Financials ↗</a>')+
 table({cols:['Measure','Median',...T.income.cols.slice(1)],rows})+'<div class="pad"><p>Each numerator is divided by revenue from operations for the same fiscal year. Capex is a positive outflow. FY2024 uses the original filing. <a href="#data-checks">Review conflicting figures ↗</a></p></div></article>'+
 '<article>'+heading('India benchmark directory','NYU Stern · January 2026 annual update · links only',link(nyu+'New_Home_Page/datacurrent.html','Current directory'))+
 '<div class="pad"><p>These industry datasets cover a broader population than the AMFI peer group. Workbook contents, dates and sector coverage need verification before importing any values.</p></div>'+
 '<div class="scroll"><table class="research"><thead><tr><th>Topic</th><th>Workbook</th><th>Application</th></tr></thead><tbody>'+libraryLinks.map(([topic,name,file,note])=>'<tr><td>'+topic+'</td><td>'+link(nyu+'pc/datasets/'+file,name)+'</td><td>'+note+'</td></tr>').join('')+'</tbody></table></div></article>'+
 '<article>'+heading('Model design references','Read and validate before implementation')+'<div class="pad"><p>'+link('https://exinfm.com/free_spreadsheets.html','ExInfM')+' · Compare independent implementations against items 10–11 for FCFF, 19 for WACC, 45 for comparables and 65–66 for sensitivity.</p><p>'+link(nyu+'New_Home_Page/classlist.htm','Damodaran courses')+' · Use '+link(nyu+'New_Home_Page/corpfin.html','Corporate Finance')+' for reinvestment and capital structure. Use '+link(nyu+'New_Home_Page/equity.html','Valuation')+' for cash flows, relative pricing and terminal assumptions.</p></div></article>'
}

function resultHtml(text){
 const r=evaluateNews(text)
 return '<div class="signals"><b class="signal '+r.label+'">'+r.label+'</b>'+r.hits.map(x=>'<span>'+ (x.sign>0?'＋':'−')+' '+esc(x.driver)+' · “'+esc(x.phrase)+'”</span>').join('')+'</div>'+
 (r.ignored.length?'<p>Some statements were uncertain or qualified and need review.</p>':'')+
 (!r.hits.length?'<p>No clear directional evidence matched the rules.</p>':'')
}
function newsView(){
 return '<div class="toolbar"><div><h2>Company news</h2><p>Four selected events · English summaries · labels reflect the text shown</p></div><select aria-label="News signal" onchange="filterNews(this.value)">'+['All signals','Positive','Negative','Mixed','Unclear'].map(v=>'<option>'+v+'</option>').join('')+'</select></div>'+
 grid(stories.map(([date,source,title,fact,watch,url])=>'<article data-signal="'+evaluateNews(fact).label+'">'+heading(title,date,link(url,source))+'<div class="story"><div>'+esc(fact)+'</div>'+resultHtml(fact)+'<p><b>Valuation question</b> · '+esc(watch)+'</p></div></article>').join(''),
 '<article class="pad"><h2>Evaluate a news item</h2><p>Paste a headline or short excerpt about Persistent Systems. Text stays in this browser tab.</p><textarea id="excerpt" maxlength="4000" aria-label="News excerpt" placeholder="Paste an English excerpt…"></textarea><button class="primary" onclick="checkExcerpt()">Evaluate</button><div role="status" id="assessment"></div></article>'+
 '<article class="pad"><h3>How to interpret the label</h3><p>Rules look for changes in demand, revenue, earnings, guidance, cash generation and funding risk. Opposing signals produce a mixed label. Unclear means the evidence is insufficient.</p><p>The rules can miss negation, attribution and context. Check the source and confirm which company the text describes. No label changes a forecast, discount rate or fair value.</p></article>',true)
}
function filterNews(value){document.querySelectorAll('[data-signal]').forEach(el=>el.hidden=value!=='All signals'&&el.dataset.signal!==value)}
function checkExcerpt(){
 const text=$('#excerpt').value.trim()
 $('#assessment').innerHTML=text?resultHtml(text):'<p>Enter some news text first.</p>'
}

