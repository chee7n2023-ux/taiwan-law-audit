import csv,json,unittest
from pathlib import Path
from datetime import date
import audit as b
import audit_v02 as a
import triage as t
ROOT=Path(__file__).parent
class Parser(unittest.TestCase):
    def test_continuation(self):
        self.assertEqual([r['num'] for r in a.parse('第四百十九條第一項、第四百二十條第一項',0)],['419','420'])
    def test_qualifier(self):
        x=a.parse('第十五條之一第二項第三款',0)[0];self.assertEqual((x['num'],x['para'],x['qualifier']),('15-1',2,'第二項第三款'))
    def test_shared_suffix(self):
        self.assertEqual([r['num'] for r in a.parse('第十四、十五條',0)],['14','15'])
    def test_range(self):
        x=a.parse('第五條至第九條',0);self.assertEqual([(r['num'],r['link']) for r in x],[('5','start'),('9','range')])
        self.assertEqual([(r['num'],r['link']) for r in a.parse('第五至九條',0)],[('5','start'),('9','range')])
    def test_no_false_qualifier_as_article(self):
        self.assertEqual([r['num'] for r in a.parse('第二條第二項、第三項',0)],['2'])
    def test_dates(self):
        self.assertEqual(a.mkdate(('一百零一年','八','八')),None);self.assertEqual(a.mkdate(('一百零一','八','八')),date(2012,8,8));self.assertIsNone(a.mkdate(('一百十四','二','二十九')))
    def test_renames(self):
        self.assertEqual(a.REN.search('（原名稱：舊法；新名稱：新法）').groups(),('舊法','新法'))
    def test_delete_history(self):
        e=a.history({'history':'1.中華民國九十九年二月三日總統令制定公布全文 31 條\n2.中華民國一百零一年八月八日總統令刪\n除公布第 29 條條文'})
        self.assertEqual(t.deletion_event(e,'29')[0],date(2012,8,8));self.assertIsNone(t.deletion_event(e,'28')[0])
class Output(unittest.TestCase):
    def setUp(self):
        p=ROOT/'results';self.p=p;self.s=json.loads((p/'summary.json').read_text());self.c=a.readcsv(p/'candidates.csv');self.o=a.readcsv(p/'observations.csv')
    def test_counts(self):
        self.assertEqual(self.s['candidate_total'],len(self.c));self.assertEqual(self.s['observation_total'],len(self.o));self.assertEqual(len({r['id'] for r in self.c}),len(self.c));self.assertEqual(sum(self.s['candidate_types'].values()),len(self.c))
    def test_baseline(self):
        self.assertEqual(self.s['baseline_count'],self.s['retained']+self.s['baseline_not_reproduced']);self.assertEqual(self.s['new']+self.s['retained'],len(self.c));self.assertEqual(len({r['baseline_id'] for r in self.c if r['baseline_id']}),self.s['retained'])
    def test_reference_totals(self):
        refs=a.readcsv(self.p/'references.csv');self.assertEqual(len(refs),self.s['reference_rows']);self.assertEqual(sum(r['mode']!='range_interior' for r in refs),self.s['counts']['explicit_refs']);self.assertEqual(sum(r['mode']=='range_interior' for r in refs),self.s['counts']['range_interior_refs'])
    def test_real_positive(self):
        x=next(r for r in self.c if r['source_name']=='人體生物資料庫管理條例' and r['source_article']=='第 25 條' and r['target_article']=='29');self.assertEqual(x['kind'],'self_deleted_article')
        y=next(r for r in a.readcsv(self.p/'triaged_references.csv') if r['id']==x['id']);self.assertEqual(y['target_deletion_publication'],'2012-08-08')
    def test_known_scope_negative(self):
        x=next(r for r in a.readcsv(self.p/'triaged_references.csv') if r['source_name']=='傳染病防治法施行細則' and r['source_article']=='第 15 條' and r['target_article']=='50');self.assertEqual(x['review_class'],'scope_unresolved')
    def test_grammar_negative(self):
        x=next(r for r in a.readcsv(self.p/'triaged_observations.csv') if r['source_name']=='證券投資信託及顧問法' and r['matched_text']=='應應');self.assertEqual(x['review_class'],'normal_word_boundary')
    def test_observation_not_combined(self):
        self.assertFalse(any(r['kind']=='paragraph_layout_mismatch' for r in self.c));self.assertEqual(len(a.readcsv(self.p/'triaged_observations.csv')),len(self.o))
if __name__=='__main__':unittest.main()
