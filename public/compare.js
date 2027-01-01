(() => {
  'use strict';
  function estimate(rows) {
    let price=0, points=0, count=0;
    for (const [qty,yen,pt] of rows) {
      if (![qty,yen,pt].every(x=>Number.isSafeInteger(x)&&x>=0&&x<=9999999)
          || !qty || pt>yen) return null;
      price+=qty*yen; points+=qty*pt; count+=qty;
    }
    if (!count || !Number.isSafeInteger(price)) return null;
    return {price,points,count,net:price-points,unit:(price-points)/count};
  }
  function select(items,filters) {
    const list=items.filter(({meta:m})=>
      (!filters.publisher||m.publisher===filters.publisher) &&
      !(filters.plus&&m.plus===true) &&
      !(filters.parts&&m.edition==='part') &&
      !(filters.bundle&&m.edition==='bundle'));
    if (filters.sort) list.sort((a,b)=>(a.unit??Infinity)-(b.unit??Infinity));
    return list;
  }
  if (typeof document==='undefined') {module.exports={estimate,select};return;}
  const el=(parent,tag,text='')=>{
    const child=document.createElement(tag);
    child.textContent=text;parent.append(child);return child;
  };
  const yen=n=>n.toLocaleString('ja-JP',{maximumFractionDigits:2})+'円';
  for (const grid of document.querySelectorAll('.book-grid')) {
    const items=[], filters={};
    const bar=document.createElement('div');
    bar.className='compare-bar';
    let count;
    function update() {
      const shown=select(items,filters);
      for (const item of items) item.card.hidden=!shown.includes(item);
      shown.forEach((item,index)=>{item.card.style.order=String(index);});
      if(count) count.textContent=shown.length+' / '+items.length+'冊';
    }
    for (const box of grid.querySelectorAll('[data-compare]')) {
      const card=box.closest('article'), title=card.querySelector('h3')?.textContent.trim();
      if (!title) continue;
      let meta=JSON.parse(box.dataset.compare);
      if (Date.now()>=Date.parse(meta.through+'T00:00:00+09:00')+86400000) meta={};
      const item={card,meta};
      items.push(item);
      box.hidden=false;
      const ranges=meta.ranges||[];
      const label=([a,b])=>a===b?a+'巻':a+'〜'+b+'巻';
      if (ranges.length) {
        el(box,'strong','対象巻　'+ranges.map(label).join(' ／ '));
        if (meta.excluded?.length) el(box,'div','対象外　'+meta.excluded.map(label).join(' ／ '));
        if (ranges.length>1) el(box,'div','巻によってセール条件が異なります。');
      }
      const details=el(box,'details');
      el(details,'summary',ranges.length?'まとめ買いの金額を試算':'購入額とポイントを試算');
      el(details,'p','1冊あたりの税込価格と付与予定ポイントを入力。1pt＝1円換算。入力内容は保存・送信しません。');
      const fields=[];
      const result=el(details,'output');
      let share='';
      function calculate() {
        const rows=[];
        let valid=true;
        for (const f of fields) {
          if (f.qty.value==='0') continue;
          if (![f.qty,f.price,f.pt].every(x=>x.validity.valid) || !f.price.value || !f.qty.value) valid=false;
          rows.push([Number(f.qty.value),Number(f.price.value),Number(f.pt.value)]);
        }
        const v=valid&&estimate(rows);
        item.unit=v?v.unit:null;
        share=v?'入力試算 '+v.count+'冊・支払合計'+yen(v.price):'';
        result.textContent=v?'支払合計 '+yen(v.price)+'（'+v.count+'冊）\n'+v.points.toLocaleString('ja-JP')+'pt還元なら実質 '+yen(v.net)+'\n1冊あたり約'+yen(v.unit):'購入する冊数と価格を確認してください。ポイントは価格以下で入力できます。';
        if (filters.sort) update();
      }
      for (const range of ranges.length?ranges:[[1,1]]) {
        const group=document.createElement('fieldset');
        details.insertBefore(group,result);
        el(group,'legend',ranges.length?label(range):'掲載巻');
        const input=(text,max,initial)=>{
          const input=el(el(group,'label',text),'input');
          Object.assign(input,{type:'number',inputMode:'numeric',min:'0',max:String(max),step:'1',value:initial});
          input.addEventListener('input',calculate);
          return input;
        };
        const max=range[1]-range[0]+1;
        fields.push({qty:input('冊数',max,String(max)),price:input('単価（円）',9999999,''),pt:input('還元（pt）',9999999,'0')});
      }
      const copy=el(box,'button','書名とリンクをコピー');
      copy.type='button';
      const status=el(box,'span');status.setAttribute('role','status');
      const fallback=el(box,'textarea');fallback.hidden=true;fallback.readOnly=true;
      fallback.setAttribute('aria-label','共有用テキスト');
      box.addEventListener('input',()=>{
        copy.textContent=share?'試算額と書名・リンクをコピー':'書名とリンクをコピー';
        status.textContent='';fallback.hidden=true;
      });
      copy.onclick=async()=>{
        const text=[title,share,location.origin+location.pathname+'#'+box.id].filter(Boolean).join('\n');
        try {await navigator.clipboard.writeText(text);status.textContent='コピーしました';}
        catch {fallback.hidden=false;fallback.value=text;fallback.select();status.textContent='選択した文章をコピーしてください';}
      };
    }
    grid.addEventListener('daily-expired', () => {
      for (let i=items.length-1; i>=0; i--)
        if (!items[i].card.isConnected) items.splice(i,1);
      // A filter can refer to an expired publisher. Rebuild controls for survivors.
      bar.remove();
      for (const key of Object.keys(filters)) delete filters[key];
      update();
      buildBar();
    });
    function buildBar() {
      bar.replaceChildren();
      if (items.length<2) return;
      const publishers=[...new Set(items.map(i=>i.meta.publisher).filter(Boolean))];
      if (publishers.length>1) {
        for(const name of ['',...publishers]) {
          const btn=el(bar,'button',name?name+'（'+items.filter(i=>i.meta.publisher===name).length+'）':'すべて');
          btn.type='button';btn.setAttribute('aria-pressed',String(!name));
          btn.onclick=()=>{
            filters.publisher=name;
            for(const b of bar.querySelectorAll('button')) b.setAttribute('aria-pressed',String(b===btn));
            update();
          };
        }
      }
      for(const [key,title,exists] of [
        ['plus','Kindle+対象を除く',items.some(i=>i.meta.plus===true)],
        ['parts','分冊版を除く',items.some(i=>i.meta.edition==='part')],
        ['bundle','合本版を除く',items.some(i=>i.meta.edition==='bundle')],
        ['sort','試算した実質単価が安い順',true]
      ]) {
        if (!exists) continue;
        const l=el(bar,'label'), input=el(l,'input');input.type='checkbox';l.append(title);
        input.onchange=()=>{filters[key]=input.checked;update();};
      }
      count=el(bar,'span');count.setAttribute('role','status');
      grid.before(bar);update();
    }
    buildBar();
  }
  if (/^#book-[A-Z0-9]{10}$/.test(location.hash))
    document.getElementById(location.hash.slice(1))?.closest('article')?.scrollIntoView();
})();
