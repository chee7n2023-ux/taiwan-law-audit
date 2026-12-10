import collections, json, unittest
from pathlib import Path
from workbench.engine import chinese_int,parse_tier,matches,boundaries,diff_snapshots,stable_id
P=Path(__file__).parent
D=json.loads((P/'workbench-data.json').read_text())
class EngineTests(unittest.TestCase):
 def test_numbers(self):
  self.assertEqual(chinese_int('一億二千三百四十五萬六千七百八十九'),123456789)
  self.assertEqual(chinese_int('五百萬'),5000000)
  self.assertRaises(ValueError,chinese_int,'一點五萬')
 def test_open_bounds(self):
  a=parse_tier('一、裝置容量在五百瓩以上未滿二千瓩者：每件新臺幣四萬元。')
  self.assertEqual((a['lo'],a['hi'],a['fee']),(500,1999,40000))
 def test_reject_unsupported(self):
  self.assertIsNone(parse_tier('一、營業額五百萬元以上者：按百分之一計算。'))
 def test_gap_overlap(self):
  a=[{'lo':0,'hi':9,'fee':10},{'lo':11,'hi':19,'fee':20},{'lo':19,'hi':None,'fee':30}]
  self.assertEqual([(x['x'],x['kind']) for x in boundaries(a) if x['kind'] in ('gap','overlap')],[(10,'gap'),(19,'overlap')])
 def test_snapshot_diff(self):
  def s(date,arts,complete=False):return {'schema':'tw-law-snapshot-v1','snapshot':date,'complete':complete,'laws':{'A':{'name':'test','status':'','articles':arts}}}
  def a(text,deleted=False):return {'label':'第1條','text':text,'deleted':deleted}
  old=s('2020-01-01',{'1':a('甲'),'2':a('乙')});new=s('2021-01-01',{'1':a('丙'),'2':a('刪除',True),'3':a('丁')})
  self.assertEqual([r['kind'] for r in diff_snapshots(old,new)['changes']],['article_text_changed','article_marked_deleted','article_added'])
  self.assertRaises(ValueError,diff_snapshots,new,old)
 def test_partial_scope(self):
  a={'schema':'tw-law-snapshot-v1','snapshot':'2020-01-01','complete':False,'laws':{'A':{'name':'a','status':'','articles':{}}}};z={'schema':'tw-law-snapshot-v1','snapshot':'2021-01-01','complete':True,'laws':{}}
  self.assertEqual(diff_snapshots(a,z)['changes'],[])
 def test_counts(self):
  self.assertEqual((len(D['cases']),len(D['edges']),len(D['laws'])),(1101,65314,11809));self.assertEqual(sum(map(len,D['histories'].values())),49995)
  self.assertEqual(len(set(r['stable_id'] for r in D['cases'])),1101)
  self.assertTrue(all(r['stable_id']==stable_id(r) and len(r['evidence_hash'])==64 and r['original_text'] for r in D['cases']))
 def test_real_impact(self):
  edges=[r for r in D['edges'] if r[2]=='G0340107' and r[3]=='10' and r[0]!=r[2] and r[5] in ('named','historical_title')]
  self.assertEqual(len({(r[0],r[1]) for r in edges}),348)
  self.assertEqual(len({r[0] for r in edges}),348)
 def test_real_fee_models(self):
  m=D['models'][0];self.assertEqual(sorted(t['fee'] for t in matches(m['tiers'],5000000)),[10000,20000]);self.assertEqual([t['fee'] for t in matches(m['tiers'],4999999)],[10000]);self.assertEqual([t['fee'] for t in matches(m['tiers'],5000001)],[20000])
  t=D['models'][1]['tiers'];self.assertEqual([x['fee'] for x in matches(t,499)],[10000]);self.assertEqual([x['fee'] for x in matches(t,500)],[40000])
 def test_version_example(self):
  x=D['version_example'];self.assertIn('強迫入學',x['old']);self.assertIn('主管機關',x['new']);self.assertIn('強迫入學',x['moved']);self.assertTrue(any(d=='2023-06-21' for d,_ in D['histories'][x['code']]))
if __name__=='__main__':unittest.main()
