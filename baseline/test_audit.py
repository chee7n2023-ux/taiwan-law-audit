import unittest
from datetime import date
import audit

class AuditTests(unittest.TestCase):
    def test_numbers(self):
        for a,b in [('第 27-1 條','27-1'),('第二十七條之一','27-1'),('第 一百零一 條','101'),('第１２條','12'),('第兩百零一條','201'),('4','4')]:
            self.assertEqual(audit.key(a),b)
    def test_article_parsing(self):
        for text,expected in [('第二十七條之一第一項','27-1'),('第十四、十五條','14,15'),('第十四條、第十五條及第十五條之一','14,15,15-1'),('第五條至第九條','5,9'),('第三條第六項','3')]:
            self.assertEqual(','.join(n for n,*_ in audit.parse_art(text,0)),expected)
    def test_nested_title(self):
        m=audit.Matcher(['民法','民法總則施行法','法'])
        self.assertEqual([w for _,_,w in m.matches('依民法總則施行法第一條及民法第二條')],['民法總則施行法','民法'])
    def test_dates(self):
        for s,invalid in [('四月三十一日',True),('民國一百一十三年二月二十九日',False),('民國一百一十四年二月二十九日',True),('二月二十九日',False),('六月三十日',False)]:
            self.assertEqual(audit.check_date(audit.DATE.fullmatch(s)),invalid)
    def test_deleted(self):
        self.assertTrue(audit.DELETED.fullmatch(audit.norm('（刪除）\n')))
        self.assertFalse(audit.DELETED.fullmatch(audit.norm('刪除前規定適用之。')))
    def test_snapshot(self):
        # Verify saved counts and candidate uniqueness without rerunning the full scan.
        import csv,json,pathlib
        p=pathlib.Path(__file__).parent/'results'
        s=json.loads((p/'summary.json').read_text())
        with (p/'candidates.csv').open(encoding='utf-8-sig') as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(s['candidate_total'],len(rows)); self.assertEqual(len(rows),len({x['id'] for x in rows}))
        self.assertEqual(sum(s['candidate_types'].values()),len(rows)); self.assertEqual(sum(s['reference_resolution'].values()),s['counts']['explicit_named_article_refs']+s['counts']['resolved_shorthand_article_refs'])
        self.assertEqual(len({(r['source_code'],r['source_article']) for r in rows}),s['distinct_candidate_source_records'])
        self.assertTrue(all(r['source_status']=='未標廢止' for r in rows))
        self.assertFalse(any(r['source_name']=='政府採購法施行細則' and r['target_name']=='政府採購法施行細則' and r['matched_text']=='本法第四十條' for r in rows))
if __name__=='__main__': unittest.main()
