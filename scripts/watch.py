# サイト見張り：scripts/watch.json にある公開ページの新着（題名、日付、リンクだけ）を30分ごとに集める。robots.txt が断っているページは読まない
import concurrent.futures as cf,datetime,html,json,os,re,sys,unicodedata,urllib.error,urllib.parse as Q,urllib.request as U,urllib.robotparser as RP,xml.etree.ElementTree as X
from email.utils import parsedate_to_datetime as pd
p=sys.argv[1];R=os.path.dirname(os.path.abspath(__file__));Z=datetime.timezone(datetime.timedelta(hours=9));now=datetime.datetime.now(Z);iso=now.replace(microsecond=0).isoformat();L=json.load(open(p)) if os.path.exists(p) else {}
C=json.load(open(R+'/watch.json'))
if L.get('list') and L.get('src')==[c[0] for c in C] and now-datetime.datetime.fromisoformat(L['updated'])<datetime.timedelta(minutes=28):print('watch fresh');sys.exit()
UA='globe-room/1.0 (+https://github.com/uraken410-boop/globe-room)';T=L.get('st',{});old={(x['s'],x['u']):x for x in L.get('list',[])}
def get(u,h={}):return U.urlopen(U.Request(u,headers={'User-Agent':UA,**h}),timeout=30)
def allow(u):
  b=Q.urlsplit(u)
  try:t=get(f'{b.scheme}://{b.netloc}/robots.txt').read().decode('utf8','replace')
  except urllib.error.HTTPError as e:return e.code in(404,410)
  r=RP.RobotFileParser();r.parse(t.splitlines());return r.can_fetch('globe-room',u)
def day(s):
  s=unicodedata.normalize('NFKC',s)
  for m in re.finditer(r'(20\d\d|令和\s*(?:\d+|元)|R\d+)\s*[年./-]\s*(\d{1,2})\s*[月./-]\s*(\d{1,2})(?!\d)',s):
    y=m[1];y=int(y) if y[:2]=='20' else 2018+(1 if '元' in y else int(re.search(r'\d+',y)[0]))
    try:return datetime.date(y,int(m[2]),int(m[3]))
    except ValueError:pass
strip=lambda s:re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s))).strip()
def one(c):
  n,g,u,k=c;keep=[x for x in old.values() if x['s']==n];s0=T.get(n,{})
  try:
    if not allow(u):return n,keep,{'er':'robots.txtで断られています'}
    h={'If-Modified-Since':s0['lm']} if s0.get('lm') and keep else {}
    try:r=get(u,h)
    except urllib.error.HTTPError as e:
      if e.code==304:return n,keep,{**s0,'ok':iso,'er':''}
      raise
    b=r.read(6000000);lm=r.headers.get('Last-Modified');V=[]
    if k=='rss':
      q=re.match(rb'\s*<\?xml[^>]*encoding=["\']([\w-]+)',b)
      if q and q[1].lower()!=b'utf-8':b=re.sub(r'<\?xml.*?\?>','',b.decode({'shift_jis':'cp932'}.get(q[1].decode().lower(),q[1].decode()),'replace'),count=1).encode()
      for i in X.fromstring(b).iter():
        if i.tag.split('}')[-1] not in('item','entry'):continue
        f={e.tag.split('}')[-1]:(e.text or '').strip() or e.get('href','') for e in i};d=f.get('pubDate') or f.get('date') or f.get('updated') or ''
        try:d=(pd(d) if ',' in d[:5] else datetime.datetime.fromisoformat(d.replace('Z','+00:00'))).astimezone(Z).date()
        except Exception:d=day(d)
        V.append((strip(f.get('title','')),f.get('link',''),d))
    else:
      t=b.decode('utf8','replace')
      if t[:6000].count('\ufffd')>5:t=b.decode('cp932','replace')
      t=re.sub(r'<!--.*?-->|<(script|style)\b.*?</\1>','',t,flags=re.S);A=list(re.finditer(r'<a\b[^>]*?href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>',t,re.S))
      for i,m in enumerate(A):
        a=strip(m[2])
        if len(a)<10 or len(V)>=60:continue
        bf=t[max(A[i-1].end() if i else 0,m.start()-600):m.start()];bf=re.split(r'</(?:li|tr|dd|dl|article)>',bf)[-1];af=re.split(r'</(?:li|tr|dd|dl|article)>|<a\b',t[m.end():m.end()+300])[0]
        d=day(a) or day(strip(bf)) or day(strip(af))
        if d:V.append((re.sub(r'^\s*(?:20\d\d|令和\s*\d+)\s*年\s*\d+\s*月\s*\d+\s*日(?:\s*公表)?\s*','',a),Q.urljoin(u,html.unescape(m[1]).strip()),d))
    o=[];S=set()
    for t,l,d in V:
      if '.mod.gov.cn/' not in l:l=l.replace('http://','https://',1)   # 中国国防部は https がない
      # 自衛隊・米軍の艦艇や航空機の動きを伝える題名は載せない
      if g in('中国の発表','海の動き') and re.search(r'(?i:\btransit|sails? (?:through|into)|\bdeploy(?:s|ed|ment)?\b)|\bJS [A-Z]|\bUSS\b|Fleet (?:and Marine )?Tracker|Western Pacific Pulse',t):continue
      if not t or not d or not l.startswith(('https://','http://eng.mod.gov.cn/')) or l in S or d>now.date()+datetime.timedelta(days=1) or (now.date()-d).days>45 or re.search(r'！！！|採用|募集|入札|落札|公売|求人|人事',t):continue
      S.add(l);q=old.get((n,l));o.append({'s':n,'g':g,'t':re.sub(r'\s*20\d\d-\d\d-\d\d[ \d:]*$|[（(]?PDF形式?[^)）]*[)）]?','',t).strip()[:110],'u':l,'d':d.isoformat(),'f':q['f'] if q else (iso if keep else '')})
    o=sorted(o,key=lambda x:x['d'],reverse=True)[:15]
    return n,o or keep,{'lm':lm,'ok':iso,'er':'' if o else '新着を読み取れませんでした'}
  except Exception as e:return n,keep,{**s0,'er':'読み込めませんでした（'+(str(e.code) if hasattr(e,'code') else type(e).__name__)+'）'}
with cf.ThreadPoolExecutor(6) as x:O=list(x.map(one,C))
V=[a for _,o,_ in O for a in o];assert V
json.dump({'updated':iso,'src':[c[0] for c in C],'url':{c[0]:c[2] for c in C},'list':sorted(V,key=lambda x:(x['d'],x['f']),reverse=True),'st':{n:s for n,_,s in O}},open(p,'w'),ensure_ascii=False,separators=(',',':'))
print('watch',{n:(len(o),s.get('er')) for n,o,s in O})
