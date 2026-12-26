# 北（渤海・黄海）と南（南シナ海）の公表情報。scripts/theater.json の確認ずみの記録に、報道の配信（RSS）から見つけた分を足す
#  sh：船ごとの記録（番号か名前、日付、場所が報道や発表に出ているものだけ）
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
# 船ごと：海警の番号や名前と、場所の両方が書いてある記事だけを足す。日付は配信日
import math,email.utils as EU
KEY=lambda x:x['k']+(x['no'] or x['nm']);sh={}
for x in S['sh']+[{**y,'tr':z} for y in L.get('sh',[]) for z in [[t for t in y['tr'] if '自動' in t['s']]] if z]:
  o=sh.setdefault(KEY(x),{**x,'tr':[]})
  for t in x['tr']:
    if not any(z['d'][:10]==t['d'][:10] and z['p']==t['p'] for z in o['tr']):o['tr'].append(t)
NO={'万山':'3301','川山':'3302','海陵':'3303','达濠':'3304','安达':'5402','南沙':'5901','信义':'5302','铁线':'5403','黄岩':'3502'};JA=str.maketrans('达岛礁东','達島礁東')
PL=[('黄岩岛|黃岩島|Scarborough|Masinloc|Panatag','スカボロー礁の近く',15.3,117.6),('仁爱礁|仁愛礁|Second Thomas|Ayungin','セカンド・トーマス礁の近く',9.85,115.9),('仙宾礁|仙賓礁|Sabina|Escoda','サビナ礁の近く',9.8,116.5),('铁线礁|Pag-?asa|Thitu|Sandy Cay','ティトゥ島の近く',11.1,114.3),('東沙|东沙|Pratas','東沙島の近く',20.9,116.5),('Luconia|琼台礁|瓊台礁','ルコニア礁の近く',5.6,112.6),('Vanguard Bank|万安滩|萬安灘','バンガード堆の近く',7.5,109.7),('Natuna','ナトゥナ諸島の近く',5.0,109.0),('黄海','黄海',35.4,122.6),('渤海','渤海',38.7,119.9)]
NP=[('Burgos','ルソン島ブルゴス',18.52,120.57),('P[au]ndaquit|Zambales','ルソン島サンバレス',14.72,120.05),('Cabra','カブラ島',13.89,120.02),('Bolinao','ルソン島ボリナオ',16.39,119.88),('Scarborough|Masinloc','スカボロー礁',15.15,117.75)];DR={'north':0,'northeast':45,'east':90,'southeast':135,'south':180,'southwest':225,'west':270,'northwest':315};DJ=dict(zip(DR,'北 北東 東 南東 南 南西 西 北西'.split()))
def items(u):
  try:
    ok[u.split('/')[2]]=1;return [(tx(i.findtext('title')),(i.findtext('link') or '').strip(),tx(i.findtext('description')),i.findtext('pubDate')) for i in X.fromstring(get(u).encode()).iter('item')]
  except Exception as e:print('theater sh',u,repr(e)[:90]);return []
for u,s,h in (('https://www.chinanews.com.cn/rss/scroll-news.xml','中国の報道','www.chinanews.com.cn'),('https://feeds.feedburner.com/rsscna/social','台湾の報道','www.cna.com.tw'),('https://feeds.feedburner.com/rsscna/mainland','台湾の報道','www.cna.com.tw'),('https://data.gmanetwork.com/gno/rss/news/nation/feed.xml','フィリピンの報道','www.gmanetwork.com'),('https://www.philstar.com/rss/headlines','フィリピンの報道','www.philstar.com')):
  for t,l,d,w in items(u):
    b=t+'。'+d
    if not re.search('海警|CCG|China Coast Guard',b):continue
    try:
      when=EU.parsedate_to_datetime(w).astimezone(Z)
      if (now-when).days>7:continue
      if 'China' in b or 'CCG' in b:
        if re.match(r'https://(www\.)?(gmanetwork|philstar)\.com/',l):b+=' '+tx(re.sub(r'<(script|style).*?</\1>','',get(l),flags=re.S))[:9000]
      N=[(n,'海警'+n) for n in re.findall(r'(?:海警[「『“\s-]*|CCG[ -]?|China Coast Guard (?:vessel|ship) )(\d{4,5})\b',b)]+[(NO.get(n,''),'海警'+(NO[n]+' ' if n in NO else ' ')+n.translate(JA)) for n in re.findall(r'海警([\u4e00-\u9fff]{2})舰(?!艇)',b)]
      N=[x for x in dict(N).items() if x[0]] if N else []
      m=re.search(r'([\d.]+) nautical miles (?:\(.{1,20}?\) )?(north|south|east|west|northeast|northwest|southeast|southwest) of ([^.,]{3,40})',b);g=None
      if m:
        for r,n,a,o in NP:
          if re.search(r,m[3]):
            k=float(m[1]);e=math.radians(DR[m[2]]);y=a+k/60*math.cos(e);g=(f'{n}の{DJ[m[2]]} 約{round(k*1.852)}km',round(y,2),round(o+k/60*math.sin(e)/math.cos(math.radians(y)),2),0)
      if not g:
        q=[x for x in PL if re.search(x[0],t+'。'+d)]
        if len(q)==1:g=(*q[0][1:],1)
      if not g or not N or len(N)>4:continue
      for i,(no,nm) in enumerate(N):
        o=sh.setdefault('c'+no,{'k':'c','no':no,'nm':nm,'tr':[]});D=when.date().isoformat()
        if any(z['d'][:10]==D for z in o['tr']):continue
        o['tr'].append({'d':D,'la':round(g[1]+.15*i,2),'lo':round(g[2]+.25*i,2),'p':g[0],'s':s+'（自動で見つけた記事。日付は配信日）','u':l,**({'ap':1} if g[3] else {})})
    except Exception as e:print('theater sh',repr(e)[:90])
for x in sh.values():x['tr'].sort(key=lambda t:t['d']);x['tr']=x['tr'][-12:]
old=(now.date()-datetime.timedelta(days=240)).isoformat();sh=[x for x in sh.values() if x['tr'] and x['tr'][-1]['d']>=old]
cut=(now.date()-datetime.timedelta(days=60)).isoformat()
json.dump({'updated':now.replace(microsecond=0).isoformat(),'ok':list(ok),'sh':sh,'ph':sorted(ph.values(),key=lambda x:x['a']),'nw':sorted((x for x in nw.values() if x['e']>=cut),key=lambda x:x['d'],reverse=True)},open(p,'w'),ensure_ascii=False,separators=(',',':'));print('theater',len(ph),len(nw),len(sh))
