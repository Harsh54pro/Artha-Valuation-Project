// Motion for all three pages. It watches a page redraw itself and animates the result. It never changes data, settings or final text, so the site works the same without it.
(()=>{
 const still=matchMedia('(prefers-reduced-motion: reduce)'),EASE='cubic-bezier(.2,.8,.2,1)',one=s=>document.querySelector(s),all=(s,in_=document)=>[...in_.querySelectorAll(s)]
 const root=one('#body')||one('main'),play=(el,frames,ms,more)=>el.animate(frames,{duration:ms,easing:EASE,fill:'backwards',...more})
 const FIGURES='.facts b,.bar-row>span:last-child,td:not(:has(input,select,button))'
 let edited=false,before={}

 // What the page shows now, to compare with after the next redraw.
 function look(){
  const on=one('main nav .on'),cards=all('article',root),waiting=!!one('.ghost')
  return {tab:on?on.textContent:'',order:on?[...on.parentElement.children].indexOf(on):-1,spot:on&&{x:on.offsetLeft,y:on.offsetTop,w:on.offsetWidth,h:on.offsetHeight},
   place:[location.search,on?.textContent,one('.choices .on')?.textContent,waiting,cards.length>0].join('|'),
   bars:all('.bar-row',root).map(r=>[r.firstElementChild?.firstChild?.textContent,all('.span,.span i,.now',r).map(e=>[e.style.left,e.style.width])]),
   figures:all(FIGURES,root).map(e=>e.textContent),lines:all('svg polyline',root).map(e=>e.getAttribute('points'))}
 }
 // The marker behind the open tab slides from the last one.
 function glide(from,to){
  const on=one('main nav .on');if(!on||!from.spot||from.tab===to.tab)return
  const nav=on.parentElement,mark=document.createElement('span'),a=from.spot,b=to.spot;mark.className='glide';mark.setAttribute('aria-hidden','true')
  Object.assign(mark.style,{left:b.x+'px',top:b.y+'px',width:b.w+'px',height:b.h+'px'});nav.append(mark);nav.classList.add('moving')
  play(on,[{color:'#41586a'},{color:'#41586a',offset:.25},{color:'#fff'}],320)
  play(mark,[{transform:'translate('+(a.x-b.x)+'px,'+(a.y-b.y)+'px) scale('+a.w/b.w+','+a.h/b.h+')'},{transform:'none'}],320).finished.finally(()=>{mark.remove();if(!nav.querySelector('.glide'))nav.classList.remove('moving')}).catch(()=>{})
 }
 // Cards arrive from the side the reader is heading to, one just after another.
 function arrive(from,to){
  const side=from.order>=0&&to.order>=0&&from.order!==to.order?Math.sign(to.order-from.order)*18:0,items=[...root.children].filter(e=>!e.matches('nav,.top,.glide,.scene,script'))
  items.slice(0,6).forEach((e,i)=>play(e,[{opacity:0,transform:'translate('+side+'px,'+(side?0:12)+'px)'},{opacity:1,transform:'none'}],340,{delay:i*45}))
 }
 function bars(from,to,fresh){
  all('.bar-row',root).forEach((row,i)=>{
   const old=from.bars?.[i],now=to.bars[i],same=!fresh&&old&&old[0]===now[0]&&old[1].length===now[1].length
   if(same)all('.span,.span i,.now',row).forEach((e,j)=>{const [l,w]=old[1][j],[L,W]=now[1][j];if(l!==L||w!==W)play(e,[{left:l,...(w&&W?{width:w}:{})},{left:L,...(w&&W?{width:W}:{})}],520)})
   else if(fresh)all('.span',row).forEach(e=>play(e,[{clipPath:'inset(-6px 100% -6px -3px)'},{clipPath:'inset(-6px -3px -6px -3px)'}],620,{delay:120+i*55}))
  })
 }
 function charts(from,to,fresh){
  all('svg polyline',root).forEach((line,i)=>{
   if(!fresh&&(edited||from.lines?.[i]===to.lines[i]))return
   const box=line.ownerSVGElement,wipe=[{clipPath:'inset(-10px 100% -10px -10px)'},{clipPath:'inset(-10px -10px -10px -10px)'}]
   play(line,wipe,900,{easing:'cubic-bezier(.45,.05,.25,1)'})
   all('polygon',box).forEach(e=>play(e,[{opacity:0},{opacity:1}],500,{delay:450}))
   all('rect',box).forEach((e,j)=>{e.style.transformBox='fill-box';e.style.transformOrigin='bottom';play(e,[{transform:'scaleY(0)'},{transform:'none'}],420,{delay:150+j*28})})
   all('circle',box).forEach(e=>play(e,[{opacity:0},{opacity:1}],200,{delay:850}))
  })
 }
 // After a change of assumption, figures that moved are lit for a moment and the main value counts to its new place.
 function figures(from,to){
  const cells=all(FIGURES,root);if(!edited||from.figures.length!==to.figures.length)return
  cells.forEach((e,i)=>{
   const was=from.figures[i],now=to.figures[i];if(was===now)return
   if(e.closest('.main'))count(e,was,now)
   if(now.length>28||!/\d/.test(now))return
   const spot=e.closest('.facts>div')||e;spot.classList.add('changed');setTimeout(()=>spot.classList.remove('changed'),1100)
  })
 }
 const NUMBER=/-?[\d,]*\.?\d+/
 function count(e,was,now){
  const read=t=>{const m=NUMBER.exec(t);return m&&+m[0].replaceAll(',','')},a=read(was),b=read(now),text=[...e.childNodes].find(n=>n.nodeType===3&&NUMBER.test(n.data))
  if(a==null||b==null||!text)return
  const end=text.data,places=(NUMBER.exec(end)[0].split('.')[1]||'').length,start=performance.now()
  const step=t=>{const p=Math.min(1,(t-start)/520),x=a+(b-a)*(1-(1-p)**3);text.data=p<1?end.replace(NUMBER,x.toLocaleString('en-IN',{minimumFractionDigits:places,maximumFractionDigits:places})):end;if(p<1&&e.isConnected)requestAnimationFrame(step)}
  // The true figure is put back whatever happens, for example when the tab is hidden and frames stop.
  setTimeout(()=>{text.data=end},700);step(start)
 }

 // The search page: four methods, one price. The bars resettle as a name is typed.
 function scene(){
  if(location.search||!one('#find')||one('.scene')||one('main nav'))return
  const names=['DCF','Residual income','Comparables','Sum of the parts'],box=document.createElement('div');box.className='scene';box.setAttribute('aria-hidden','true')
  box.innerHTML='<div class="scene-rows">'+names.map(n=>'<div class="scene-row"><span>'+n+'</span><div><i><b></b></i></div></div>').join('')+'<em></em></div><p>Four methods, one share price. An illustration, not a real company.</p>'
  root.append(box);settle('');if(!still.matches){play(box,[{opacity:0,transform:'translateY(14px)'},{opacity:1,transform:'none'}],420);all('.scene-row i',box).forEach((e,i)=>play(e,[{clipPath:'inset(-8px 100% -8px 0)'},{clipPath:'inset(-8px 0 -8px 0)'}],800,{delay:200+i*110}));play(one('.scene em'),[{transform:'scaleY(0)'},{transform:'none'}],600,{delay:700})}
 }
 const REST=[[14,20,.45],[8,15,.5],[42,38,.35],[50,24,.5]]
 function settle(q){
  let h=2166136261;for(const c of q.trim().toLowerCase())h=Math.imul(h^c.charCodeAt(0),16777619)>>>0
  all('.scene-row i').forEach((e,i)=>{const r=k=>{h=Math.imul(h^(h>>>13),1540483477)>>>0;return h%k},[l,w,m]=q.trim()?[6+r(52),14+r(26),.3+r(40)/100]:REST[i];e.style.left=l+'%';e.style.width=w+'%';e.firstChild.style.left=m*100+'%'})
 }

 function redrawn(){
  // Loading shimmer keeps its rhythm although the page is redrawn every second while it collects.
  document.documentElement.style.setProperty('--clock',-Math.round(performance.now()%1800)+'ms')
  scene()
  const now=look(),fresh=now.place!==before.place
  if(!still.matches&&!document.hidden){glide(before,now);if(fresh)arrive(before,now);bars(before,now,fresh);charts(before,now,fresh);if(!fresh)figures(before,now)}
  before=now;edited=false
 }
 const watch=new MutationObserver(m=>{if(m.some(x=>[...x.addedNodes].some(n=>!n.classList?.contains('scene')&&!n.classList?.contains('glide'))))redrawn()})
 ;[one('#body'),one('main nav'),one('main table')].filter(Boolean).forEach(e=>watch.observe(e,{childList:true}))
 addEventListener('change',e=>{edited=!!e.target.closest?.('[data-edit],[data-plan],[data-times],[data-part],[data-res],[data-usepeer],[data-useway],[data-set^="mix:"],[data-set^="way:"],[data-set^="like:"],[data-set="place"],[data-set="basis"],[data-set="horizon"]')},true)
 addEventListener('click',e=>{const b=e.target.closest?.('button');if(b)edited=!!b.dataset.beta||/^re(set|plan|comp|mix|residual|parts)$/.test(b.dataset.act||'')},true)
 addEventListener('resize',()=>{before=look()})
 one('#find')?.addEventListener('input',e=>settle(e.target.value))
 redrawn()
})()
