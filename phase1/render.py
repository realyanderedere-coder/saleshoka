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

DAILY = re.compile(r'<!--daily-->.*?<!--/daily-->', re.S)
EMPTY = '現在、掲載条件を確認できたセールはありません。最新の価格は販売元でご確認ください。'


def daily(rows, now, home):
    seen = set()
    cards = []
    pending = False
    for row in rows:
        asin = row['asin']
        if not re.fullmatch('[A-Z0-9]{10}', asin) or asin in seen:
            raise ValueError('Invalid or duplicate ASIN')
        seen.add(asin)
        if row.get('publish') is not True:
            continue
        for key in ('price', 'base', 'points', 'volume'):
            value = row.get(key)
            if value is not None and (type(value) is not int or value < 0):
                raise ValueError('Invalid '+key)
        if not row.get('volume') or row.get('base') == 0:
            raise ValueError('Invalid volume or base')
        if row.get('end_time') and not row.get('end_date'):
            raise ValueError('Missing end date')
        if not row.get('end_date'):
            pending = True
            continue
        day = datetime.strptime(row['end_date'], '%Y-%m-%d').replace(tzinfo=JST)
        clock = row.get('end_time')
        end = (datetime.strptime(row['end_date']+' '+clock, '%Y-%m-%d %H:%M').replace(tzinfo=JST)
               if clock else day+timedelta(days=1))
        checked = date(row['checked_at']) if row.get('checked_at') else None
        if checked and (checked >= end or checked > now):
            raise ValueError('Invalid observation time')
        if now >= end:
            continue
        source = urlsplit(row.get('source_url') or '')
        if (row.get('verified') is not True or row.get('price') is None or not checked
                or source.scheme != 'https' or not source.hostname or 'tag' in parse_qs(source.query)):
            pending = True
            continue
        if row.get('source_updated_at') and date(row['source_updated_at']) > checked:
            raise ValueError('Source postdates check')
        price, base = row['price'], row.get('base')
        if base is not None and price > base:
            raise ValueError('Price exceeds base')
        rate = round(100*(base-price)/base, 1) if base else None
        if row.get('discount', rate) != rate:
            raise ValueError('Discount mismatch')
        compare = f'比較価格{base}円・約{rate:.1f}%OFF' if base else '比較価格未確認'
        points = 'ポイント未確認' if row.get('points') is None else str(row['points'])+'ポイント'
        until = day.strftime('%Y/%m/%d') + (' '+clock+' JST' if clock else '（終了時刻未確認）')
        art, topic, body, by, desc, button = (
            ('book-art','topic','book-info','author','reason','action') if home
            else ('art','genre','body','byline','blurb','button'))
        info = dict(row.get('compare') or {})
        if info and (not info.get('source_url') or info.get('through','') < now.date().isoformat()):
            info = {}
        info['publisher'] = row['publisher']
        meta = escape(json.dumps(info,ensure_ascii=False))
        title = escape(row['title']) + f' 第{row["volume"]}巻'
        series = '<p><a href="/series/historie"><u>作品紹介とセール履歴</u></a></p>' if asin=='B009KYCHCG' else ''
        cards.append(f'''<template data-until="{end.isoformat()}">
<article class="book daily"><div class="{art}" style="height:auto"><span class="{topic}">{escape(row['topic'])}</span></div>
<div class="{body}"><h3>{title}</h3><div class="{by}">{escape(row['author'])}／{escape(row['publisher'])}</div>
<p class="{desc}">{escape(row['reason'])}</p>
<div class="price-row"><strong class="price">Kindle版 購入{price}円</strong></div>
<p class="price-note">{compare}・{points}<br>フェア終了日 {until}<br>
<a href="{escape(row['source_url'])}"><u>フェア情報</u></a>を確認 {checked:%Y/%m/%d %H:%M} JST</p>
{series}<a class="{button}" href="https://www.amazon.co.jp/dp/{asin}?tag=saleshoka-22" target="_blank" rel="sponsored nofollow noopener">第{row['volume']}巻を確認</a>
<div hidden id="book-{asin}" data-compare="{meta}"></div></div></article>
</template>''')
    note = '<p>価格・掲載条件の確認待ちのため、掲載を保留している作品があります。</p>' if pending else ''
    if not cards:
        return note+'<p>'+EMPTY+'</p>'
    return (note+'<p data-empty>掲載条件を確認できません。価格は販売元でご確認ください。</p>'
            +'<div class="book-grid" data-daily>'+ '\n'.join(cards)+'</div>'
            +'<script defer src="/daily.js"></script>')


def generate(src, cfg, now, home):
    if len(DAILY.findall(src)) != 1:
        raise ValueError('Missing or duplicate daily slot')
    shell = DAILY.sub('<!--daily--><!--/daily-->', src)
    if 'amazon.co.jp/dp/' in shell or CARD.search(shell) or re.search(r'購入[0-9,]+円|Kindle版[0-9,]+円', shell):
        raise ValueError('Book outside managed slot')
    out, _ = render(shell, cfg, now)
    body = daily(cfg['daily'], now, home)
    ids = CTA.findall(body)
    if len(ids) != body.count('<article ') or len(ids) != len(set(ids)):
        raise ValueError('Invalid daily CTA')
    if ids:
        out = out.replace('</head>',block('<link rel="stylesheet" href="/compare.css">')+'</head>')
        body += '<script defer src="/compare.js"></script>'
    result = out.replace('<!--/daily-->',body+'<!--/daily-->')
    return result, {m[1]:hashlib.sha256(m[0].encode()).hexdigest()
                    for m in re.finditer(r'<article class="book daily">.*?/dp/([A-Z0-9]{10}).*?</article>', body, re.S)}


def validate_pair(pages):
    signatures = []
    for page in pages:
        cards = re.findall(r'<template data-until="([^"]+)">(.*?)</template>',page,re.S)
        signature = []
        for until, card in cards:
            links = CTA.findall(card)
            if len(links)!=1 or 'rel="sponsored nofollow noopener"' not in card:
                raise ValueError('Invalid daily CTA or tag')
            signature.append((links[0], until, re.sub('<[^>]+>', '', card)))
        if len(signature)!=page.count('<article class="book daily">'):
            raise ValueError('Unmanaged daily card')
        signatures.append(signature)
    if signatures[0] != signatures[1]:
        raise ValueError('Daily content mismatch')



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
        out,ids=generate(src,cfg,now,p==PAGES[0])
        results[p]=(out,ids)
        print(p,ids if args.hashes else len(ids))
    validate_pair([results[p][0] for p in PAGES])
    if cfg.get('cards') or json.loads(Path('data/phase-a.json').read_text(encoding='utf8')):
        raise ValueError('Legacy references: migrate active books to config.daily')
    if args.apply:
        for p,(out,_) in results.items():
            Path(p).write_text(out,encoding='utf8',newline='\n')
if __name__=='__main__':
    main()
