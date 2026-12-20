"""Run from the repository root. Only --apply writes generated HTML."""
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import hashlib, json, re, argparse

JST = timezone(timedelta(hours=9))
PAGES = ('public/index.html','public/sales/current.html')
CARD = re.compile(r'<article class="book"[^>]*>.*?</article>',re.S)
CTA = re.compile(r'<a\b[^>]*href="https://www\.amazon\.co\.jp/dp/([A-Z0-9]{10})\?tag=saleshoka-22"[^>]*>')
MARK = re.compile(r'<!--phase1-->.*?<!--/phase1-->',re.S)
def block(s):
    return '<!--phase1-->'+s+'<!--/phase1-->' if s else ''

def date(s):
    d = datetime.fromisoformat(s)
    if d.utcoffset() is None:
        raise ValueError('UTC offset required')
    return d.astimezone(JST)

def stamp(item,now):
    if not item:
        return ''
    d = date(item.get('fetched_at') or item['source_updated_at'])
    if d > now:
        raise ValueError('Future observation')
    label = '価格・還元情報' if item.get('points') else '価格'
    label += '確認' if item.get('fetched_at') else 'の参照元更新'
    note = ''
    if item.get('points') == 'limited':
        note = ' 期間限定ポイントの有効期限・付与条件はAmazonでご確認ください。'
    return block(f'<p class="price-note"><small>{label}　<time datetime="{d.isoformat()}">{d:%Y/%m/%d %H:%M} JST</time>（{escape(item["source"])}）{note}</small></p>')

def banner(cfg,now):
    names={'kindle':cfg['kindle_name'],'audible':'Audible'}
    rows=[]
    for offer in cfg['offers']:
        if offer.get('verified') is not True:
            continue
        start,end,checked=map(date,(offer['start'],offer['end_exclusive'],offer['checked_at']))
        if not (start <= now < end and now-timedelta(hours=24)<checked<=now):
            continue
        u=urlsplit(offer['url'])
        if (u.scheme!='https' or u.netloc!='www.amazon.co.jp' or
            parse_qs(u.query).get('tag')!=['saleshoka-22'] or not u.path.strip('/')):
            raise ValueError('Invalid campaign CTA')
        if not all(offer[k].strip() for k in ('terms','source_url','headline')):
            raise ValueError('Missing campaign details')
        name=escape(names[offer['service']])
        until=min(end,checked+timedelta(hours=24))
        rows.append(f'<aside hidden data-promo-end="{until.isoformat()}" class="wrap"><p><strong>広告｜{name}　{escape(offer["headline"])}</strong>　{escape(offer["terms"])} <a href="{escape(offer["url"])}" target="_blank" rel="sponsored nofollow noopener">Amazonで適用条件を確認</a></p></aside>')
    return block(''.join(rows)+'<script defer src="/phase1-expiry.js"></script>') if rows else ''

def render(src,cfg,now):
    src=MARK.sub('',src)
    # Only update text and metadata explicitly marked for this service.
    name=escape(cfg['kindle_name'])
    src=re.sub(r'(<span data-kindle-name>)[^<]*(</span>)',lambda m:m[1]+name+m[2],src)
    src=re.sub(r'(<meta data-kindle-name\b[^>]*?content=")[^"]*(")',lambda m:m[1]+name+m[2],src)
    ids={}
    def card(m):
        s=m[0]
        # Keep the primary ASIN unique. Allow one verified set in the generated block.
        primary = re.sub(r'<!--phase-a-->.*?<!--/phase-a-->', '', s, flags=re.S)
        links=list(CTA.finditer(primary))
        all_links=list(CTA.finditer(s))
        if len(all_links) != len(links):
            if (len(links)!=1 or len(all_links)!=2 or all_links[0][1]!=links[0][1]
                    or all_links[1][1]==links[0][1] or not s[all_links[1].end():].startswith('全巻セットを確認</a>')):
                raise ValueError('Invalid set CTA')
        links=all_links[:len(links)]
        if not links and '終了' in s and 'amazon.co.jp/' not in s:
            return s
        if len(links)!=1:
            raise ValueError('Check book CTA structure')
        link=links[0]
        asin=link[1]
        if asin in ids:
            raise ValueError('Duplicate ASIN')
        ids[asin]=hashlib.sha256(s.encode()).hexdigest()
        record=cfg['cards'].get(asin)
        if record and ids[asin] not in record['hashes']:
            record=None
        pos=link.start()
        meta=dict((record or {}).get('compare',{}))
        if meta.get('through','') < now.date().isoformat():
            meta={}
        data=escape(json.dumps(meta,ensure_ascii=False))
        tools=block(f'<div hidden id="book-{asin}" data-compare="{data}"></div>')
        end=s.index('</a>',pos)+4
        return s[:pos]+stamp(record,now)+s[pos:end]+tools+s[end:]
    out=CARD.sub(card,src)
    if out.count('</main>')!=1:
        raise ValueError('Review template before rendering')
    if ids:
        out=out.replace('</head>',block('<link rel="stylesheet" href="/compare.css"><script defer src="/compare.js"></script>')+'</head>')
    return out.replace('</main>',banner(cfg,now)+'</main>'),ids

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--apply',action='store_true')
    cli.add_argument('--hashes',action='store_true')
    args=cli.parse_args()
    cfg=json.loads(Path('phase1/config.json').read_text(encoding='utf8'))
    now=datetime.now(JST)
    results={}
    for p in PAGES:
        src=Path(p).read_text(encoding='utf8')
        out,ids=render(src,cfg,now)
        results[p]=(out,ids)
        print(p,ids if args.hashes else len(ids))
    if set(results[PAGES[0]][1])!=set(results[PAGES[1]][1]):
        raise ValueError('ASIN mismatch')
    for p,(out,ids) in results.items():
        for asin,h in ids.items():
            if h not in cfg['cards'].get(asin,{}).get('hashes',[]):
                print('::warning::No matching observation for '+asin+' in '+p)
    if args.apply:
        for p,(out,_) in results.items():
            Path(p).write_text(out,encoding='utf8',newline='\n')
if __name__=='__main__':
    main()
