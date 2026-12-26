# GPSの乱れ：Noisefloor（The Intelligence Company）が公開する1日ごとの集計（ODbL 1.0、もとは adsb.lol）。1日1回だけ増えるので、2時間に1回見る
# 作った gnss.json も ODbL 1.0。機体は一機ごとに出さず、約45km幅のマスの割合だけ
import datetime,json,math,os,sys,urllib.error,urllib.request as U
import h3
p=sys.argv[1];Z=datetime.timezone(datetime.timedelta(hours=9));now=datetime.datetime.now(Z);iso=now.replace(microsecond=0).isoformat();L=json.load(open(p)) if os.path.exists(p) else {}
if L.get('v')!=1:L={}
if L and now-datetime.datetime.fromisoformat(L['updated'])<datetime.timedelta(minutes=118):print('gnss fresh');sys.exit()
def get(u):return json.load(U.urlopen(U.Request(u,headers={'User-Agent':'globe-room/1.0 (+https://github.com/uraken410-boop/globe-room)'}),timeout=90))
AR=[['日本の周り',24,46,123,146],['台湾の周り',20.5,27,117,123],['朝鮮半島',33.5,43,124,131.5],['南シナ海',4,20.5,106,120],['ミャンマーの周り',14,26,92,101],['インド・パキスタン',22,36,65,80],['ペルシャ湾・ホルムズ',22,31,47,60],['中東（地中海の東）',29,37.5,31,43],['黒海の周り',40.5,47,27,42],['バルト海の周り',53,61,17,31],['ヨーロッパ西部',42,56,-6,12],['米国本土',26,48,-123,-70]]
day=lambda d:get(f'https://github.com/metacog-osint/noise-floor/releases/download/pnt-data-{d[:7]}/{d}.map.json')
def one(d):
  m=day(d);C=m['cols'];i=[C.index(k) for k in('h3','aircraft','bad_live')];o=[];S=[[0,0] for _ in AR];n=0
  for r in m['cells']:
    c,a,b=(r[k] for k in i)
    if a<3:continue
    n+=1;la,lo=h3.cell_to_latlng(c)
    for s,(_,a0,a1,b0,b1) in zip(S,AR):
      if a0<=la<=a1 and b0<=lo<=b1:s[0]+=a;s[1]+=b
    if b>=2 and b/a>=.02:
      q=h3.cell_to_boundary(c)[0];g=math.degrees(math.atan2((q[1]-lo)*math.cos(math.radians(la)),q[0]-la))%60
      o.append([round(la,2),round(lo,2),round(g),round(b/a*100),a])
  return {'c':o,'s':S,'n':n}
D=L.get('days',{});W=[(now.astimezone(datetime.timezone.utc).date()-datetime.timedelta(days=k)).isoformat() for k in range(1,15)]
for d in W:
  if d in D:continue
  try:D[d]=one(d)
  except urllib.error.HTTPError as e:
    if e.code!=404:raise
D={d:D[d] for d in sorted(D) if d in W};assert D
s=get('https://noisefloor.theintelligence.company/data/standing.json')
st=[{'la':r['lat'],'lo':r['lon'],'n':r.get('label') or '','near':r.get('near') or '','at':r.get('near_at'),'ref':r.get('near_ref') or '','sh':r['share30_pct'],'since':r.get('listed_since') or '','first':bool(r.get('since_first_read')),'over':r.get('days_over'),'win':r.get('days_counted'),'q':r.get('series') or []} for r in s['regions']]
json.dump({'v':1,'updated':iso,'lic':'ODbL 1.0','credit':s and 'Contains data derived from adsb.lol (ODbL 1.0), processed by Noisefloor (noisefloor.theintelligence.company).','ar':AR,'days':D,'st':st,'std':s.get('day')},open(p,'w'),ensure_ascii=False,separators=(',',':'));print('gnss',len(D),len(st))
