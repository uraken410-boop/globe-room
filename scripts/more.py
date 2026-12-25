# 使い方: python3 more.py more.json  台湾周辺の毎日の数（台湾国防部の発表、国立中山大学の集計）と、公開されている短波受信機（KiwiSDR）の場所を書き換える。標準のPythonとcurlだけで動く
import json,subprocess,sys,re,os,csv,io,datetime as dt
p=sys.argv[1];L=json.load(open(p)) if os.path.exists(p) else {}
g=lambda u:subprocess.run(['curl','-s','-f','-L','-m','60','--retry','2','-A','Mozilla/5.0 (personal dashboard)',u],capture_output=True,check=True).stdout.decode('utf-8-sig','replace')
now=dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
def taiwan():
  b=now.date();a=b-dt.timedelta(days=90);R=list(csv.reader(io.StringIO(g(f'https://ips.nsysu.edu.tw/explore/strait/data/csv/{a}-to-{b}'))));V=[]
  H=next(i for i,r in enumerate(R) if any(re.match(r'\d{4}[-/]\d',c) for c in r))
  for r in R[H:]:
    m=re.match(r'(\d{4})[-/](\d+)[-/](\d+)',r[0]) if r else None
    if m:
      n=[int(re.sub(r'\D','',c) or 0) for c in r[1:]];V.append([f'{m[1]}-{int(m[2]):02}-{int(m[3]):02}']+n[:5])
  V.sort();assert len(V)>30;L['taiwan']={'head':R[H-1],'rows':V,'src':'台湾国防部の発表、国立中山大学 政治学研究所の集計','url':'https://ips.nsysu.edu.tw/explore/strait'}
for f in (taiwan,):
  try:f();print(f.__name__,'ok')
  except Exception as e:print(f.__name__,'failed',repr(e)[:200])
L.pop('sdr',None);L['updated']=now.replace(microsecond=0).isoformat();json.dump(L,open(p,'w'),ensure_ascii=False,separators=(',',':'))
