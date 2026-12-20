import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {render,details} from './phase-a.mjs'
const id='B00IKBN7OW', day='2027-12-30', source='https://example.org/'
const offer={checked:day,end:day,source,rates:[99,99,null,50,50],set:{asin:'B000000002',allVolumes:true},points:{terms:source,rule:'followingMonthEnd',granted:day}}
const run=o=>details(id,{offer:o},day,'button')
for(const path of ['public/index.html','public/sales/current.html']) test(path,()=>{
 const html=readFileSync(path,'utf8')
 const data=JSON.parse(readFileSync('data/phase-a.json','utf8'))
 assert.equal(render(html,data),html,'Regenerate both pages before publishing')
})
for(const cls of ['action','button']) test('fixture '+cls,()=>{
 const title='テスト 第1巻'
 const html='<article class="book"><h3>'+title+'</h3><a class="'+cls+'" href="https://www.amazon.co.jp/dp/'+id+'?tag=saleshoka-22">Amazonで確認</a></article>'
 const data={[id]:{title,offer}}
 const s=render(html,data,day)
 assert.equal(render(s,data,day),s)
 for(const t of ['第1巻を確認','全巻セットを確認','B000000002?tag=saleshoka-22','1〜2巻 99%OFF ｜ 4〜5巻 50%OFF','2028/01/31']) assert(s.includes(t))
 assert(!render(s,data,'2028-01-01').includes('全巻セットを確認'))
 assert.throws(()=>render(html.replaceAll(id,'OTHER'),data,day))
})
test('期限と未確認値',()=>{
 assert.equal(run(null),'')
 assert.equal(run({...offer,checked:'2027-12-29'}),'')
 assert(run({...offer,points:{terms:source,expires:'2028-02-29'}}).includes('2028/02/29'))
 assert(details(id,{offer:{...offer,checked:'2028-01-02',end:'2028-01-31',points:{...offer.points,granted:'2028-01-01'}}},'2028-01-02','action').includes('2028/02/29'))
 for(const bad of [{set:{asin:id,allVolumes:true}},{rates:[101]},{points:{terms:source,expires:'2027-02-29'}},{set:{asin:'<script>'}}]) assert.throws(()=>run({...offer,...bad}))
})
