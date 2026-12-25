# 使い方: python3 globe.py world.json  世界の地震、自然災害、衛星の軌道、打ち上げ予定、宇宙天気を公開データで書き換える。標準のPythonとcurlだけで動く。失敗した項目は前の値を残す
import json,subprocess,sys,re,os,datetime as dt
p=sys.argv[1];L=json.load(open(p)) if os.path.exists(p) else {}
g=lambda u:json.loads(subprocess.run(['curl','-s','-f','-L','-m','60','--retry','2',u],capture_output=True,check=True).stdout)
J=dt.timezone(dt.timedelta(hours=9));now=dt.datetime.now(J)
iso=lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(J).replace(microsecond=0).isoformat()
D={'N':'北','S':'南','E':'東','W':'西','NE':'北東','NW':'北西','SE':'南東','SW':'南西','NNE':'北北東','NNW':'北北西','SSE':'南南東','SSW':'南南西','ENE':'東北東','ESE':'東南東','WNW':'西北西','WSW':'西南西'}
def ja(s):
  m=re.match(r'(\d+) km ([NSEW]+) of (.+)',s or '');return f'{m[3]} の{D.get(m[2],m[2])}{m[1]}km' if m else (s or '')
def quakes():
  V=[]
  for f in g('https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_week.geojson')['features']:
    a=f['properties'];x,y,z=f['geometry']['coordinates'];V.append({'id':f['id'],'time':dt.datetime.fromtimestamp(a['time']/1000,J).replace(microsecond=0).isoformat(),'mag':round(a['mag'],1),'place':ja(a['place']),'lon':round(x,2),'lat':round(y,2),'depth':round(z),'url':a['url']})
  assert V;L['quakes']=sorted(V,key=lambda q:q['time'],reverse=True)[:150]
K={'wildfires':'山火事','severeStorms':'台風・ハリケーン','volcanoes':'火山','seaLakeIce':'氷山','floods':'洪水','dustHaze':'砂じん','drought':'干ばつ','landslides':'土砂災害','snow':'大雪','tempExtremes':'極端な気温','waterColor':'水の変色','manmade':'その他','earthquakes':'地震'}
def nature():
  V=[]
  for e in g('https://eonet.gsfc.nasa.gov/api/v3/events?status=open&days=20&limit=400')['events']:
    G=[q for q in e['geometry'] if q['type']=='Point'];c=e['categories'][0]['id']
    if not G or c=='earthquakes':continue
    q=G[-1];V.append({'id':e['id'],'kind':c,'ja':K.get(c,'その他'),'name':e['title'],'time':iso(q['date']),'lon':round(q['coordinates'][0],2),'lat':round(q['coordinates'][1],2),'mag':q.get('magnitudeValue'),'unit':q.get('magnitudeUnit') or '','track':[[round(t['coordinates'][0],2),round(t['coordinates'][1],2)] for t in G[-24:]] if c=='severeStorms' else [],'url':(e['sources'] or [{'url':'https://eonet.gsfc.nasa.gov/'}])[0]['url']})
  L['nature']=V[:300]
W=[('stn','宇宙ステーション',r'^ISS \(ZARYA|^CSS \(TIANHE'),('wx','気象衛星',r'^(HIMAWARI|NOAA \d|METEOR M|METOP|GOES \d|FENGYUN|METEOSAT|ELEKTRO|SUOMI NPP|ARKTIKA|GEO-KOMPSAT|INSAT|EWS)'),('eo','地球観測衛星',r'^(LANDSAT|SENTINEL|TERRA$|AQUA$|AURA$|ALOS|GOSAT|GCOM|GPM|ICESAT|JASON|SWOT|SMAP|SMOS|CLOUDSAT|CALIPSO|OCO|AEOLUS|EARTHCARE|SPOT|CRYOSAT|CBERS|GRACE|PACE$|HODOYOSHI|KOMPSAT|FORMOSAT|SARAL|OCEANSAT|RISAT|RESOURCESAT|CARTOSAT|DEIMOS|PROBA|HAIYANG|SAOCOM|RADARSAT|TANDEM|TERRASAR)'),('sci','科学衛星',r'^(HST|HINODE|XRISM|SWIFT|FERMI|IXPE|CHEOPS|TESS|INTEGRAL|EINSTEIN|AKEBONO|ARASE|NUSTAR|IRIS$|AGILE|ASTROSAT|SPEKTR|DSX|TIMED|AIM$|ICON$|CASSIOPE)'),('nav','測位衛星',r'^(QZS|GALILEO|GSAT0|MICHIBIKI)')]
def sats():
  V={}
  for s in g('https://db.satnogs.org/api/tle/?format=json'):
    n=re.sub(r'^0 ','',s['tle0']).strip()
    if re.search(r' DEB|R/B|USA |IGS',n):continue
    for k,j,r in W:
      if re.match(r,n):V[s['norad_cat_id']]={'n':n,'k':k,'ja':j,'a':s['tle1'],'b':s['tle2']};break
  assert len(V)>20;L['sats']=list(V.values())
def launch():
  V=[]
  for r in g('https://ll.thespacedevs.com/2.2.0/launch/upcoming/?limit=20')['results']:
    a=r['pad'];V.append({'id':r['id'],'name':r['name'],'time':iso(r['net']),'prec':(r.get('net_precision') or {}).get('name',''),'status':r['status']['abbrev'],'by':r['launch_service_provider']['name'],'pad':a['location']['name'],'lat':round(float(a['latitude']),2),'lon':round(float(a['longitude']),2)})
  assert V;L['launch']=V
def space():
  k=g('https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json');s=g('https://services.swpc.noaa.gov/products/noaa-scales.json')
  L['space']={'kp':[[iso(x['time_tag']+'Z'),x['Kp']] for x in k[-16:]],'R':s['0']['R']['Scale'],'S':s['0']['S']['Scale'],'G':s['0']['G']['Scale'],'G1':s['1']['G']['Scale'],'time':iso(s['0']['DateStamp']+'T'+s['0']['TimeStamp']+'Z')}
Z=L.setdefault('fetched',{})
for f,h in ((quakes,0),(nature,.5),(sats,5),(launch,1),(space,0)):
  if f.__name__ in Z and (now-dt.datetime.fromisoformat(Z[f.__name__])).total_seconds()<h*3600:print(f.__name__,'skip');continue
  try:f();Z[f.__name__]=now.isoformat();print(f.__name__,'ok')
  except Exception as e:print(f.__name__,'failed',repr(e)[:160])
L['updated']=now.replace(microsecond=0).isoformat();json.dump(L,open(p,'w'),ensure_ascii=False,separators=(',',':'))
