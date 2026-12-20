import {readFileSync,writeFileSync} from 'node:fs'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'

const asin = /^[A-Z0-9]{10}$/
const date = s => /^\d{4}-\d\d-\d\d$/.test(s) &&
  Number.isFinite(Date.parse(s)) && new Date(s).toISOString().startsWith(s)
const today = () => new Date(Date.now()+9*3600000).toISOString().slice(0,10)

export function details(id, item, day, cls) {
  const {offer:o} = item
  if (!o) return ''
  assert(date(o.checked) && date(o.end) && o.checked <= o.end)
  if (o.checked !== day || o.end < day) return ''
  assert(/^https:\/\//.test(o.source) && new URL(o.source).hostname)
  const parts=[]
  if (o.rates) {
    assert(Array.isArray(o.rates) && o.rates.length)
    const ranges=[]
    for(let i=0;i<o.rates.length;) {
      const n=o.rates[i]
      let j=i+1
      while(o.rates[j]===n && j<o.rates.length) j++
      if(n!==null) {
        assert(Number.isInteger(n) && n>=1 && n<=100)
        ranges.push((i+1===j ? String(j) : (i+1)+'〜'+j)+'巻 '+n+'%OFF')
      }
      i=j
    }
    if(ranges.length) parts.push('<p style="font-size:.85rem;line-height:1.65;margin:.5rem 0">'+ranges.join(' ｜ ')+'</p>')
  }
  if(o.points) {
    const p=o.points
    assert(/^https:\/\//.test(p.terms) && new URL(p.terms).hostname)
    let expiry=p.expires
    if(p.rule==='followingMonthEnd') {
      assert(!expiry && date(p.granted) && p.granted<=day)
      const d=new Date(p.granted)
      expiry=new Date(Date.UTC(d.getUTCFullYear(),d.getUTCMonth()+2,0)).toISOString().slice(0,10)
    } else assert(!p.rule)
    assert(date(expiry))
    if(expiry>=day) parts.push('<p style="font-size:.85rem;margin:.5rem 0">キャンペーンポイント失効日 '+expiry.replaceAll('-','/')+'</p>')
  }
  if(o.set) {
    assert(asin.test(o.set.asin) && o.set.asin!==id && o.set.allVolumes===true)
    parts.push('<a class="'+cls+'" style="margin-block:.35rem" href="https://www.amazon.co.jp/dp/'+o.set.asin+'?tag=saleshoka-22" target="_blank" rel="sponsored nofollow noopener">全巻セットを確認</a>')
  }
  return parts.join('')
}

export function render(html,data,day=today()) {
  for(const [id,item] of Object.entries(data)) {
    assert(asin.test(id))
    const url='https://www.amazon.co.jp/dp/'+id+'?tag=saleshoka-22'
    let count=0
    html=html.replace(/<article class="book">[\s\S]*?<\/article>/g, card=>{
      if(!card.includes('href="'+url+'"')) return card
      count++
      assert(card.includes('<h3>'+item.title+'</h3>') && /第1巻$/.test(item.title))
      const clean=card.replace(/<!--phase-a-->[\s\S]*?<!--\/phase-a-->/g,'')
      let hits=0
      const out=clean.replace(/(<a class="(action|button)" href="([^"]+)"[^>]*>)(Amazonで確認|第1巻を確認)([\s\S]*?<\/a>)/g,(all,start,cls,href,label,end)=>{
        if(href!==url) return all
        hits++
        return start+'第1巻を確認'+end+'<!--phase-a-->'+details(id,item,day,cls)+'<!--/phase-a-->'
      })
      assert.equal(hits,1)
      return out
    })
    assert.equal(count,1,'対象カードを両ページで確認してください '+id)
  }
  return html
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  const data=JSON.parse(readFileSync('data/phase-a.json','utf8'))
  const day=today()
  const pages=['public/index.html','public/sales/current.html'].map(path=>{
    const original=readFileSync(path,'utf8')
    const html=render(original.replace(/<!--phase-a-->[\s\S]*?<!--\/phase-a-->/g,''),data,day)
    return {path,original,html}
  })
  for(const {path,original,html} of pages) if(original!==html) writeFileSync(path,html)
}
