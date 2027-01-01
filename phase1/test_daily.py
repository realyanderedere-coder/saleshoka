import json
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from render import PAGES, EMPTY, CTA, date, generate, validate_pair


class DailyTests(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads(Path('phase1/config.json').read_text(encoding='utf8'))
        self.cfg['offers'] = []
        self.cfg['daily'] = [dict(asin='B000000001', title='試験', author='著者', publisher='版元',
            volume=1, base=979, price=44, points=None, checked_at='2027-01-01T03:00:00Z',
            end_date='2027-01-04', end_time=None, source_url='https://example.org/',
            verified=True, publish=True, topic='漫画', reason='選評')]
        self.now = date('2027-01-04T14:59:59Z')

    def pages(self):
        out = []
        for path in PAGES:
            src = Path(path).read_text(encoding='utf8')
            page, ids = generate(src, self.cfg, self.now, path==PAGES[0])
            self.assertEqual(generate(page,self.cfg,self.now,path==PAGES[0]), (page,ids))
            out.append(page)
        validate_pair(out)
        return out

    def test_boundary(self):
        pages = self.pages()
        for page in pages:
            self.assertIn('95.5%OFF',page)
            self.assertIn('終了時刻未確認',page)
            self.assertIn('ポイント未確認',page)
            self.assertNotIn('B07WR88J1Y',page)
            self.assertEqual(CTA.findall(page),['B000000001'])
        self.now = date('2027-01-04T15:00:00Z')
        for page in self.pages():
            self.assertIn(EMPTY,page)
            self.assertNotIn('44円',page)
            self.assertNotIn('B000000001',page)

    def test_clock(self):
        self.cfg['daily'][0]['end_time']='19:00'
        self.now=date('2027-01-04T18:59:59+09:00')
        self.assertIn('購入44円', self.pages()[0])
        self.now=date('2027-01-04T19:00:00+09:00')
        self.assertIn(EMPTY,self.pages()[0])

    def test_empty_and_removed(self):
        self.cfg['daily'][0]['publish']=False
        self.assertNotIn('B000000001',self.pages()[0])
        self.cfg['daily']=[]
        for page in self.pages():
            self.assertIn(EMPTY,page)

    def test_unknown(self):
        row=self.cfg['daily'][0]
        for key in ('price','verified','checked_at','end_date','source_url'):
            self.cfg['daily']=[dict(row,**{key:None})]
            for page in self.pages():
                self.assertIn('確認待ち',page)
                self.assertFalse(CTA.findall(page))
        self.cfg['daily']=[dict(row,price=0,points=0)]
        self.assertIn('購入0円',self.pages()[0])
        self.assertIn('0ポイント',self.pages()[1])

    def test_bad_records(self):
        row=self.cfg['daily'][0]
        for change in [dict(price=-1),dict(price=True),dict(price=980),dict(base=0),
                       dict(discount=95),dict(end_date='2026-12-30'),dict(end_time='25:00')]:
            self.cfg['daily']=[dict(row,**change)]
            with self.assertRaises(ValueError):
                self.pages()
        self.cfg['daily']=[row,row]
        with self.assertRaises(ValueError):
            self.pages()

    def test_stale_shell(self):
        page=self.pages()[0].replace('</main>', '<p>購入99円</p></main>')
        with self.assertRaises(ValueError):
            generate(page,self.cfg,self.now,True)

    def test_drift(self):
        a,b=self.pages()
        for old,new in [('44円','45円'),('saleshoka-22','wrong'),('2027/01/04','2027/01/03'),
                        ('B000000001','B000000002')]:
            with self.assertRaises(ValueError):
                validate_pair([a,b.replace(old,new)])

    def test_seo(self):
        urls=[n.text for n in ET.parse('public/sitemap.xml').iterfind('.//{*}loc')]
        self.assertEqual(len(urls),len(set(urls)))
        url='https://saleshoka.saleshoka.workers.dev/series/historie'
        self.assertIn(url,urls)
        series=Path('public/series/historie.html').read_text(encoding='utf8')
        self.assertIn('rel="canonical" href="'+url+'"',series)
        self.assertEqual(series.count('<h1>'),1)
        self.assertIn('現在の販売価格ではありません',series)
        for shelf in ('history','sf','completed-manga','low-price'):
            s=Path('public/features/'+shelf+'.html').read_text(encoding='utf8')
            self.assertEqual(s.count('href="/sales/current"'),1)
            if shelf=='history':
                self.assertIn('href="/series/historie"',s)
