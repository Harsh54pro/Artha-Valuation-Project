const assert=require('node:assert/strict'),{costOfCapital,unlever,relever,rated,middle,TAX}=require('../web/capital.js')
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-9,a+' is not '+b)
const c={bond:{rate:.07},country:{spread:.02,erp:.07},cap:900,lender:false,ratings:[[-1e5,'D',.19],[3,'A',.01],[8,'AAA',.004]],debt:{loans:80,lease:20,cover:5},industry:{regions:[{region:'India',firms:5,unlevered:.5},{region:'Global',firms:900,unlevered:.8}]},
 betas:[{key:'monthly',beta:1.2,count:60}],peers:[{beta:1,leverage:0,months:60},{beta:2,leverage:0,months:60},{beta:3,leverage:0,months:60},{beta:9,leverage:0,months:20},{beta:null,leverage:0,months:60}]}
const k=costOfCapital(c)
const mean=(1.2+relever(2,1/9,TAX)+relever(.8,1/9,TAX))/3
near(k.riskfree,.05);near(k.equity,.05+mean*.07);near(costOfCapital(c,{},'own').equity,.05+1.2*.07);near(k.before,.08);near(k.after,.08*(1-TAX));near(k.use.share,.1);near(k.capital,k.equity*.9+k.after*.1)
assert.equal(k.picked,'average');assert.deepEqual(k.choices[0].of,['own','peers','Global']);assert.equal(k.choices[0].label,'Average of this company, its peers and its industry') // India's five companies are too few
assert.equal(k.rating[1],'A')
// Peers: only those with three years, debt effect removed and put back.
near(k.choices.find(x=>x.key==='peers').beta,relever(2,1/9,TAX));near(unlever(relever(.8,.5,.25),.5,.25),.8)
near(costOfCapital(c,{},'blume').beta,1.2*2/3+1/3)
// The reader's own figure wins, and changes only what depends on it.
near(costOfCapital(c,{beta:1}).equity,.12);assert.equal(costOfCapital(c,{beta:1}).picked,'');near(costOfCapital(c,{share:0},'own').capital,.05+1.2*.07);assert.ok(costOfCapital(c,{share:0}).beta<k.beta) // less debt, less risk in the peer and industry readings
// A reading that is too thin is left out of the average. With one left, that one is used.
const short=costOfCapital({...c,betas:[{key:'monthly',beta:1.2,count:30}]});assert.deepEqual(short.choices[0].of,['peers','Global']);near(short.beta,(relever(2,1/9,TAX)+relever(.8,1/9,TAX))/2)
const many=costOfCapital({...c,industry:{regions:[{region:'India',firms:25,unlevered:.5},{region:'Global',firms:900,unlevered:.8}]}});assert.deepEqual(many.choices[0].of,['own','peers','India']) // one industry figure, never two
assert.equal(costOfCapital({...c,peers:[],industry:null}).picked,'own');assert.equal(costOfCapital({...c,betas:[],peers:[]}).picked,'Global')
// Missing inputs give no answer.
for(const x of [{bond:null},{country:null},{debt:null},{cap:null},{ratings:null}])assert.equal(costOfCapital({...c,...x}).capital,null)
assert.equal(costOfCapital({...c,betas:[],peers:[],industry:null}).equity,null)
const free=costOfCapital({...c,debt:{loans:0,lease:null,cover:null}});near(free.capital,free.equity)
const bank=costOfCapital({...c,lender:true,debt:null});near(bank.beta,(1.2+2)/2);assert.deepEqual(bank.choices[0].of,['own','peers']);assert.equal(bank.capital,null);assert.equal(bank.choices.find(x=>x.key==='peers').beta,2)
assert.equal(rated(c.ratings,-4)[1],'D');assert.equal(rated(c.ratings,8)[1],'AAA');assert.equal(rated(c.ratings,null),null);assert.equal(middle([]),null)
console.log('Cost of capital, beta choices and missing inputs passed')
