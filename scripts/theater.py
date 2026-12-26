# 北（渤海・黄海）と南（南シナ海）の公表情報。scripts/theater.json の確認ずみの記録に、報道の配信（RSS）から見つけた分を足す
#  ph：フィリピン軍が発表する中国の軍艦・海警の数　nw：中国海事局の射撃・軍事任務の航行警報（報道経由。中国海事局のサイトは読まない）
import datetime,html,json,os,re,sys,urllib.request as U,xml.etree.ElementTree as X
p=sys.argv[1];R=os.path.dirname(os.path.abspath(__file__));Z=datetime.timezone(datetime.timedelta(hours=9));now=datetime.datetime.now(Z);L=json.load(open(p)) if os.path.exists(p) else {};S=json.load(open(R+'/theater.json'))
UA={'User-Agent':'globe-room/1.0 (+https://github.com/uraken410-boop/globe-room)'};get=lambda u:U.urlopen(U.Request(u,headers=UA),timeout=30).read().decode('utf8','replace')
tx=lambda s:re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s or ''))).strip();ok={}
def rss(u):
  try:
    o=[(tx(i.findtext('title')),(i.findtext('link') or '').strip(),tx(i.findtext('description'))) for i in X.fromstring(get(u).encode()).iter('item')];ok[u.split('/')[2]]=1;return o
  except Exception as e:print('theater',u,repr(e)[:90]);return []
nw={(x['by'],x['w']):x for x in S['nw']+L.get('nw',[])}
def end(w):
  y=now.year;m=None;b=None
  for a in re.finditer(r'(?:(20\d\d)年)?(?:(\d+)月)?(\d+)日',w):
    y=int(a[1] or y);m=int(a[2]) if a[2] else m
    if m:
      d=datetime.date(y,m,int(a[3]))
      if not a[1] and d<now.date()-datetime.timedelta(days=200):d=d.replace(year=y+1)
      b=max(b or d,d)
  return b
for u in ('https://www.chinanews.com.cn/rss/scroll-news.xml','https://www.chinanews.com.cn/rss/china.xml'):
  for t,l,d in rss(u):
    if '航行警告' not in t+d:continue
    m=re.search(r'([\u4e00-\u9fff]{2,4})海事局发布航行警告[，,]\s*(.+?)[，,]\s*([^，,]*?海[^，,]*?)(?:部分海域|海域)?(?:进行|执行)([^，,。]+)[，,]',d or t)
    if not m or not re.search('军事|射击|实弹',m[4]) or not l.startswith('http'):continue
    try:e=end(m[2])
    except ValueError:continue
    if e:nw.setdefault((m[1],m[2]),{'d':now.date().isoformat(),'e':e.isoformat(),'by':m[1],'s':m[3],'x':m[4],'w':m[2],'u':l})
ph={(x['a'],x['b']):x for x in S['ph']+L.get('ph',[])};M=['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec']
for t,l,d in rss('https://data.gmanetwork.com/gno/rss/news/nation/feed.xml'):
  if not re.search(r'Chinese (?:vessels|ships)',t) or not re.search('WPS|West Philippine',t+d) or not l.startswith('https://www.gmanetwork.com/'):continue
  try:
    b=tx(re.sub(r'<(script|style).*?</\1>','',get(l),flags=re.S));m=re.search(r'from ([A-Z][a-z]+)\.? (\d+) to (?:([A-Z][a-z]+)\.? )?(\d+)(?:, (20\d\d))?',b);f={}
    for k,n in (('ay','Ayungin'),('bm','Bajo [Dd]e Masinloc'),('es','Escoda'),('pa','Pag-asa')):
      q=re.search(n+r'[^:\-–—]{0,12}[:\-–—]\s*([^•]{3,70})',b)
      if q:
        a=re.search(r'(\d+) PLAN',q[1]);c=re.search(r'(\d+) CCG',q[1]);f[k]=[int(a[1]) if a else 0,int(c[1]) if c else 0]
    n=re.search(r'(?:total of|monitored|down to|up to)\s+(\d+)',t+' '+b)
    if not m or not n or len(f)<3:continue
    y=int(m[5] or now.year);a=datetime.date(y,M.index(m[1][:3].lower())+1,int(m[2]));e=datetime.date(y,M.index((m[3] or m[1])[:3].lower())+1,int(m[4]))
    if 0<(e-a).days<32:ph.setdefault((a.isoformat(),e.isoformat()),{'a':a.isoformat(),'b':e.isoformat(),'n':int(n[1]),'f':f,'u':l,**({'m':1} if (e-a).days>25 else {})})
  except Exception as e:print('theater gma',repr(e)[:90])
cut=(now.date()-datetime.timedelta(days=60)).isoformat()
json.dump({'updated':now.replace(microsecond=0).isoformat(),'ok':list(ok),'ph':sorted(ph.values(),key=lambda x:x['a']),'nw':sorted((x for x in nw.values() if x['e']>=cut),key=lambda x:x['d'],reverse=True)},open(p,'w'),ensure_ascii=False,separators=(',',':'));print('theater',len(ph),len(nw))
