# 使い方: python3 sky.py live.json  同じフォルダに cloud.jpg（ひまわり赤外 1時間ごと12コマ、4列3段）と rain.png（雨雲）を作り、live.json の sky と volcano を書き換える
# 必要: pip install --break-system-packages pillow numpy
import json,subprocess,sys,io,datetime as dt,numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor as TP
p=sys.argv[1];L=json.load(open(p));B='https://www.jma.go.jp/bosai/';PX0,PY0,W,H=27124,11470,2912,2908
g=lambda u:subprocess.run(['curl','-s','-f','-m','40','--retry','2',B+u],capture_output=True).stdout
def mosaic(url,z,fill,mode):
  k=2**(7-z);x0,y0,w,h=PX0/k,PY0/k,W/k,H/k;X=range(int(x0//256),int((x0+w)//256)+1);Y=range(int(y0//256),int((y0+h)//256)+1);o=Image.new(mode,(256*len(X),256*len(Y)),fill);n=0
  with TP(8) as e:
    for (x,y),b in e.map(lambda q:(q,g(url.format(z=z,x=q[0],y=q[1]))),[(x,y) for x in X for y in Y]):
      if b:o.paste(Image.open(io.BytesIO(b)).convert(mode),(256*(x-X[0]),256*(y-Y[0])));n+=1
  a,b=x0-256*X[0],y0-256*Y[0];return o.crop((round(a),round(b),round(a+w),round(b+h))),n/len(X)/len(Y)
J=dt.timezone(dt.timedelta(hours=9));iso=lambda s:dt.datetime.strptime(s,'%Y%m%d%H%M%S').replace(tzinfo=dt.timezone.utc).astimezone(J).isoformat()
sky=L.get('sky') or {}
try:
  T=sorted({t['validtime'] for t in json.loads(g('himawari/data/satimg/targetTimes_fd.json'))},reverse=True);S=[];a=dt.datetime.strptime(T[0],'%Y%m%d%H%M%S')
  for i in range(16):
    t=(a-dt.timedelta(hours=i)).strftime('%Y%m%d%H%M%S')
    if t not in T or len(S)>11:continue
    m,f=mosaic(f'himawari/data/satimg/{t}/fd/{t}/B13/TBB/{{z}}/{{x}}/{{y}}.jpg',5,0,'L')
    if f==1:S.append((t,m.resize((512,512),Image.LANCZOS)))
  assert len(S)==12;S.reverse();o=Image.new('L',(2048,1536))
  for i,(t,m) in enumerate(S):o.paste(m,(i%4*512,i//4*512))
  o.save('cloud.jpg',quality=72);sky['clouds']=[iso(t) for t,_ in S]
except Exception as e:print('cloud failed',repr(e)[:200])
try:
  t=json.loads(g('jmatile/data/nowc/targetTimes_N1.json'))[0]['basetime'];m,f=mosaic(f'jmatile/data/nowc/{t}/none/{t}/surf/hrpns/{{z}}/{{x}}/{{y}}.png',6,(0,0,0,0),'RGBA');assert f>.3;m.save('rain.png');sky['rain']=iso(t)
except Exception as e:print('rain failed',repr(e)[:200])
sky.update(src='気象庁 気象衛星ひまわり、雨雲の動き',url=B+'map.html#contents=himawari');L['sky']=sky
try:
  N={v['code']:v for v in json.loads(g('volcano/const/volcano_list.json'))};V={}
  for w in json.loads(g('volcano/data/warning.json')):
    for i in w['volcanoInfos']:
      if '対象火山' not in i['type']:continue
      for q in i['items']:
        lv={'12':2,'13':3,'14':4,'15':5}.get(q['code'],0);z=str.maketrans('１２３４５','12345')
        if not lv and '危険' not in q['name'] and '警報' not in q['name']:continue
        for r in q['areas']:
          if r['code'] in N:V[r['code']]={'name':r['name'],'level':lv,'text':q['name'].translate(z),'since':w['reportDatetime'],'lat':float(N[r['code']]['latlon'][0]),'lon':float(N[r['code']]['latlon'][1])}
  L['volcano']={'list':sorted(V.values(),key=lambda v:-v['level']),'src':'気象庁 噴火警報・予報','url':B+'volcano/'}
except Exception as e:print('volcano failed',repr(e)[:200])
json.dump(L,open(p,'w'),ensure_ascii=False,indent=0);print(sky.get('clouds',[''])[-1],sky.get('rain'),[(v['name'],v['level'],v['text'],v['since'][:10]) for v in L['volcano']['list']])
