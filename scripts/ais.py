# 商船の位置（aisstream.io）。鍵は GitHub の Secrets の AISSTREAM_KEY から読む。旅客船・貨物船・タンカーだけを残す
import asyncio,datetime as dt,json,os,re,sys,time
p=sys.argv[1];K=os.environ.get('AISSTREAM_KEY','').strip();U=os.environ.get('AIS_URL','wss://stream.aisstream.io/v0/stream');L=json.load(open(p)) if os.path.exists(p) else {}
if not K:print('ais: no key, skip');sys.exit()
import websockets
now=dt.datetime.now(dt.timezone(dt.timedelta(hours=9)));S=L.get('st',{});P={}
NG=re.compile(r'WARSHIP|NAVY|NAVAL|COAST ?GUARD|\bJS \b|\bUSS\b|\bUSNS\b|HAIJING|PATROL|KAIHO',re.I)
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
  old=time.time()-86400*4;S={k:v for k,v in S.items() if v[3]>old};O={x[0]:x for x in L.get('list',[]) if now-dt.datetime.fromisoformat(x[8])<dt.timedelta(hours=2)};t=now.isoformat(timespec='minutes')
  for i,q in P.items():
    s=S.get(i)
    if s and 60<=s[1]<=89 and not NG.search(s[0]) and -90<q[0]<90:O[i]=[i,s[0],s[1]//10,*q,s[2],t]
  V=sorted(O.values(),key=lambda x:x[8],reverse=True)[:1800];L={'updated':now.isoformat(timespec='seconds'),'url':'https://aisstream.io/','list':V,'st':S};json.dump(L,open(p,'w'),ensure_ascii=False,separators=(',',':'));print('ais msgs',n,'ships',len(V))
