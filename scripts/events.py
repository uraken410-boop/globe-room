# 世界の出来事の地図：GDELTが報道から機械で取り出した、場所つきの記録（24時間）を集計する
import collections,concurrent.futures as cf,csv,datetime as dt,io,json,os,re,sys,urllib.parse as Q,urllib.request as U,zipfile
p=sys.argv[1];C=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','cache','ev.json');Z=dt.timezone(dt.timedelta(hours=9));now=dt.datetime.now(Z);csv.field_size_limit(10**7)
B='https://storage.googleapis.com/data.gdeltproject.org/gdeltv2/';get=lambda u:U.urlopen(U.Request(u,headers={'User-Agent':'globe-room (personal dashboard)'}),timeout=40).read()
S=json.load(open(C)) if os.path.exists(C) else {}
def kind(c):
  if c.startswith('14'):return 'p'
  if c[:3] in('190','193','194','195','196') or c.startswith('20'):return 'f'
  if c[:3] in('042','043','045','046','050','051','052','057') or c.startswith('06'):return 'd'
  if c.startswith('07'):return 'a'
def one(k):
  try:z=zipfile.ZipFile(io.BytesIO(get(f'{B}{k}.export.CSV.zip')));t=z.read(z.namelist()[0]).decode('utf8','replace')
  except Exception:return k,None
  G={}
  for r in csv.reader(io.StringIO(t),delimiter='\t',quoting=csv.QUOTE_NONE):
    if len(r)<61 or r[51] not in('3','4') or not r[60].startswith('http'):continue   # 町の名前まで分かるものだけ
    y=kind(r[26])
    if y:
      try:a=f"{y}|{float(r[56]):.1f}|{float(r[57]):.1f}"
      except ValueError:continue
      g=G.setdefault(a,[r[52][:60],[]]);r[60] not in g[1] and len(g[1])<12 and g[1].append(r[60][:300])
  return k,G
try:
  e=dt.datetime.strptime(re.search(r'(\d{14})',get(B+'lastupdate.txt').decode())[1],'%Y%m%d%H%M%S');K=[(e-dt.timedelta(minutes=15*i)).strftime('%Y%m%d%H%M%S') for i in range(96)]
  with cf.ThreadPoolExecutor(6) as x:
    for k,g in x.map(one,[k for k in K if k not in S]):
      if g is not None:S[k]=g
  S={k:S[k] for k in K if k in S};json.dump(S,open(C,'w'),ensure_ascii=False,separators=(',',':'));M={}
  for k in K:
    for a,(n,L) in S.get(k,{}).items():
      m=M.setdefault(a,[n,{},k])
      for u in L:m[1].setdefault(re.sub(r'^www\.','',Q.urlsplit(u).hostname or ''),u)   # 1つの媒体は1回だけ数える
  V=collections.defaultdict(list)
  for a,(n,D,k) in M.items():
    y,la,lo=a.split('|')
    if len(D)>=(5 if y in'fp' else 6):V[y].append([y,float(la),float(lo),n,len(D),[[h,u] for h,u in list(D.items())[:5]],dt.datetime.strptime(k,'%Y%m%d%H%M%S').replace(tzinfo=dt.timezone.utc).astimezone(Z).isoformat()])
  L=[x for y in'fpda' for x in sorted(V[y],key=lambda x:-x[4])[:90]];assert L
  json.dump({'updated':now.isoformat(timespec='seconds'),'files':len(S),'list':L,'url':'https://www.gdeltproject.org/'},open(p,'w'),ensure_ascii=False,separators=(',',':'));print('events',len(S),{y:len(v) for y,v in V.items()})
except Exception as x:print('events failed',repr(x)[:200])
