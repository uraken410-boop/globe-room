# 報導者（The Reporter, Taiwan）PLA Incursions Tracker の公開API（CC BY 4.0、鍵なし）。1時間に1回だけ読む。
# 中国・ロシアの公表された動きだけ。民間船の一覧（参演民船）は使わない
import concurrent.futures as cf,datetime,json,math,os,re,sys,urllib.request as U
p=sys.argv[1];Z=datetime.timezone(datetime.timedelta(hours=9));now=datetime.datetime.now(Z);iso=now.replace(microsecond=0).isoformat();L=json.load(open(p)) if os.path.exists(p) else {}
if L.get('v')==3 and now-datetime.datetime.fromisoformat(L['updated'])<datetime.timedelta(minutes=58):print('pla fresh');sys.exit()
B='https://pla-tracker.twreporter.org/api/v1/';N=14
def get(u):return json.load(U.urlopen(U.Request(B+u,headers={'User-Agent':'globe-room/1.0 (+https://github.com/uraken410-boop/globe-room)'}),timeout=60))
def rdp(P,e):
  if len(P)<3:return P
  K={0,len(P)-1};S=[(0,len(P)-1)]
  while S:
    a,b=S.pop();(x0,y0),(x1,y1)=P[a][:2],P[b][:2];k=math.cos(math.radians(y0));dx,dy=(x1-x0)*k,y1-y0;q=dx*dx+dy*dy;m,j=0,0
    for i in range(a+1,b):
      x,y=(P[i][0]-x0)*k,P[i][1]-y0;t=max(0,min(1,(x*dx+y*dy)/q)) if q else 0;d=math.hypot(x-t*dx,y-t*dy)
      if d>m:m,j=d,i
    if m>e:K.add(j);S+=[(a,j),(j,b)]
  return [P[i] for i in sorted(K)]
flat=lambda P,n:[round(v,n) for q in P for v in q[:2]]
def lines(g):
  if not g:return []
  t=g['type'];c=g.get('coordinates')
  return [c] if t=='LineString' else c if t in('MultiLineString','Polygon') else [l for x in g['geometries'] for l in lines(x)] if t=='GeometryCollection' else []
JT={'無人機':'無人機','主戰機':'戦闘機','主、輔戰機':'戦闘機と支援機','輔戰機':'支援機','直升機':'ヘリコプター','轟炸機':'爆撃機'}
G={'china-coast-guard':'c','china-law-enforcement':'l','china-research':'r'}
def nm(s):
  s=re.sub(r'\s+',' ',s or '').strip();m=re.match(r'(?:CH(?:INA|IAN) ?COAST ?GUARD|HAI ?JING|CCG) ?(\d+)$',s,re.I)
  if m:return '海警'+m[1]
  for a,b in(('ZHONG ?GUO ?YU ?ZHENG','中国漁政'),('ZHONG ?GUO ?HAI ?JIAN','中国海監'),('HAI ?XUN','海巡'),('XIANG ?YANG ?HONG','向陽紅'),('HAI ?YANG ?DI ?ZHI','海洋地質')):
    m=re.match(a+r' ?(.*)$',s,re.I)
    if m:return (b+' '+m[1].strip()).strip()
  return s or '名前なし'
I=get('ships/index.json')['files'];D={}
for f in I:
  q=f['parameters']
  if q['group'] in G:D.setdefault(q['date'],[]).append((q['group'],f['href']))
days=sorted(D)[-N:];new=days[-2:];cg={d:v for d,v in (L.get('cg',{}) if L.get('v')==3 else {}).items() if d in days and d not in new}
def day(d):
  o=[]
  for g,h in D[d]:
    for f in get('ships/'+h)['features']:
      Q=[flat(rdp(l,.006),3) for l in lines(f['geometry']) if len(l)>1]
      if Q:o.append([G[g],f['properties']['mmsi'],nm(f['properties']['ship_name']),Q])
  B={}
  for a in o:   # 同じ船が2通りに記録されることがある。長いほうを使う
    if a[1] not in B or len(str(a[3]))>len(str(B[a[1]][3])):B[a[1]]=a
  return d,list(B.values())
with cf.ThreadPoolExecutor(3) as x:cg.update(x.map(day,[d for d in days if d not in cg]))
T=get('taiwan/daily-summary.json');tw=[[t['date'],t['aircraft_sorties'],t['crossed_median_line'],t['plan_ships'],t['official_ships'],t['source_url']] for t in T[-120:]]
ar={d:v for d,v in L.get('ar',{}).items() if d in {t[0] for t in tw[-N:-2]}}
def area(d):
  try:F=get(f'taiwan/days/{d}/activity.geojson')['features']
  except Exception:return d,None
  o=[]
  for f in F:
    q=f['properties'];k=sorted({JT.get(a['zh-TW'],a['zh-TW']) for a in q.get('aircraft_types') or []});g=lines(f['geometry'])
    if g:o.append([q['kind'],q.get('time_range') or '',q.get('sorties'),'、'.join(k),[flat(rdp(l,.004),3) for l in g]])
  return d,o
with cf.ThreadPoolExecutor(3) as x:ar.update((d,o) for d,o in x.map(area,[t[0] for t in tw[-N:] if t[0] not in ar]) if o is not None)
cut=(now.date()-datetime.timedelta(days=70)).isoformat();jp=[]
for f in get('japan/assets.geojson')['features']:
  q=f['properties']
  if (q.get('activity_date') or '')<cut or q['country_code'] not in('CN','RU'):continue
  g=[flat(l,3) for l in lines(f['geometry']) if len(l)>1]
  if g:jp.append([q['activity_date'],q.get('activity_end') or '',q['category'][0],q['country_code'],q.get('hull_number') or '',(q.get('class_name') or {}).get('en-US') or '',(q.get('aircraft_type') or {}).get('en-US') or q.get('hull_code') or '',q.get('count') or 1,round(q.get('accuracy_km') or 0),q['source_pdf'],g])
assert cg and tw
json.dump({'v':3,'updated':iso,'src':'報導者 The Reporter, Taiwan（CC BY 4.0）','cg':dict(sorted(cg.items())),'tw':tw,'ar':dict(sorted(ar.items())),'jp':jp},open(p,'w'),ensure_ascii=False,separators=(',',':'));print('pla',len(cg),len(jp))
