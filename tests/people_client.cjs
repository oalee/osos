const {readFileSync}=require('node:fs')
const assert=require('node:assert/strict')
const {prepare,select}=require('../shell/items.js')
for (const lang of ['en','fa']) {
  function query(path) {
    const read=file=>JSON.parse(readFileSync(process.argv[2]+'/'+lang+'/people/'+path+file+'.json'))
    const cfg=read('labels')
    const rows=prepare(read('rows'),null,cfg)
    return params=>select(rows,new URLSearchParams(params),cfg)
  }
  if (lang==='en') {
    const directory=require('../shell/people-directory.js')
    const rows=JSON.parse(readFileSync(process.argv[2]+'/en/people/rows.json'))
    assert.equal(directory.select(rows,{type:'agents'}).total,1)
    assert.equal(directory.select(rows,{type:'people',when:'now'}).total,1000)
    assert.equal(directory.select(rows,{does:'Reviews'}).total,500)
    assert.equal(directory.select(rows,{q:'saba'}).total,2)
  } else {
    const list=query('')
    assert.equal(list('').matches.length,101)
    assert.equal(list('tab=all&lang=fa&project=river&role=reviewer').matches.length,500)
    assert.equal(list('q=کیان+123').matches.length,1)
    assert.equal(list('q=saba').matches.length,2)
    assert.equal(list('tab=all&q=reviewer').matches.length,0)
    assert.equal(list('tab=all&q=River').matches.length,0)
    assert.equal(list('tab=all&sort=new').matches[39].title,'Saba')
    assert.equal(list('tab=all&sort=name').matches[0].title,'Pen 0002')
    assert.deepEqual(list('tab=all&sort=linked').matches,list('tab=all').matches)
  }
  const profile=query('reader0000/')
  assert.equal(profile('tab=comments&project=river').matches.length,5000)
  assert.equal(profile('tab=comments&q=River').matches.length,5000)
  assert.equal(profile('tab=comments&q=رود').matches.length,5000)
  assert.equal(profile('tab=comments&project=lake').matches.length,0)
  assert.equal(profile('tab=accepted').matches.length,1)
}
