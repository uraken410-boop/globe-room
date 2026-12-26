# 商船の位置（aisstream.io）。鍵は GitHub の Secrets の AISSTREAM_KEY から読む。旅客船・貨物船・タンカーだけを残す
import asyncio,datetime as dt,json,os,re,sys,time
p=sys.argv[1];K=os.environ.get('AISSTREAM_KEY','').strip();U=os.environ.get('AIS_URL','wss://stream.aisstream.io/v0/stream');L=json.load(open(p)) if os.path.exists(p) else {}
import gzip,urllib.request as UR
now=dt.datetime.now(dt.timezone(dt.timedelta(hours=9)));iso=now.isoformat(timespec='minutes');NG=re.compile(r'WARSHIP|NAVY|NAVAL|COAST ?GUARD|\bJS \b|\bUSS\b|\bUSNS\b|HAIJING|PATROL|KAIHO',re.I)
def fin():   # 登録のいらない公開データ：フィンランド交通機関（バルト海）
  def g(u):
    r=UR.urlopen(UR.Request('https://meri.digitraffic.fi/api/ais/v1/'+u,headers={'Digitraffic-User':'globe-room','Accept-Encoding':'gzip'}),timeout=40);b=r.read();return json.loads(gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b)
  T={x['mmsi']:x for x in g('vessels')};V=[]
  for x in g('locations')['features']:
    q=x['properties'];s=T.get(x['mmsi']);lo,la=x['geometry']['coordinates'];w=dt.datetime.fromtimestamp(q['timestampExternal']/1000,now.tzinfo)
    if s and 60<=(s.get('shipType') or 0)<=89 and not NG.search(s.get('name') or '') and now-w<dt.timedelta(hours=1):V.append([str(x['mmsi']),(s.get('name') or '').strip()[:24],s['shipType']//10,round(la,3),round(lo,3),round(q['cog'])%360,round(q['sog'],1),(s.get('destination') or '').strip()[:22],w.isoformat(timespec='minutes'),'d'])
  return V
try:F=fin()
except Exception as x:print('fintraffic failed',type(x).__name__);F=[x for x in L.get('list',[]) if x[-1]=='d']
L['list']=F+[x for x in L.get('list',[]) if x[-1]!='d'];L['updated']=now.isoformat(timespec='seconds');json.dump(L,open(p,'w'),ensure_ascii=False,separators=(',',':'));print('fintraffic',len(F))
if not K:print('ais: no key, skip');sys.exit()
import websockets
S=L.get('st',{});P={}
async def go():
  n=0
  async with websockets.connect(U,open_timeout=25,max_size=2**20) as w:
    await w.send(json.dumps({'APIKey':K,'BoundingBoxes':[[[18,116],[47,150]]],'FilterMessageTypes':['PositionReport','ShipStaticData']}));e=time.time()+float(os.environ.get('AIS_SEC','100'))
    while time.time()<e:
      try:m=json.loads(await asyncio.wait_for(w.recv(),max(.1,e-time.time())))
      except asyncio.TimeoutError:break
      if 'error' in m:raise RuntimeError('refused by server')
      n+=1;i=str(m['MetaData']['MMSI']);b=m['Message'].get(m['MessageType'],{})
      if m['MessageType']=='ShipStaticData':S[i]=[(b.get('Name') or '').strip(' @')[:24],b.get('Type') or 0,(b.get('Destination') or '').strip(' @')[:22],int(e)]
      else:P[i]=[round(b['Latitude'],3),round(b['Longitude'],3),round(b.get('Cog') or 0),round(b.get('Sog') or 0,1)]
  return n
try:n=asyncio.run(go())
except Exception as x:print('ais failed',type(x).__name__);n=0
if n:
  old=time.time()-86400*4;S={k:v for k,v in S.items() if v[3]>old};O={x[0]:x for x in L.get('list',[]) if x[-1]!='d' and now-dt.datetime.fromisoformat(x[8])<dt.timedelta(hours=2)};t=iso
  for i,q in P.items():
    s=S.get(i)
    if s and 60<=s[1]<=89 and not NG.search(s[0]) and -90<q[0]<90:O[i]=[i,s[0],s[1]//10,*q,s[2],t,'a']
  V=sorted(O.values(),key=lambda x:x[8],reverse=True)[:1800];L={'updated':now.isoformat(timespec='seconds'),'url':'https://aisstream.io/','list':F+V,'st':S};json.dump(L,open(p,'w'),ensure_ascii=False,separators=(',',':'));print('ais msgs',n,'ships',len(V))
