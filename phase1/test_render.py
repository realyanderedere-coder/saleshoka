from render import *
import unittest

class Test(unittest.TestCase):
    def setUp(self):
        self.c=json.loads(Path('phase1/config.json').read_text(encoding='utf8'))
        self.n=date('2026-12-17T05:00:00+09:00')
        self.a=dict(service='kindle',verified=True,checked_at=self.n.isoformat(),
            start=self.n.isoformat(),end_exclusive=(self.n+timedelta(hours=2)).isoformat(),
            headline='TEST',terms='TEST',source_url='https://example.org',
            url='https://www.amazon.co.jp/test?tag=saleshoka-22')
        self.c['offers']=[self.a]
    def test_pages(self):
        for p in PAGES:
            src=MARK.sub('',Path(p).read_text(encoding='utf8'))
            out,ids=render(src,self.c,self.n)
            self.assertEqual(render(out,self.c,self.n)[0],out)
            self.assertEqual(MARK.sub('',out),src)
            self.assertIn('Kindle+（旧Kindle Unlimited）',out)
            for asin,h in ids.items():
                if h in self.c['cards'].get(asin,{}).get('hashes',[]):
                    self.assertIn('<time datetime=',out)
            changed=out.replace('<h3>','<h3>TEST')
            self.assertNotIn('<time datetime=',render(changed,self.c,self.n)[0])
    def test_count_and_expiry(self):
        for count in range(4):
            cards=''.join(f'<article class="book"><a href="https://www.amazon.co.jp/dp/B00000000{i}?tag=saleshoka-22">確認</a></article>' for i in range(count))
            src='<main>'+cards+'<article class="book">終了</article></main>'
            out,ids=render(src,self.c,self.n)
            self.assertEqual(len(ids),count)
            self.assertEqual(MARK.sub('',out),src)
            self.assertNotIn('23:59',out)
    def test_window(self):
        self.assertFalse(banner(self.c,self.n-timedelta(seconds=1)))
        self.assertFalse(banner(self.c,self.n+timedelta(hours=2)))
        self.a['end_exclusive']=(self.n+timedelta(days=3)).isoformat()
        self.assertFalse(banner(self.c,self.n+timedelta(days=1)))
        self.a['verified']=False
        self.assertFalse(banner(self.c,self.n))
    def test_bad_link(self):
        self.a['url']='https://example.org/?tag=saleshoka-22'
        with self.assertRaises(ValueError): banner(self.c,self.n)
    def test_stamp(self):
        self.assertFalse(stamp(None,self.n))
        item=dict(source='A&B',fetched_at='2026-12-16T16:01:00Z',points='limited')
        s=stamp(item,self.n)
        for part in ['A&amp;B','期間限定','2026/12/17 01:01 JST','確認']:
            self.assertIn(part,s)
        with self.assertRaises(ValueError):stamp(item,self.n-timedelta(days=1))
    def test_audible(self):
        self.a['service']='audible'
        self.assertIn('Audible',banner(self.c,self.n))
if __name__=='__main__': unittest.main()
