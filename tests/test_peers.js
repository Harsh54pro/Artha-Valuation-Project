const fs=require('node:fs'),assert=require('node:assert/strict')
const v=require('node:vm').runInNewContext(fs.readFileSync(__dirname+'/../web/valuation.js','utf8')+
  '\n;({membership,cohort,capClass,median,joinResults,results,drivers,libraryLinks})')
const [p]=v.membership
for(const [rank,label] of [[0,null],[null,null],[undefined,null],[1,'Large-cap'],[100,'Large-cap'],[101,'Mid-cap'],[250,'Mid-cap'],[251,'Small-cap']])assert.equal(v.capClass(rank),label)
assert.equal(v.cohort(p,v.membership).map(x=>x.name).join(','),'Coforge,Mphasis')
assert.equal(v.cohort(p,v.membership,true).map(x=>x.name).join(','),'Coforge,Mphasis,LTTS')
for(const [a,b,c] of [[1,100,101],[101,250,251],[251,300,250]]){
 const candidates=[{...p,isin:'ok',rank:b},{...p,isin:'wrongCap',rank:c},{...p,isin:'missing',rank:null},{...p,isin:'old',rank:b,vintage:'2025-12-31'},{...p,isin:'other',rank:b,business:'Cement'}]
 assert.equal(v.cohort({...p,rank:a},candidates).map(x=>x.isin).join(','),'ok')
}
assert.equal(v.joinResults([p],v.results,'2025-09-30').length,0)
assert.equal(v.joinResults([p],[...v.results,...v.results],'2026-09-30').length,0)
assert.equal(v.median([null,53.6,17.4]),35.5)
assert.equal(v.median([]),null)
const rows=v.drivers({cols:['Metric','FY26','FY25'],rows:[['Revenue from operations',100,0],['Net profit',15,8]]},{cols:['Metric','FY25','FY26'],rows:[['Operations',20,25]]})
assert.equal(rows[1][1],25)
assert.equal(rows[1][2],null)
assert.equal(rows[2][1],null)
assert.equal(v.libraryLinks.length,13)
console.log('Peer classification, dates, missing values, ratios and reference checks passed')

