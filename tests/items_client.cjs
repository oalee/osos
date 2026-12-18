const fs = require('node:fs')
const assert = require('node:assert/strict')
const {prepare,select,nearest} = require('../shell/items.js')
const read = file=>JSON.parse(fs.readFileSync(process.argv[2]+'/'+file))
for (const kind of ['problem','question','idea']) {
  const cfg=read('fa/'+kind+'s/labels.json')
  const rows=prepare(read('api/items/'+kind+'.json'),read('api/items/'+kind+'-summaries.json'),cfg)
  const run=q=>select(rows,new URLSearchParams(q))
  assert.equal(run('').matches.length,10000)
  assert.equal(run('area=science&area=education').matches.length,10000)
  assert.equal(run('q=مي%20توان').matches.length,10000)
  const help=run('tab=help').matches
  assert.deepEqual(help.at(-1).needs,['check'])
  assert.deepEqual(help[0].needs,['sources'])
  assert.equal(nearest(rows,'Learning together 20')[0].title,'Learning together 20')
  assert.equal(nearest(rows,'Learning together').length,5)
  const q='area=science&needs=sources&sort=linked&page=4'
  const {matches,facets,counts}=run(q)
  assert.equal(counts.open,matches.length)
  assert.equal(facets.area.get('education'),rows.filter(r=>r.area==='education' && r.needs.includes('sources')).length)
  assert.ok(matches[152] && matches.every((r,i)=>r.area==='science' && r.needs.includes('sources') &&
    (!i || r.counts.linked<=matches[i-1].counts.linked)))
  const times=[]
  for(let i=0;i<7;i++){
    const start=performance.now()
    run(q)
    times.push(performance.now()-start)
  }
  const median=times.sort((a,b)=>a-b)[3]
  console.log(kind,'Node filter and sort median',median.toFixed(2),'ms')
  assert.ok(median<100)
}
