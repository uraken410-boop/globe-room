# ニュース動画：報道各社の公式YouTubeチャンネルの新着（RSS）。ほかのページでの再生を許可している動画だけを載せる
import concurrent.futures as cf,datetime,json,os,re,sys,time,urllib.error,urllib.request as U,xml.etree.ElementTree as X
p=sys.argv[1];Z=datetime.timezone(datetime.timedelta(hours=9));now=datetime.datetime.now(Z);L=json.load(open(p)) if os.path.exists(p) else {};old={x['id']:x for x in L.get('list',[])};ng=dict(L.get('ng',{}))
C=[('UCuTAXTexrhetbOe3zgskJBQ','日テレNEWS','ja',14),('UCGCZAYq5Xxojl_tSXcVJhiQ','ANNニュース','ja',14),('UC6AG81pAkf6Lbi_1VC5NmPA','TBS NEWS DIG','ja',14),('UCoQBJMzcwmXrRSHBFAlTsIw','FNNプライムオンライン','ja',14),('UCkKVQ_GNjd8FbAuT6xDcWgg','テレ東BIZ','ja',10),('UCNye-wNBqNL5ZzHSJj3l8Bg','Al Jazeera English','en',6),('UCknLrEdhRCp1aegoMqRaCZg','DW News','en',6),('UCQfwfsi5VrQ8yKZ-UWmAEFg','FRANCE 24 English','en',6),('UC83jt4dlz1Gjl58fzQrrKZg','CNA','en',6)]
A='{http://www.w3.org/2005/Atom}';Y='{http://www.youtube.com/xml/schemas/2015}'
def get(u,n=4):
  for i in range(n):
    try:return U.urlopen(U.Request(u,headers={'User-Agent':'Mozilla/5.0 (globe-room)'}),timeout=20).read()
    except urllib.error.HTTPError as e:
      if e.code in(401,403,404) or i==n-1:raise
    except Exception:
      if i==n-1:raise
    time.sleep(1.5*(i+1))
def ch(c):
  try:r=X.fromstring(get('https://www.youtube.com/feeds/videos.xml?channel_id='+c[0]))
  except Exception as e:print(c[1],repr(e)[:80]);return [x for x in old.values() if x['ch']==c[1]]
  o=[]
  for e in r.iter(A+'entry'):
    i=e.findtext(Y+'videoId') or '';t=re.sub(r'\s+',' ',e.findtext(A+'title') or '').strip();d=datetime.datetime.fromisoformat(e.findtext(A+'published')).astimezone(Z);l=e.find(A+'link')
    if not re.fullmatch(r'[\w-]{11}',i) or now-d>datetime.timedelta(hours=48) or i in ng or re.search(r'#?shorts',t,re.I) or '/shorts/' in (l.get('href') if l is not None else ''):continue
    s=e.find('.//{http://search.yahoo.com/mrss/}statistics')
    if s is not None and s.get('views')=='0':continue   # まだ始まっていない予告
    if i not in old:
      try:get('https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v='+i,3)
      except urllib.error.HTTPError as x:
        if x.code in(401,403,404):ng[i]=now.date().isoformat()
        continue
      except Exception:continue
    o.append({'id':i,'t':t[:110],'ch':c[1],'g':c[2],'d':d.isoformat(),'lv':int(bool(re.search(r'ライブ|生配信|LIVE\b|livestream',t,re.I)))})
    if len(o)>=c[3]:break
  return o
with cf.ThreadPoolExecutor(3) as x:V=[a for r in x.map(ch,C) for a in r]
assert len(V)>5
c=(now-datetime.timedelta(days=4)).date().isoformat();json.dump({'updated':now.replace(microsecond=0).isoformat(),'list':sorted(V,key=lambda x:x['d'],reverse=True),'ng':{k:v for k,v in ng.items() if v>c}},open(p,'w'),ensure_ascii=False,separators=(',',':'))
print('video',len(V),'ng',len(ng))
