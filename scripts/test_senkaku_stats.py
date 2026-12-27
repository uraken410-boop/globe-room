# 尖閣の比較の試験：python3 scripts/test_senkaku_stats.py
import datetime as dt,os,sys,unittest
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import senkaku_stats as s
def make(a,b,f):
  h={};d=dt.date.fromisoformat(a)
  while d<=dt.date.fromisoformat(b):
    v=f(d)
    if v:h.setdefault(d.isoformat()[:7],[]).append([d.day,*v])
    d+=dt.timedelta(1)
  return h
class T(unittest.TestCase):
  def test_same(self):   # ずっと同じなら「ふつう」。30日の合計が合う
    r=s.stats(make('2022-01-01','2026-12-24',lambda d:[4]),'2026-12-24',{})
    self.assertEqual(r['d30'],[[30,120,0]]*3);self.assertEqual(r['mon'],[[24,96,0],[24,96,0]]);self.assertEqual(r['lv'],[0,0,0]);self.assertEqual(r['sw']['n'],0);self.assertIsNone(r['sw']['gap'])
  def test_more(self):   # 直近30日だけ領海侵入が多い
    r=s.stats(make('2022-01-01','2026-12-24',lambda d:[4,2] if d>dt.date(2026,12,14) else [4]),'2026-12-24',{});self.assertEqual(r['d30'][0][2],10);self.assertEqual(r['lv'],[0,0,1])
  def test_few(self):    # 記録が少なければ、まだ言えない
    self.assertEqual(s.stats(make('2026-08-01','2026-12-24',lambda d:[4]),'2026-12-24',{})['lv'],[None]*3)
  def test_swap(self):   # 月の1日に倍になる
    r=s.stats(make('2024-01-01','2026-12-24',lambda d:[8] if d.day==1 else [4]),'2026-12-24',{})['sw'];self.assertEqual(r['first'],r['n']);self.assertEqual(r['last'][-1],'2026-12-01');self.assertIn(r['gap'][1],(30,31))
  def test_wave(self):   # 区分と、表より後の日を数えないこと
    w={'2026-12-20':1.9,'2026-12-21':2.0,'2026-12-22':5.9,'2026-12-23':6.0,'2026-12-24':None,'2026-12-25':1.0}
    r=s.stats(make('2026-01-01','2026-12-24',lambda d:None if d.day==23 else [4]),'2026-12-24',w)['wv'];self.assertEqual(r['b'],[[1,0,0],[1,0,0],[1,0,0],[1,1,0]])
  def test_leap(self):self.assertEqual(s.stats(make('2020-01-01','2024-02-29',lambda d:[4]),'2024-02-29',{})['d30'][2][0],30)
unittest.main()
