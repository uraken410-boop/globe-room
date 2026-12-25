# サイバー攻撃の公開データを集計する。IPアドレスそのものは保存しない
import bisect,collections,csv,datetime,gzip,io,ipaddress,json,os,re,sys,urllib.request as U,xml.etree.ElementTree as X
p=sys.argv[1];R=os.path.dirname(os.path.abspath(__file__));C=os.path.join(R,'..','cache');now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)));iso=now.replace(microsecond=0).isoformat()
L=json.load(open(p)) if os.path.exists(p) else {};CC=json.load(open(R+'/countries.json'))['cc']
def get(u,t=60):return U.urlopen(U.Request(u,headers={'User-Agent':'globe-room (personal dashboard)'}),timeout=t).read()
def due(k,h):return k not in L or now-datetime.datetime.fromisoformat(L[k]['time'])>datetime.timedelta(hours=h)
def db():
  f=None
  for d in (now,now.replace(day=1)-datetime.timedelta(days=1)):
    f=f'{C}/dbip-{d:%Y-%m}.csv.gz'
    if os.path.exists(f):break
    try:
      b=get(f'https://download.db-ip.com/free/dbip-country-lite-{d:%Y-%m}.csv.gz',120)
      for o in os.listdir(C):
        if o.startswith('dbip-'):os.remove(f'{C}/{o}')
      open(f,'wb').write(b);break
    except Exception as e:print('dbip',d.strftime('%Y-%m'),repr(e)[:80])
  S={4:[],6:[]};K={4:[],6:[]}
  for a,b,c in csv.reader(io.TextIOWrapper(gzip.open(f),'utf8')):
    v=6 if ':' in a else 4;S[v].append(int(ipaddress.ip_address(a)));K[v].append(c)
  return S,K
def attack():
  if not due('attack',3):return 'fresh'
  A=get('https://lists.blocklist.de/lists/all.txt').decode().split();S,K=db();n=collections.Counter()
  for i in A:
    try:q=ipaddress.ip_address(i)
    except ValueError:continue
    n[K[q.version][bisect.bisect_right(S[q.version],int(q))-1]]+=1
  T=[]
  for k,t in(('ssh','サーバーへの不正ログイン（SSH）'),('mail','メールサーバー'),('apache','Webサイト'),('imap','メールの受信箱'),('sip','IP電話'),('ftp','ファイル転送（FTP）')):
    try:T.append([t,len(get(f'https://lists.blocklist.de/lists/{k}.txt').split())])
    except Exception:pass
  assert len(A)>1000;H=L.get('attack',{}).get('hist',{});H[iso[:10]]=[len(A),n.get('JP',0)]
  L['attack']={'time':iso,'total':sum(n.values()),'list':[[k,CC[k][0],CC[k][1],CC[k][2],v] for k,v in n.most_common() if k in CC and v>=5],'types':sorted(T,key=lambda x:-x[1]),'hist':dict(sorted(H.items())[-60:])};return len(A)
def kev():
  if not due('kev',6):return 'fresh'
  V=sorted(json.loads(get('https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json'))['vulnerabilities'],key=lambda v:v['dateAdded'],reverse=True);m=(now-datetime.timedelta(days=30)).date().isoformat()
  L['kev']={'time':iso,'month':sum(v['dateAdded']>=m for v in V),'list':[[v['dateAdded'],v['vendorProject'],v['product'],v['cveID'],v.get('knownRansomwareCampaignUse')=='Known'] for v in V[:14]]};return len(V)
def jp():
  if not due('jpcert',2):return 'fresh'
  t=X.fromstring(get('https://www.jpcert.or.jp/rss/jpcert.rdf'));r='{http://purl.org/rss/1.0/}'
  L['jpcert']={'time':iso,'list':[[i.findtext('{http://purl.org/dc/elements/1.1/}date','')[:16],i.findtext(r+'title','').strip(),i.findtext(r+'link','').strip()] for i in t.iter(r+'item')][:14]};L['jpcert']['list']=[x for x in L['jpcert']['list'] if x[2].startswith('https://www.jpcert.or.jp/')];return len(L['jpcert']['list'])
for f in(attack,kev,jp):
  try:print(f.__name__,f())
  except Exception as e:print(f.__name__,'failed',repr(e)[:200])
L.pop('outage',None);L['updated']=iso;json.dump(L,open(p,'w'),ensure_ascii=False,separators=(',',':'))
