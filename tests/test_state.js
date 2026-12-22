// Runs the page's own model code on saved companies and prints what the page would send for its Excel workbook. Used by test_workbook.py.
const fs=require('fs'),vm=require('vm'),path=require('path')
const src=['capital.js','dcf.js','comparables.js','parts.js','residual.js','summary.js','company.js'].map(f=>fs.readFileSync(path.join(__dirname,'..','web',f),'utf8').replace(/if\(typeof module!=='undefined'\)module\.exports=.*$/m,'')).join('\n;\n')
const stub=new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>'':k==='then'?undefined:k==='length'?0:k===Symbol.iterator?function*(){}:stub,apply:()=>stub,set:()=>true})
const ctx=vm.createContext({console,document:stub,window:stub,location:{hash:'',search:'',pathname:'',href:'http://127.0.0.1/'},localStorage:{getItem:()=>null,setItem(){},removeItem(){}},history:stub,fetch:()=>new Promise(()=>{}),setTimeout(){},setInterval(){},clearTimeout(){},addEventListener(){},URLSearchParams,URL,Date,Math})
vm.runInContext(src+`
;globalThis.stateOf=(s,d,p)=>{symbol=s;data=d;edits=p.edits||{};betaPick=p.betaPick||'';plan=p.plan||{};comp={peers:{},ways:{},...p.comp};sotp={rows:{},...p.sotp};ri=p.ri||{};mix=p.mix||{};return sheetState()}`,ctx)
const asked=JSON.parse(fs.readFileSync(0,'utf8'))
process.stdout.write(JSON.stringify(asked.map(a=>ctx.stateOf(a.symbol,a.data,a.picks||{}))))
