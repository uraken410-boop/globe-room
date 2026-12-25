# 使い方: python3 cams.py cams.json  公的機関が公開しているカメラ画像を cam/ に取り、一覧を cams.json に書く。必要: pillow
# 気象庁の火山監視カメラ（直近1時間を6コマ）、米国地質調査所の火山カメラ、米国海洋大気庁の海のブイカメラ
import json,subprocess,sys,re,os,io,time,datetime as dt
from concurrent.futures import ThreadPoolExecutor as TP
from PIL import Image,ImageStat
p=sys.argv[1];os.makedirs('cam',exist_ok=True);J=dt.timezone(dt.timedelta(hours=9));old=json.load(open(p)) if os.path.exists(p) else {}
g=lambda u:subprocess.run(['curl','-s','-f','-L','-m','40','--retry','1','-A','Mozilla/5.0 (personal dashboard)',u],capture_output=True).stdout
pic=lambda b:Image.open(io.BytesIO(b)).convert('RGB');lum=lambda m:ImageStat.Stat(m.convert('L')).mean[0]
WANT=['十勝岳','有珠山','北海道駒ヶ岳','岩手山','蔵王山','草津白根山','浅間山','富士山','箱根山','御嶽山','伊豆大島','三宅島','阿蘇山','雲仙岳','霧島山','桜島','薩摩硫黄島','口永良部島','諏訪之瀬島']
def jma():
  B='https://www.data.jma.go.jp/vois/data/obs/volcam/';h=g(B+'volcam.php').decode('utf8','replace');K=re.findall(r"VC=(\d+)'>([^<]+)</a>",h)
  P={v['name_jp'] if 'name_jp' in v else v.get('name',''):v['latlon'] for v in json.loads(g('https://www.jma.go.jp/bosai/volcano/const/volcano_list.json')) if 'latlon' in v}
  def one(w):
    ll=next((P[n] for n in P if n==w),None) or next((P[n] for n in P if n.startswith(w)),None)
    for vc,n in [k for k in K if k[1].startswith(w)][:5]:
      u=B+'volcam.php?VC='+vc;F=sorted(re.findall(r'"\.\./(camera/[^"]+\.jpg)"',g(u).decode('utf8','replace')))
      if len(F)<6 or not ll:continue
      F=[F[round(i*(len(F)-1)/5)] for i in range(6)];M=[pic(b) for b in (g('https://www.data.jma.go.jp/vois/data/obs/'+f) for f in F) if b]
      if len(M)<6:continue
      W=480;H=round(M[0].height*W/M[0].width);o=Image.new('RGB',(W*6,H))
      for i,m in enumerate(M):o.paste(m.resize((W,H),Image.LANCZOS),(W*i,0))
      o.save(f'cam/jma{vc}.jpg',quality=76);t=re.search(r'(\d{14})\.jpg',F[-1])[1]
      return {'id':'jma'+vc,'name':n.strip(),'volc':w,'lat':float(ll[0]),'lon':float(ll[1]),'n':6,'r':round(W/H,3),'time':dt.datetime.strptime(t,'%Y%m%d%H%M%S').replace(tzinfo=J).isoformat(),'by':'気象庁ホームページの画像を縮小して連結','url':u}
  with TP(4) as e:return [c for c in e.map(one,WANT) if c]
def usgs():
  V=[];S={};n=time.time()
  for w in json.loads(g('https://volcview.wr.usgs.gov/ashcam-api/webcamApi/webcams'))['webcams']:
    x=w.get('externalUrl') or 'usgs.gov'
    if w.get('faaInd')=='Y' or 'usgs.gov' not in x or not w.get('vName') or abs(w['latitude'])<1 or n-(w.get('lastImageTimestamp') or 0)>10800 or S.get(w['vName'],0)>=(3 if w['vName']=='Kilauea' else 1) or len(V)>=16:continue
    b=g(w['currentMediumImageUrl'])
    try:m=pic(b)
    except Exception:continue
    if lum(m)<14 or ImageStat.Stat(m.convert('L')).stddev[0]<14:continue
    m.thumbnail((720,540));i='usgs-'+re.sub(r'\W+','',w['webcamCode'])[:30];m.save(f'cam/{i}.jpg',quality=78);S[w['vName']]=S.get(w['vName'],0)+1
    V.append({'id':i,'name':w['webcamName'],'volc':w['vName'],'lat':round(w['latitude'],3),'lon':round(w['longitude'],3),'n':1,'r':round(m.width/m.height,3),'time':dt.datetime.fromtimestamp(w['lastImageTimestamp'],J).isoformat(),'by':'米国地質調査所','url':'https://www.usgs.gov/programs/VHP/webcams'})
  return V
def buoy():
  V=[]
  for b in json.loads(g('https://www.ndbc.noaa.gov/buoycams.php')):
    if not b.get('img') or len(V)>=14:continue
    t=re.search(r'(\d{4})_(\d\d)_(\d\d)_(\d\d)(\d\d)',b['img']);t=dt.datetime(*map(int,t.groups()),tzinfo=dt.timezone.utc)
    if any(abs(b['lat']-v['lat'])+abs(b['lng']-v['lon'])<5 for v in V) or (dt.datetime.now(dt.timezone.utc)-t).total_seconds()>86400:continue
    try:m=pic(g('https://www.ndbc.noaa.gov/images/buoycam/'+b['img']))
    except Exception:continue
    if lum(m)<35:continue
    m=m.crop((0,0,m.width,round(m.height*.9)));m=m.resize((2160,round(m.height*2160/m.width)),Image.LANCZOS);m.save(f"cam/buoy{b['id']}.jpg",quality=80);V.append({'id':'buoy'+b['id'],'name':'海のブイ '+b['name'][:60],'lat':b['lat'],'lon':b['lng'],'n':6,'dir':1,'r':round(m.width/6/m.height,3),'time':t.astimezone(J).isoformat(),'by':'米国海洋大気庁 NDBC','url':'https://www.ndbc.noaa.gov/station_page.php?station='+b['id']})
  return V
L=[]
for f in (jma,usgs,buoy):
  try:v=f();assert v;print(f.__name__,len(v))
  except Exception as e:v=[c for c in old.get('list',[]) if c['id'].startswith(f.__name__)];print(f.__name__,'failed',repr(e)[:200])
  L+=v
json.dump({'list':L,'updated':dt.datetime.now(J).replace(microsecond=0).isoformat()},open(p,'w'),ensure_ascii=False,indent=0)
