// Stands in for the server on the public demo. The page asks the same questions as on a computer, and the answers come from saved files: one real company and four invented ones.
(()=>{
 const real=window.fetch.bind(window),file=n=>real('data/'+n).then(r=>{if(!r.ok)throw Error();return r}),list=file('companies.json').then(r=>r.json())
 const say=(d,status=200,headers={})=>new Response(d instanceof Blob?d:JSON.stringify(d),{status,headers}),no=t=>say({error:t},400)
 const ONLY='The demo has only ITC and four invented companies. Run Artha on your computer for any other NSE company.'
 let ready=0
 window.fetch=async(url,o={})=>{
  if(!String(url).startsWith('/company/'))return real(url,o)
  const u=new URL(url,'https://demo.invalid'),q=k=>u.searchParams.get(k)||'',all=await list,body=o.body?JSON.parse(o.body):{},symbol=(q('symbol')||body.symbol||'').toUpperCase(),known=all.some(c=>c.symbol===symbol)
  if(u.pathname==='/company/search'){const t=q('q').toLowerCase(),hit=all.filter(c=>(c.symbol+' '+c.name+' '+c.industry).toLowerCase().includes(t));return hit.length?say(hit):no(ONLY)}
  if(!known)return no(ONLY)
  if(u.pathname==='/company/collect'){ready=Date.now()+700;return say({})}
  if(u.pathname==='/company/peers')return no('Peers can be switched on and off in the demo, but new ones cannot be added.')
  if(u.pathname==='/company/industry')return say((await (await file(symbol+'.industry.json')).json())[q('choice')]||{})
  if(u.pathname==='/company/workbook'){
   const changed=v=>v&&typeof v==='object'?Object.values(v).some(changed):v!==''&&v!=null
   if(changed(body.picks))message='This demo file uses the starting figures, not your changes. The full version includes them.'
   return say(await (await file('Artha_'+symbol+'.xlsx')).blob(),200,{'Content-Disposition':'attachment; filename="Artha_'+symbol+'.xlsx"'})
  }
  const job={running:Date.now()<ready,text:'Opening the saved example'},rest={job,averages:null,reading:{running:false,text:''}}
  return q('status')?say({...job,have:0,averages:null,reading:rest.reading}):say({symbol,data:job.running?null:await (await file(symbol+'.json')).json(),...rest})
 }
 // The first page offers the companies as buttons, since a visitor cannot know their names.
 addEventListener('DOMContentLoaded',async()=>{
  if(new URLSearchParams(location.search).get('symbol'))return
  const all=await list,top=document.querySelector('#body .top');if(!top)return
  top.querySelector('h1').textContent='Value a company four ways'
  top.querySelector('p').textContent='Start with ITC, a real company, or pick an invented one. Change any assumption and watch all four valuations move.'
  const box=document.createElement('div');box.className='picks'
  for(const c of all){const b=document.createElement('button'),s=document.createElement('small');b.dataset.go=c.symbol;b.textContent=c.name.replace(' Limited','');s.textContent=c.real?'Real company · '+c.industry:'Invented · '+c.industry;if(c.real)b.className='primary';b.append(s);box.append(b)}
  top.after(box)
 })
})()
