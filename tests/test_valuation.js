const fs=require('node:fs'),assert=require('node:assert/strict')
const {evaluateNews,stories}=require('node:vm').runInNewContext(fs.readFileSync(__dirname+'/../web/valuation.js','utf8')+'\n;({evaluateNews,stories})')
for(const [sample,label] of [
 ['Revenue rose 10% but profit fell 3%','Mixed'],
 ['Persistent wins a contract','Positive'],
 ['ICRA kept the company on watch with negative implications','Negative'],
 ['Shares rose 6%','Unclear'],
 ['Persistent did not win a contract','Unclear'],
 ['No rating downgrade','Unclear'],
 ['Management may cut guidance','Unclear'],
 ['Revenue growth slowed','Unclear'],
 ['Persistent cuts revenue guidance','Negative'],
 ['Free cash flow improved','Positive'],
 ...stories.map((s,i)=>[s[3],['Unclear','Negative','Mixed','Positive'][i]])
])assert.equal(evaluateNews(sample).label,label,sample)
console.log('14 news cases passed')

