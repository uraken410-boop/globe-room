# 使い方: python3 auto.py live.json  天気、地震、台風を気象庁の公開データで書き換える。標準のPythonとcurlだけで動く
import json,subprocess,sys,re,datetime as dt
J=dt.timezone(dt.timedelta(hours=9));now=dt.datetime.now(J);p=sys.argv[1];L=json.load(open(p))
g=lambda u:json.loads(subprocess.run(['curl','-s','-f','-m','40','--retry','2','https://www.jma.go.jp/bosai/'+u],capture_output=True,check=True).stdout)
z=str.maketrans('０１２３４５６７８９．','0123456789.')
XY={'釧路':(144.4,43),'旭川':(142.4,43.8),'札幌':(141.35,43.06),'青森':(140.7,40.8),'秋田':(140.1,39.7),'仙台':(140.9,38.3),'新潟':(139,37.9),'金沢':(136.6,36.6),'東京':(139.75,35.7),'宇都宮':(139.9,36.55),'長野':(138.2,36.65),'名古屋':(136.9,35.2),'大阪':(135.5,34.7),'高松':(134.05,34.35),'松江':(133.05,35.45),'広島':(132.45,34.4),'高知':(133.55,33.55),'福岡':(130.4,33.6),'鹿児島':(130.55,31.6),'奄美':(129.5,28.4),'那覇':(127.7,26.2),'石垣':(124.15,24.35)}
W=[];rep=''
for a in g('forecast/data/forecast/010000.json'):
  s=a['srf'];t=s['timeSeries'];d=now.date().isoformat();k=[i for i,x in enumerate(t[0]['timeDefines']) if x[:10]==d];k=k[0] if k else 0;A=t[0]['areas'];w=re.sub(r'\s+',' ',A['weathers'][k]).strip()
  T=t[2];q=[(x,float(v)) for x,v in zip(T['timeDefines'],T['areas']['temps']) if v!=''];day=sorted({x[:10] for x,_ in q});day=d if d in day else (day[0] if day else '');v=[b for x,b in q if x[:10]==day]
  if a['name'] in XY:W.append({'name':a['name'],'lon':XY[a['name']][0],'lat':XY[a['name']][1],'text':w,'wave':(A.get('waves') or [''])[min(k,len(A.get('waves') or [''])-1)].translate(z).replace('　',' '),'day':day,'min':min(v) if v else None,'max':max(v) if v else None});rep=max(rep,s['reportDatetime'])
assert len(W)>=15;L['weather']={'issued':rep,'list':W,'src':'気象庁 天気予報','url':'https://www.jma.go.jp/bosai/forecast/'}
S={};
for e in g('quake/data/list.json'):
  m=re.match(r'([+-][\d.]+)([+-][\d.]+)([+-]\d+)?/',e.get('cod') or '')
  if not m or e['eid'] in S or not e.get('mag'):continue
  t=dt.datetime.fromisoformat(e['at'])
  try:mg=float(e['mag'])
  except ValueError:continue
  if (now-t).days<7:S[e['eid']]={'time':e['at'],'place':e['anm'],'lat':float(m[1]),'lon':float(m[2]),'depth':abs(int(m[3] or 0))//1000,'mag':mg,'maxi':e.get('maxi') or ''}
Q=sorted(S.values(),key=lambda q:q['time'],reverse=True);R={'1':1,'2':2,'3':3,'4':4,'5-':5,'5+':6,'6-':7,'6+':8,'7':9};keep=set(id(q) for q in sorted(Q,key=lambda q:(R.get(q['maxi'],0),q['mag']),reverse=True)[:25]);L['quakes']={'list':[q for q in Q if id(q) in keep],'total':len(Q),'src':'気象庁 地震情報','url':'https://www.jma.go.jp/bosai/map.html#contents=earthquake_map'}
L['typhoon']={'count':len(g('typhoon/data/targetTc.json')),'url':'https://www.jma.go.jp/bosai/map.html#contents=typhoon'}
L['updated']=now.replace(microsecond=0).isoformat();json.dump(L,open(p,'w'),ensure_ascii=False,indent=0);print('weather',len(W),rep,'quakes',len(Q),Q[0] if Q else '','typhoon',L['typhoon']['count'])
