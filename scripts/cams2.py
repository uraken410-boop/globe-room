# 国道（国土交通省）、国立公園（環境省）、シンガポールの道路（陸上交通庁）のカメラ画像を縮小して cam/ に置く。必要: pillow
import concurrent.futures as cf,datetime as dt,html,io,json,math,os,re,sys,unicodedata,urllib.request as U
from PIL import Image,ImageStat
p=sys.argv[1];os.makedirs('cam',exist_ok=True);J=dt.timezone(dt.timedelta(hours=9));now=dt.datetime.now(J);old=json.load(open(p)) if os.path.exists(p) else {}
if old.get('list') and now-dt.datetime.fromisoformat(old['updated'])<dt.timedelta(minutes=18):print('cams2 fresh');sys.exit()
def get(u,t=25):
  with U.urlopen(U.Request(u,headers={'User-Agent':'globe-room (personal dashboard)'}),timeout=t) as r:return r.read(8000000)
nk=lambda s:re.sub(r'\s+',' ',unicodedata.normalize('NFKC',s or '')).strip()
def save(i,b,w=560):
  m=Image.open(io.BytesIO(b)).convert('RGB');s=ImageStat.Stat(m.convert('L'))
  if s.stddev[0]<9 or s.mean[0]<7:return
  m.thumbnail((w,w));m.save(f'cam/{i}.jpg',quality=74);return round(m.width/m.height,3)
CARD={90221,25087,22714,21132,20551,11976,10443}   # 「調整中」などの札の画像の大きさ
RG={'81':'北海道','82':'東北','83':'関東','84':'北陸','85':'中部','86':'近畿','87':'中国','88':'四国','89':'九州','90':'沖縄'};MAX={'81':12,'82':11,'83':9,'84':8,'85':9,'86':8,'87':8,'88':7,'89':11,'90':5}
def road():
  B='https://www.road-info-prvs.mlit.go.jp/roadinfo';keep={c['id'] for c in old.get('list',[])};V=[]
  def bureau(k):
    t=get(f'{B}/pc/pcImage_{k}_1.html').decode('utf8','replace');g=re.search(r'<input[^>]*id="kokudoJson"[^>]*>',t)[0];v=re.search(r"value='([^']*)'",g) or re.search(r'value="([^"]*)"',g);C=[]
    for l in json.loads(html.unescape(v[1])).values():
      for e in l if isinstance(l,list) else []:
        for r in (e or {}).values():
          i=r.get('doro_gazo_joho_kanri_id') or ''
          try:lo,la=map(float,(r.get('gis_point') or [])[:2])
          except Exception:continue
          if not re.fullmatch(r'[0-9A-Z]{6,14}',i) or not(20<la<46 and 122<lo<154):continue
          for s in r.get('fileList') or []:
            m=re.fullmatch(r'(\d{14})/s_([0-9A-Z]{6,14})\.(jpe?g)',s.get('file') or '')
            if not m or m[2]!=i or str(s.get('kiki_jotai_cd'))!='1':continue
            w=dt.datetime.strptime(s['get_datetime'],'%Y-%m-%d %H:%M:%S').replace(tzinfo=J)
            if now-w<dt.timedelta(hours=3):C.append((i,la,lo,nk(r.get('teikyo_rosen_mei')),nk(r.get('kansoku_chiten_mei')) or nk(r.get('image_name')),nk(r.get('cities_name')) or nk(r.get('area_name')),w,f'{B}/img/doro_gazo/pc/{m[1]}/{i}.{m[3]}'))
            break
    # 前回と同じ場所を優先し、あとは互いに離れた場所から選ぶ
    C.sort(key=lambda c:('road-'+c[0] not in keep,c[0]));S=[];T=0
    for gap in(.9,.5,.25):
      for c in C:
        if len(S)>=MAX[k] or T>=MAX[k]*3:break
        if any(math.hypot(c[1]-s[1],(c[2]-s[2])*.8)<gap for s in S):continue
        T+=1
        try:b=get(c[7]);r=len(b) not in CARD and save('road-'+c[0],b)
        except Exception:r=None
        if r:S.append(c);V.append({'id':'road-'+c[0],'k':'road','g':RG[k],'name':f'{c[3]} {c[4]}'.strip()[:40]+(f'（{c[5]}）' if c[5] else ''),'lat':round(c[1],3),'lon':round(c[2],3),'n':1,'r':r,'time':c[6].isoformat(),'by':'国土交通省 道路情報提供システムの画像を縮小','url':f'{B}/pc/pcImage_{k}_1.html'})
  def one(k):
    try:bureau(k)
    except Exception as e:print('road',k,repr(e)[:90])
  with cf.ThreadPoolExecutor(3) as e:list(e.map(one,RG))
  return V
def park():
  S='https://www.sizenken.biodic.go.jp/';t=get(S+'index.php').decode('utf8','replace');G=lambda i:json.loads(re.search(rf'id="{i}">([^<]+)<',t)[1]);A={str(a['area_no']):a['area_name'] for a in G('area_list')};O={c['id']:c for c in old.get('list',[])}
  C=[(a,c) for a,L in G('camera_list').items() for c in L if not c.get('stop') and not c.get('operated') and c['camera_no'] not in(107,108,116,87)]   # 環境省の所有でない3か所などは載せない
  def one(x):
    a,c=x;i=f"park-{c['camera_no']}"
    try:
      h=get(f"{S}view_new.php?no={c['camera_no']}").decode('utf8','replace');m=re.search(r'\./(camera_img/\d+_c/image/\d{4}/\d\d/\d\d/NCS(\d{12})\d*\.jpg)',h);w=dt.datetime.strptime(m[2],'%Y%m%d%H%M').replace(tzinfo=J)
      if now-w>dt.timedelta(hours=30):return
      if i in O and O[i]['time']==w.isoformat() and os.path.exists(f'cam/{i}.jpg'):return O[i]
      r=save(i,get(S+m[1]),640)
      return r and {'id':i,'k':'park','g':A.get(a,''),'name':re.sub(r'\[[^\]]*\]','',nk(c['camera_name'])).strip()[:40],'lat':round(float(c['lat']),3),'lon':round(float(c['lon']),3),'n':1,'r':r,'time':w.isoformat(),'by':'環境省 インターネット自然研究所の画像を縮小','url':f"{S}view_new.php?no={c['camera_no']}"}
    except Exception:return O.get(i)
  with cf.ThreadPoolExecutor(4) as e:return [v for v in e.map(one,C) if v]
def sg():
  N={'2701':'ウッドランズ・コーズウェイ（ジョホール方面）','2702':'ウッドランズ検問所','2704':'ウッドランズ高架','4703':'トゥアス・セカンドリンク','4712':'トゥアス・ウエストロードの先','4713':'トゥアス検問所','4798':'セントーサ・ゲートウェイ（市街方面）','4799':'セントーサ・ゲートウェイ（島方面）'};V=[]
  for c in json.loads(get('https://api.data.gov.sg/v1/transport/traffic-images'))['items'][0]['cameras']:
    w=dt.datetime.fromisoformat(c['timestamp']).astimezone(J);i=str(c['camera_id'])
    if not re.fullmatch(r'\d{3,6}',i) or not c['image'].startswith('https://images.data.gov.sg/api/traffic-images/') or now-w>dt.timedelta(hours=1):continue
    try:r=save('sg-'+i,get(c['image']))
    except Exception:continue
    if r:V.append({'id':'sg-'+i,'k':'sg','g':'シンガポール','name':N.get(i,'道路カメラ '+i),'lat':round(c['location']['latitude'],3),'lon':round(c['location']['longitude'],3),'n':1,'r':r,'time':w.isoformat(),'by':'シンガポール陸上交通庁 data.gov.sg（Open Data Licence）','url':'https://data.gov.sg/'})
  return V
L=[]
for k,f in(('road',road),('park',park),('sg',sg)):
  try:v=f();assert v;print(k,len(v))
  except Exception as e:v=[c for c in old.get('list',[]) if c['k']==k];print(k,'failed',repr(e)[:160])
  L+=v
L=[c for c in L if os.path.exists(f"cam/{c['id']}.jpg")];ok={c['id'] for c in L}
for f in os.listdir('cam'):
  if re.match(r'(road|park|sg)-',f) and f[:-4] not in ok:os.remove('cam/'+f)
json.dump({'updated':now.replace(microsecond=0).isoformat(),'list':L},open(p,'w'),ensure_ascii=False,separators=(',',':'))
