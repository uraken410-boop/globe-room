# いつもとの違い：それぞれの数を、直近の平均とばらつきで比べる（予測や危険度の判定はしない）
import collections,datetime as dt,json,os,statistics as S,sys
p=sys.argv[1];Z=dt.timezone(dt.timedelta(hours=9));now=dt.datetime.now(Z);rd=lambda f:json.load(open(f)) if os.path.exists(f) else {}
P=rd(p);V=[]
def add(k,n,v,H,u,d,url,mn=0,low=False):
  if len(H)<6:return
  a=S.mean(H);s=max(S.pstdev(H),a*.05,1e-9);z=(v-a)/s;l=2 if z>=3 and v>=mn else 1 if z>=2 and v>=mn else -1 if low and z<=-2 else 0
  V.append({'k':k,'n':n,'v':round(v,1),'a':round(a,1),'m':round(max(H),1),'l':l,'u':u,'d':d,'c':len(H),'url':url})
def one(f):
  try:f()
  except Exception as e:print(f.__name__,'failed',repr(e)[:120])
def taiwan():
  t=rd('more.json')['taiwan'];R=t['rows'][-31:]
  for i,n,u in((1,'台湾周辺の中国軍機','機'),(2,'中間線越えなど','機'),(3,'台湾周辺の中国軍艦','隻'),(4,'台湾周辺の公船','隻')):add('tw%d'%i,n,R[-1][i],[r[i] for r in R[:-1]],u,R[-1][0],t['url'],3)
def quake():
  Q=rd('world.json')['quakes'];T=[dt.datetime.fromisoformat(q['time']) for q in Q if q['mag']>=4.5]
  if not T:return
  n=min(30,int((now-min(T)).total_seconds()//86400));c=[sum(dt.timedelta(days=i)<=now-t<dt.timedelta(days=i+1) for t in T) for i in range(n)]
  add('qw','世界の地震（M4.5以上、24時間）',c[0],c[1:],'回',now.isoformat(timespec='minutes'),'https://earthquake.usgs.gov/',8)
  H=P.setdefault('hist',{}).setdefault('jq',{});J=rd('live.json')['quakes']['list']
  for d,k in collections.Counter(q['time'][:10] for q in J).items():
    if d<now.date().isoformat():H[d]=max(H.get(d,0),k)
  P['hist']['jq']=dict(sorted(H.items())[-31:]);t=sum(now-dt.datetime.fromisoformat(q['time'])<dt.timedelta(days=1) for q in J);add('qj','日本の有感地震（24時間）',t,list(P['hist']['jq'].values())[-30:],'回',now.isoformat(timespec='minutes'),'https://www.jma.go.jp/bosai/map.html#contents=earthquake_map',6)
def cyber():
  a=rd('cyber.json')['attack'];H=sorted(a['hist'].items());add('cy','サイバー攻撃の発信元（48時間）',a['total'],[h[1][0] for h in H[:-1]][-30:],'台',a['time'],'https://www.blocklist.de/');add('cj','うち日本の機器',next((x[4] for x in a['list'] if x[0]=='JP'),0),[h[1][1] for h in H[:-1]][-30:],'台',a['time'],'https://www.blocklist.de/')
def money():
  m=rd('market.json')
  def ch(h):return[abs(b/a-1)*100 for a,b in zip(h,h[1:])]
  c=m['coin']['list'][0];add('bt','ビットコインの1日の値動き',abs(c[2]/c[3]-1)*100,ch(c[4][:-1])[-30:],'%',m['coin']['time'],'https://www.kraken.com/')
  f=m['fx']['list'][0][2];h=ch(f);add('fx','ドル円の1日の値動き',h[-1],h[-31:-1],'%',m['fx']['date'],'https://frankfurter.dev/')
def space():
  k=rd('world.json')['space'];v=max(x[1] for x in k['kp'][-8:]);V.append({'k':'kp','n':'地磁気の乱れ（24時間の最大Kp）','v':v,'a':None,'m':9,'l':2 if v>=7 else 1 if v>=5 else 0,'u':'','d':k['kp'][-1][0],'c':0,'url':'https://www.swpc.noaa.gov/'})
def news():
  L=rd('news.json')['news']['list'];H=P.setdefault('hist',{}).setdefault('nw',{});d=now.date().isoformat();t=[x for x in L if now-dt.datetime.fromisoformat(x['d'])<dt.timedelta(days=1)];H[d]=dict(collections.Counter(c for x in t for c in x['c']));P['hist']['nw']=dict(sorted(H.items())[-31:]);O=[v for k,v in P['hist']['nw'].items() if k<d]
  if len(O)>=7:
    B=sorted(((n,c) for c,n in H[d].items() if n>=5),reverse=True)[:6]
    for n,c in B:
      h=[o.get(c,0) for o in O];a=S.mean(h);s=max(S.pstdev(h),1)
      if (n-a)/s>=2:V.append({'k':'n'+c,'n':'NEWS:'+c,'v':n,'a':round(a,1),'m':max(h),'l':2 if (n-a)/s>=3 else 1,'u':'件','d':d,'c':len(h),'url':'https://www.gdeltproject.org/'})
def nuke():
  L=rd('nuke.json')['list'];N={f'{k} {u}'.replace(' -',''):s for k,v in L.items() for u,s in v};O=P.get('nk');C=P.setdefault('nklog',[])
  if O:
    for k,s in N.items():
      if k in O and O[k]!=s:C.insert(0,[now.date().isoformat(),k,O[k],s])
  P['nk']=N;P['nklog']=C[:10]
for f in(taiwan,quake,cyber,money,space,news,nuke):one(f)
P.update(updated=now.isoformat(timespec='seconds'),list=sorted(V,key=lambda x:-abs(x['l'])));json.dump(P,open(p,'w'),ensure_ascii=False,separators=(',',':'));print('diff',len(V),[(x['n'],x['v'],x['a'],x['l']) for x in V])
