// NSE filing view. Reads stored facts from /nse. Contacts NSE only when the user imports a link.
let nseData=null,nseState='idle',nseTab='history',nseZeros=false,nseUnit='crore',nseMessage='',nseAll=false
const nsePast=()=>nseTab==='history'||nseTab==='quarters'
const nseUnits={filed:['As filed',0],crore:['₹ crore',1e7],million:['₹ million',1e6]}
const nseDate=s=>new Date(s+'T00:00:00').toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'})
async function nseLoad(id){
 nseState='loading'
 try{const r=await fetch('/nse'+(id?'?doc='+id:''));if(!r.ok)throw Error();nseData=await r.json();nseState='ready'}
 catch{nseState='error'}
 if(nseData?.statements&&!nsePast()&&!nseData.statements[nseTab])nseTab='income'
 render()
}
function nseCell(row,i){
 if(row.role==='heading')return ''
 const v=row.values[i]
 if(v==null)return '—'
 return row.unit.startsWith('INR ')&&nseUnit!=='filed'?fmt(v/nseUnits[nseUnit][1],3):esc(row.shown[i])
}
// Hide nil lines, then hide headings left with nothing under them.
function nseRows(rows){
 if(nseZeros)return rows
 const kept=rows.map(r=>r.role!=='heading'&&r.values.some(v=>v))
 for(let i=rows.length-1;i>=0;i--)if(rows[i].role==='heading')
  for(let j=i+1;j<rows.length&&rows[j].level>rows[i].level;j++)if(kept[j]){kept[i]=true;break}
 return rows.filter((r,i)=>kept[i])
}
function nseImport(){
 return '<article>'+heading('Import a filing','Ind AS results from nsearchives.nseindia.com · XBRL preferred')+'<div class="pad"><div class="nseform"><input id="nseurl" type="url" aria-label="NSE filing link" placeholder="https://nsearchives.nseindia.com/corporate/xbrl/…xml"><button class="primary" onclick="nseSend(\'/nse/fetch\',$(\'#nseurl\').value.trim())">Import link</button><label class="filebtn">Choose saved file<input id="nsefile" type="file" accept=".xml,.html,.htm" onchange="this.files[0]&&nseSend(\'/nse/import\',this.files[0])"></label></div><p>Copy the XBRL link from '+link('https://www.nseindia.com/companies-listing/corporate-integrated-filing?symbol=PERSISTENT','filings since March 2025')+' or '+link('https://www.nseindia.com/companies-listing/corporate-filings-financial-results?symbol=PERSISTENT','older results')+'. For a new company, import a recent filing first. If NSE does not respond, save the file from your browser and choose it here. Repeat imports are ignored.</p><p role="status" id="nsestatus">'+esc(nseMessage)+'</p></div></article>'
}
async function nseSend(path,body){
 if(!body){$('#nsestatus').textContent='Paste a filing link first.';return}
 document.querySelectorAll('.nseform button,.nseform input').forEach(e=>e.disabled=true)
 $('#nsestatus').textContent='Importing…'
 try{
  const r=await fetch(path,{method:'POST',headers:{'X-Artha':'1'},body}),d=await r.json().catch(()=>({}))
  if(!r.ok)throw Error(d.error||'Import unavailable. Another refresh may be running.')
  nseMessage=(d.new?'Imported':'Already imported')+(d.status==='failed'?'. It failed validation, so the previous filing stays current.':'. All blocking checks passed.')
  if(nsePast())nseTab='income'
  await nseLoad(d.id)
 }catch(e){nseMessage='Not imported: '+e.message;render()}
}
function nseChecks(){
 const c=nseData.current,bad=c.checks.filter(x=>x.result!=='pass'),rec=nseData.reconcile
 const good=rec.filter(x=>x.result==='Match').length,cr=v=>v==null?'—':fmt(v/1e7,3)
 return grid('<article>'+heading('Validation',c.checks.length-bad.length+' of '+c.checks.length+' arithmetic checks passed')+
  '<div class="pad">'+(bad.length?'<p><b>Not passed</b></p>'+bad.map(x=>'<p>'+esc(x.name)+' · '+esc(x.period)+' · '+(x.result==='missing'?'missing line':'difference ₹'+fmt(x.difference,2)+(c.rounding==='actuals'?'':' '+esc(c.rounding)))+(x.blocking?' · blocking':'')+'</p>').join(''):'')+
  (c.issues.length?'<p><b>Needs your review</b></p>'+c.issues.map(x=>'<p>'+esc(x)+'</p>').join(''):'<p>No items need review.</p>')+'</div>'+
  table({cols:['Statement','Lines','Non-zero','Mapped','Unmapped'],rows:Object.entries(c.coverage).map(([k,v])=>[nseData.statements[k].title,v.lines,v.nonzero,v.mapped,v.unmapped])})+'</article>',
  rec.length?'<article>'+heading('Compared with the signed PDF',good+' of '+rec.length+' match · ₹ crore')+'<div class="scroll"><table><thead><tr><th>Field</th><th>NSE</th><th>PDF</th><th>Result</th></tr></thead><tbody>'+
  rec.map(r=>'<tr class="'+(r.result==='Match'?'':'flag')+'"><td>'+esc(r.field)+'</td><td>'+cr(r.nse)+'</td><td>'+cr(r.pdf)+'</td><td>'+esc(r.result)+'</td></tr>'+(r.why?'<tr class="flag"><td colspan="4" style="white-space:normal;max-width:none;text-align:left"><small>'+esc(r.field)+': '+esc(r.why)+'</small></td></tr>':'')).join('')+'</tbody></table></div></article>':
  '<article class="pad"><p>No transcribed PDF figures exist for this period.</p></article>')
}
const nseYear=s=>(s.slice(5,7)==='03'?'FY':'Year to '+s.slice(5,7)+'/')+s.slice(0,4)
function nseHistory(){
 const h=nseData.history,c=nseData.current,div=nseUnit==='filed'?1:nseUnits[nseUnit][1],unitName=nseUnit==='filed'?'₹':nseUnits[nseUnit][0]
 if(!h.years.length)return '<div class="notice">No full-year filing has been imported for this company.</div>'
 const cautions=h.years.flatMap(y=>Object.entries(y.caution).map(([k,v])=>[k,y.end,v]))
 const name=k=>h.sections.flatMap(s=>s.rows).find(r=>r.concept===k)?.label||k
 const cell=(r,y)=>{const v=y.values[r.concept],pdf=y.pdf[r.concept],warn=y.caution[r.concept],plain=['eps_basic','face_value'].includes(r.concept)
  const tip=pdf!=null?'Signed PDF: '+fmt(pdf/div,3)+' '+unitName:warn||''
  const show=x=>Number(x).toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2})
  return '<td'+(tip?' class="nseflag" title="'+esc(tip)+'"':'')+'>'+(v==null?'—':show(plain?v:v/div))+(pdf!=null?' *':'')+(warn?' †':'')+'</td>'}
 const groups={}
 cautions.forEach(([k,end,v])=>{const key=name(k)+'|'+v;(groups[key]??=[]).push(nseYear(end))})
 return '<article>'+heading(c.company+' · Year by year',c.basis+' · '+unitName+' · as first filed, not restated · select a year to open its filing')+
 '<div class="scroll"><table class="nse years"><thead><tr><th>Line item</th>'+h.years.map(y=>'<th><button class="nseyear" onclick="nseTab=\'income\';nseLoad('+y.doc+')">'+nseYear(y.end)+'</button></th>').join('')+'</tr></thead><tbody>'+
 h.sections.map(s=>'<tr class="heading"><td colspan="'+(h.years.length+1)+'">'+esc(s.title)+'</td></tr>'+s.rows.map(r=>'<tr><td style="padding-left:33px">'+esc(r.label)+(['eps_basic','face_value'].includes(r.concept)?' <small>₹ per share</small>':'')+'</td>'+h.years.map(y=>cell(r,y)).join('')+'</tr>').join('')).join('')+'</tbody></table></div>'+
 '<div class="pad"><p>— means the filing does not give this figure. NSE filings carry cash flow from FY2021 and a full balance sheet from FY2023.</p>'+
 (h.face_value_changed?'<p><b>Do not compare EPS across the share split.</b> The face value per share changed, so earlier EPS is on a different share count.</p>':'')+
 Object.entries(groups).map(([k,ys])=>'<p>† <b>'+esc(k.split('|')[0])+'</b>, '+ys.join(', ')+': '+esc(k.split('|')[1])+'</p>').join('')+'</div></article>'+
 (h.notes.length?'<article>'+heading('* Differs from the signed PDF',h.notes.length+' figures · '+unitName)+'<div class="scroll"><table class="nse"><thead><tr><th>Field</th><th>Year</th><th>NSE filing</th><th>Signed PDF</th><th>PDF figure taken from</th>'+(h.notes.some(n=>n.why)?'<th>Why they differ</th>':'')+'</tr></thead><tbody>'+
 h.notes.map(n=>'<tr><td>'+esc(n.field)+'</td><td>'+nseYear(n.end)+'</td><td>'+(n.nse==null?'— left blank':fmt(n.nse/div,2))+'</td><td>'+fmt(n.pdf/div,2)+'</td><td>'+(n.later?'Next year’s report, may be restated':'Same year’s report')+'</td>'+(h.notes.some(x=>x.why)?'<td class="why">'+esc(n.why||'')+'</td>':'')+'</tr>').join('')+'</tbody></table></div></article>':'')
}
const nsePlain=['eps_basic','face_value']
// columns: [{head,doc,values,caution,calculated}]. Shared by the quarterly and half-yearly tables.
function nseSeries(title,sub,columns,sections,notes){
 const div=nseUnit==='filed'?1:nseUnits[nseUnit][1],show=x=>Number(x).toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2})
 const cell=(r,c)=>{const v=c.values[r.concept],warn=c.caution[r.concept]
  return '<td'+(warn?' class="nseflag" title="'+esc(warn)+'"':'')+'>'+(v==null?'—':show(nsePlain.includes(r.concept)?v:v/div))+(v!=null&&c.calculated.includes(r.concept)?' ‡':'')+(warn?' †':'')+'</td>'}
 return '<article>'+heading(title,sub)+'<div class="scroll"><table class="nse years"><thead><tr><th>Line item</th>'+columns.map(c=>'<th><button class="nseyear" onclick="nseTab=\'income\';nseLoad('+c.doc+')">'+esc(c.head)+'</button></th>').join('')+'</tr></thead><tbody>'+
 sections.map(s=>(sections.length>1?'<tr class="heading"><td colspan="'+(columns.length+1)+'">'+esc(s.title)+'</td></tr>':'')+s.rows.map(r=>'<tr><td style="padding-left:'+(sections.length>1?33:17)+'px">'+esc(r.label)+(nsePlain.includes(r.concept)?' <small>₹ per share</small>':'')+'</td>'+columns.map(c=>cell(r,c)).join('')+'</tr>').join('')).join('')+'</tbody></table></div><div class="pad">'+notes.map(n=>'<p>'+n+'</p>').join('')+'</div></article>'
}
function nseQuarters(){
 const h=nseData.quarterly,c=nseData.current,unit=nseUnit==='filed'?'₹':nseUnits[nseUnit][0],div=nseUnit==='filed'?1:nseUnits[nseUnit][1]
 if(!h.quarters.length)return '<div class="notice">No quarterly figures have been imported for this company.</div>'
 const fy=n=>'FY'+String(n).slice(2),label=k=>h.sections.flatMap(s=>s.rows).find(r=>r.concept===k)?.label||k
 const quarters=(nseAll?h.quarters:h.quarters.slice(-8)).map(q=>({head:'Q'+q.q+' '+fy(q.fy),doc:q.doc,values:q.values,caution:{},calculated:q.calculated?Object.keys(q.values):[],note:q.note}))
 const halves=(nseAll?h.halves:h.halves.slice(-8)).map(x=>({head:(x.half===1?'Sep ':'Mar ')+(x.half===1?x.fy-1:x.fy),doc:x.doc,values:x.values,caution:x.caution,calculated:x.calculated}))
 const grouped={}
 halves.forEach(x=>Object.entries(x.caution).forEach(([k,v])=>(grouped[k+'|'+v]??=[]).push(x.head)))
 const gaps=h.gaps.filter(g=>quarters.some(q=>q.head.endsWith(fy(g.fy)))),as=c.basis+' · '+unit+' · as first filed, not restated · select a heading to open its filing'
 const known=h.reasons.filter(r=>gaps.some(g=>g.fy===r.fy)),gapWhy=known.map(r=>'<p><b>'+fy(r.fy)+'</b>: '+esc(r.text)+' '+link(r.source,'Signed report')+'</p>').join('')+
  (gaps.some(g=>!known.some(r=>r.fy===g.fy))?'<p>Other years: the company probably restated or reclassified earlier quarters when it filed the year.</p>':'')
 return nseSeries(c.company+' · Quarter by quarter',as,quarters,h.sections.slice(0,1),[
  ...(quarters.some(q=>q.calculated.length)?['‡ Calculated. NSE lists no consolidated filing for this quarter, so it is the half-year less the second quarter, both from the September filing. EPS is left blank.']:[]),
  ...quarters.filter(q=>q.note).map(q=>'<b>'+q.head+'</b>: '+esc(q.note)),
  ...(new Set(quarters.map(q=>q.values.face_value).filter(Boolean)).size>1?['<b>Do not compare EPS across the share split.</b> The face value per share changed, so earlier EPS is on a different share count.']:[])])+
 (gaps.length?'<article>'+heading('Quarters that do not add up to the full year',gaps.length+' figures · '+unit)+'<div class="scroll"><table class="nse"><thead><tr><th>Line item</th><th>Year</th><th>Four quarters</th><th>Full year</th><th>Difference</th></tr></thead><tbody>'+
 gaps.map(g=>'<tr><td>'+esc(label(g.concept))+'</td><td>'+fy(g.fy)+'</td><td>'+fmt(g.quarters/div,2)+'</td><td>'+fmt(g.year/div,2)+'</td><td>'+fmt((g.quarters-g.year)/div,2)+'</td></tr>').join('')+'</tbody></table></div><div class="pad">'+gapWhy+'<p>Quarters are kept as first filed. All other lines add up in every year with four quarters.</p></div></article>':'')+
 (halves.length?nseSeries(c.company+' · Half-year balance sheet and cash flow',as,halves,h.sections.slice(1),[
  'NSE filings carry these twice a year. The balance sheet is at the date shown. Cash flow covers the six months ending then.',
  '‡ Calculated. October to March cash flow is the full year less the first half.','— means the filing does not give this figure.',
  ...Object.entries(grouped).map(([k,at])=>'† <b>'+esc(label(k.split('|')[0]))+'</b>, '+at.join(', ')+': '+esc(k.split('|')[1]))]):'')
}
function nseTwin(){
 const t=nseData.twin,c=nseData.current
 if(!t)return ''
 const show=a=>a.length?a.map(v=>fmt(v/1e7,3)).join(', '):'not shown'
 return '<article>'+heading('Compared with the '+(t.format==='page'?'NSE page':'XBRL file')+' of the same filing',t.lines-t.differ.length+' of '+t.lines+' lines agree · ₹ crore')+
 (t.differ.length?'<div class="scroll"><table class="nse"><thead><tr><th>Line</th><th>Period</th><th>This '+(c.format==='page'?'page':'XBRL')+'</th><th>'+(t.format==='page'?'Page':'XBRL')+'</th></tr></thead><tbody>'+
 t.differ.map(d=>'<tr><td>'+esc(d.label)+'</td><td>'+esc(d.period_type==='instant'?'At '+nseDate(d.period_end):d.period_type)+'</td><td>'+show(d.here)+'</td><td>'+show(d.there)+'</td></tr>').join('')+'</tbody></table></div>':'')+'</article>'
}
function nseView(){
 if(nseState==='idle'){nseLoad();return '<p>Loading stored filing…</p>'}
 if(nseState==='loading'&&!nseData)return '<p>Loading stored filing…</p>'
 if(nseState==='error')return '<div class="notice">Could not read stored filings. Restart the local server and reload.</div>'
 const docs=nseData.documents,c=nseData.current
 if(!c)return '<div class="notice">'+(docs.length?'No stored filing has passed validation.':'No NSE filing imported yet.')+'</div>'+nseImport()
 const past=nsePast(),mine=docs.filter(d=>d.symbol===c.symbol),s=past?null:nseData.statements[nseTab],rows=past?[]:nseRows(s.rows)
 const companies=[...new Map(docs.filter(d=>d.status==='validated').map(d=>[d.symbol,d]).reverse()).values()].reverse()
 return (c.status==='failed'&&!past?'<div class="notice">This filing failed validation. Do not rely on these figures.</div>':'')+
 (!past&&docs.find(d=>d.id===c.id)?.replaced_by?'<div class="notice">The company filed this period again later. Select the newer '+nseDate(c.period_end)+' filing for current figures.</div>':'')+
 '<div class="toolbar"><div class="choices"><button class="'+(nseTab==='history'?'on':'')+'" onclick="nseTab=\'history\';render()">Year by year</button><button class="'+(nseTab==='quarters'?'on':'')+'" onclick="nseTab=\'quarters\';render()">Quarter by quarter</button>'+Object.entries(nseData.statements).map(([k,v])=>'<button class="'+(k===nseTab?'on':'')+'" onclick="nseTab=\''+k+'\';render()">'+v.title+'</button>').join('')+'</div><div class="nseform">'+
 (companies.length>1?'<select aria-label="Company" onchange="nseLoad(+this.value)">'+companies.map(d=>'<option value="'+d.id+'" '+(d.symbol===c.symbol?'selected':'')+'>'+esc(d.company.replace(/ Limited$/i,''))+'</option>').join('')+'</select>':'')+
 (nseTab==='quarters'&&nseData.quarterly.quarters.length>8?'<select aria-label="Quarters shown" onchange="nseAll=this.value===\'all\';render()"><option value="8">Last 8 periods</option><option value="all" '+(nseAll?'selected':'')+'>All periods</option></select>':'')+
 (!past&&(mine.length>1||mine[0]?.id!==c.id)?'<select aria-label="Filing" onchange="nseLoad(+this.value)">'+mine.map(d=>'<option value="'+d.id+'" '+(d.id===c.id?'selected':'')+'>'+esc(nseDate(d.period_end)+' · '+d.format+(d.basis==='Consolidated'?'':' · '+d.basis)+(d.status==='failed'?' · failed':'')+(d.replaced_by?' · replaced':'')+' · #'+d.id)+'</option>').join('')+'</select>':'')+
 '<select aria-label="Filing unit" onchange="nseUnit=this.value;render()">'+Object.entries(nseUnits).map(([k,v])=>'<option value="'+k+'" '+(k===nseUnit?'selected':'')+'>'+(k==='filed'?'₹'+(past||c.rounding==='actuals'?'':' '+esc(c.rounding))+(past?'':' · as filed'):v[0])+'</option>').join('')+'</select>'+(past?'':'<label><input type="checkbox" '+(nseZeros?'checked':'')+' onchange="nseZeros=this.checked;render()"> Show zero lines</label>')+'</div></div>'+
 (past?(nseTab==='history'?nseHistory():nseQuarters())+nseImport():'<article>'+heading(c.company+' · '+s.title,c.basis+' · '+c.audited+(c.approved?' · approved '+nseDate(c.approved):'')+' · '+rows.length+' of '+s.rows.length+' rows',c.source?link(c.source,'NSE '+(c.format==='page'?'page':'XBRL file')):'')+
 '<div class="scroll"><table class="nse"><thead><tr><th>Line item</th>'+s.cols.map(p=>'<th>'+(p.type==='instant'?'At ':esc(p.type[0].toUpperCase()+p.type.slice(1))+' to ')+nseDate(p.end)+'</th>').join('')+'</tr></thead><tbody>'+
 (rows.length?'':'<tr><td>No amounts were filed in this statement.</td></tr>')+rows.map(r=>'<tr class="'+r.role+'"><td style="padding-left:'+(17+r.level*16)+'px">'+esc(r.label)+(r.unit==='INR/share'&&r.role!=='heading'?' <small>₹ per share</small>':'')+'</td>'+s.cols.map((p,i)=>'<td>'+nseCell(r,i)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div></article>'+
 nseChecks()+nseTwin()+nseImport())
}
