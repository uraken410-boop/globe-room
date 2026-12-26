# 受信機の公開一覧から、https対応で埋め込みを断っていないものを選ぶ（12時間おき）
import concurrent.futures as cf,datetime,json,math,os,re,sys,urllib.request as U
p=sys.argv[1];now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)));old=json.load(open(p)) if os.path.exists(p) else {}
if old.get('v')==2 and old.get('list') and now-datetime.datetime.fromisoformat(old['updated'])<datetime.timedelta(hours=12):print('radio fresh');sys.exit()
CC=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'countries.json')))
def get(u,t=12):
  with U.urlopen(U.Request(u,headers={'User-Agent':'globe-room (personal dashboard)'}),timeout=t) as r:return r.read(3000000).decode('utf8','replace'),{k.lower():v for k,v in r.headers.items()}
def land(la,lo):
  best=(9,'')
  for k,P in CC['land']:
    for q in P:
      ins=False
      for (x1,y1),(x2,y2) in zip(q,q[1:]):
        if (y1>la)!=(y2>la) and lo<(x2-x1)*(la-y1)/(y2-y1)+x1:ins=not ins
        d=math.hypot(x1-lo,y1-la)
        if d<best[0]:best=(d,k)
      if ins:return k
  return best[1]
clean=lambda s:re.sub(r'\s+',' ',re.sub(r'<[^>]*>','',re.sub(r'https?://\S+','',s))).strip(' -|*[]')[:64]
t,_=get('https://www.receiverbook.de/map',60);R=json.loads(re.search(r'var receivers\s*=\s*(\[.*?\]);\s*\n',t,re.S)[1]);S=[]
for s in R:
  lo,la=s['location']['coordinates']
  for r in s['receivers']:
    if re.match(r'^https://[\w.-]+(:\d+)?(/[\w/.-]*)?$',r['url']) and r.get('type') in('OpenWebRX','KiwiSDR','WebSDR') and (la or lo):S.append((clean(r.get('label') or s['label']) or clean(s['label']),r['url'].rstrip('/')+'/',r['type'],la,lo))
host=lambda u:re.sub(r'^https?://','',u).split('/')[0].lower()
try:   # OpenWebRX の一覧（rx-tx.info）も足す
  import html
  T,_=get('https://rx-tx.info/map-sdr-points?type%5B%5D=3',60);H={host(s[1]) for s in S}
  for m in re.finditer(r'data-lat="([-\d.]+)" data-lng="([-\d.]+)".*?<h3>(.*?)</h3>\s*<a href="(https://[\w.-]+(?::\d+)?(?:/[\w/.-]*)?)"',T,re.S):
    if host(m[4]) not in H and len(m[0])<2500:H.add(host(m[4]));S.append((clean(html.unescape(m[3])) or host(m[4]),m[4].rstrip('/')+'/','OpenWebRX',float(m[1]),float(m[2])))
except Exception as e:print('rx-tx',repr(e)[:90])
def chk(x):
  n,u,k,la,lo=x
  try:
    _,h=get(u)
    x=1 if 'x-frame-options' in h or 'frame-ancestors' in h.get('content-security-policy','') else 0
    if x and not(20<la<46 and 122<lo<154):return   # 埋め込みを断る受信機は、日本のものだけ「外で開く」として残す
    o={'n':n,'u':u,'k':{'OpenWebRX':'o','KiwiSDR':'k','WebSDR':'w'}[k],'lat':round(la,2),'lon':round(lo,2),'c':CC['cc'].get(land(la,lo),[''])[0]}
    if x:o['x']=1
    if k=='OpenWebRX':
      P=[(clean(q['name']),q['center_freq']/1e6,q['sample_rate']/2e6) for d in json.loads(get(u+'status.json')[0])['sdrs'] for q in d['profiles']]
      if not P:return
      o['lo']=round(min(a-b for _,a,b in P),1);o['hi']=round(max(a+b for _,a,b in P),1)
      A=[q for q in P if q[1]+q[2]>118.2 and q[1]-q[2]<136 and not re.search(r'acars|vdl|noaa|sat|key|🔑|\bmil\b|data',q[0],re.I)]
      A and o.update(air=list(dict.fromkeys(q[0] for q in A))[:6])
      H=[q for q in P if q[1]<30];o['hf']=1 if H else 0
    elif k=='KiwiSDR':
      d=dict(l.split('=',1) for l in get(u+'status')[0].splitlines() if '=' in l);b=[int(v)/1e6 for v in re.findall(r'\d+',d.get('bands','0-30000000'))[:2]]
      if d.get('offline')=='yes':return
      o['lo'],o['hi']=round(b[0],1),round(b[1],1);o['m']=int(d.get('users_max') or 0);o['hf']=1 if b[0]<3 else 0
      if b[0]<=121 and b[1]>=130:o['air']=['118〜136MHz']
    else:o['hf']=1;o['lo'],o['hi']=0,30
    return o
  except Exception:return
with cf.ThreadPoolExecutor(20) as e:V=[v for v in e.map(chk,S) if v]
assert len(V)>40;json.dump({'v':2,'updated':now.replace(microsecond=0).isoformat(),'url':'https://www.receiverbook.de/','list':V},open(p,'w'),ensure_ascii=False,separators=(',',':'))
print('radio',len(V),'air',sum(1 for v in V if v.get('air')))
