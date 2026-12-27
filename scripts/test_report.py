# 日報の試験：python3 scripts/test_report.py
import datetime as dt,os,sys,tempfile,json,unittest
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import report as r
U='https://example.jp/a';N=dt.datetime(2026,12,10,12,tzinfo=r.Z)
def data(**k):
  o=tempfile.mkdtemp();F=lambda no,s,c='DDG',n='中国':dict(nation=n,no=no,cls='級',kind='駆逐艦',code=c,name='',s=s)
  live=dict(events=[],fleet=[F('101',[dict(t='2026-12-08',route='miyako',dir=1,url=U),dict(t='2026-11-01',route='miyako',dir=-1,url=U),dict(t='2026-10-05',route='soya',dir=1,url=U)]),F('102',[dict(t='2026-12-08',route='miyako',dir=1,url=U)]),F('9',[dict(t='2026-12-08',route='senkaku',dir=1,url=U)],'海警'),F('183',[dict(t='2026-12-08',route='miyako',dir=1,url=U)],'DDH','日本')])
  sk=dict(asof='2026-12-08',url=U,h={'2026-11':[[i,4] for i in range(1,31)],'2026-12':[[i,4] for i in range(1,8)]+[[8,4,2]]},y=[dict(d='2026-12-09',n=3,s=['2501'],w='2026-12-09T20:00:00+09:00',u=U)])
  for n,v in {**dict(live=live,senkaku=sk,pla=dict(tw=[[(dt.date(2026,11,1)+dt.timedelta(i)).isoformat(),i%7,0,5,1,U] for i in range(39)],jp=[],cg={}),more={}),**k}.items():json.dump(v,open(f'{o}/{n}.json','w'))
  return o
class T(unittest.TestCase):
  def setUp(s):s.o=data();s.d=r.Data(s.o);s.m=r.model(s.d,dt.date(2026,12,10),N)
  def test_only_cn_ru(s):   # 自衛隊の船や海警の印が、艦船の一覧に入らない
    s.assertEqual({x['no'] for x in s.d.F},{'101','102'});s.assertNotIn('183',json.dumps(s.m,ensure_ascii=False))
  def test_unknown_is_not_zero(s):   # 発表のない日を0隻と書かない
    s.assertIsNone(s.d.senk(dt.date(2026,12,10)));s.assertEqual(s.d.senk(dt.date(2026,12,9)),3);s.assertEqual(s.d.run(dt.date(2026,12,9)),39);s.assertIn('（12/9）',s.m['slides'][0]['points'][0])
  def test_compare(s):
    q=next(x for x in s.m['slides'] if x['k']=='map2');s.assertEqual(q['rows'][0],['艦船の数','2隻','1隻']);s.assertIn(['沖縄本島と宮古島の間','2回','1回'],q['rows'])
  def test_past(s):   # 過去の日付の日報に、あとの日の記録が混ざらない
    m=r.model(s.d,dt.date(2026,11,5),N);s.assertNotIn('102',json.dumps(m,ensure_ascii=False));s.assertNotIn('12/8',json.dumps(m['slides'][:7],ensure_ascii=False))
  def test_files(s):
    import openpyxl;from pptx import Presentation
    json.dump({'p':[]},open(s.o+'/coast.json','w'));m=r.make(s.d,dt.date(2026,12,10),s.o+'/report',N,[]);s.assertEqual(len(Presentation(s.o+'/report/2026-12-10.pptx').slides),len(m['slides']))
    w=openpyxl.load_workbook(s.o+'/report/2026-12-10.xlsx',data_only=True)['比較'];s.assertEqual(w['B3'].value.date(),dt.date(2026,12,9));s.assertEqual([w.cell(6,c).value for c in(2,3)],[3,4])
  def test_gap(s):   # 数のない日を0と描かない
    d=json.load(open(s.o+'/pla.json'));d['tw'][-3][1]=None;q=next(x for x in r.model(r.Data(data(pla=d)),dt.date(2026,12,10),N)['slides'] if x['title'].startswith('台湾'));s.assertIsNone(q['chart']['series'][0][1][-3]);s.assertIn('途切れ',q['note'])
  def test_empty(s):
    o=tempfile.mkdtemp();m=r.model(r.Data(o),dt.date(2026,12,10),N);s.assertTrue(m['slides'])
unittest.main()
