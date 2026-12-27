# 尖閣諸島の周辺の中国海警局の船：海上保安庁の月ごとのPDF（日ごとの隻数、公共データ利用規約 PDL1.0）と、八重山日報の記事一覧（船番と連続日数。数字と見出しとリンクだけ）
# 新聞は約10分に1回、海上保安庁の表は1時間に1回だけ読む。海上保安庁の巡視船の位置や動きは取り込まない
import datetime,html,json,os,re,sys,time,unicodedata,urllib.request as U
p=sys.argv[1];R=os.path.dirname(os.path.abspath(__file__));Z=datetime.timezone(datetime.timedelta(hours=9));now=datetime.datetime.now(Z)
KB='https://www.kaiho.mlit.go.jp/mission/senkaku/';YB='https://www.yaeyama-nippo.co.jp/category/%E6%94%BF%E6%B2%BB%E3%81%A8%E7%B5%8C%E6%B8%88/%E5%B0%96%E9%96%A3'
nk=lambda s:unicodedata.normalize('NFKC',s)
def get(u):return U.urlopen(U.Request(u,headers={'User-Agent':'globe-room/1.0 (+https://github.com/uraken410-boop/globe-room)'}),timeout=30).read()
def upto(b):   # 表がいつの時点のものか（「12/24 現在」）
  import io,pypdf
  m=re.search(r'(\d{1,2})/(\d{1,2})\s*現在',nk(pypdf.PdfReader(io.BytesIO(b)).pages[0].extract_text()));return m and (int(m[1]),int(m[2]))
def month(b):   # 1か月分のPDF → [[日,接続水域,領海],…]。PDFに書かれた月の合計と合わなければ使わない
  import io,pypdf
  L=[];pypdf.PdfReader(io.BytesIO(b)).pages[0].extract_text(visitor_text=lambda t,c,m,f,s:L.append((m[4],m[5],nk(t).strip())) if t.strip() else None)
  N=[(x,y,int(t)) for x,y,t in L if re.fullmatch(r'\d{1,3}',t)];y0=min(y for x,y,t in L if 'のべ' in t);y1=max(y for x,y,t in L if t=='接続水域入域');V=[n for n in N if y0+25<n[1]<y1]
  D={}
  for lo,hi,c0,c1,t0,t1 in((115,150,175,235,240,310),(310,345,370,430,440,560)):
    for x,y,d in V:
      if lo<x<hi and 1<=d<=31:
        c=[n for a,b2,n in V if abs(b2-y)<8 and c0<a<c1];t=[n for a,b2,n in V if abs(b2-y)<8 and t0<a<t1]
        if c or t:D[d]=[d,(c or t)[0]]+([t[0]] if t else [])
  F=sorted((n for n in N if y0-8<n[1]<y0+25),key=lambda n:(-round(n[1]/6),n[0]));S=[len(D),sum(v[1] for v in D.values()),sum(len(v)>2 for v in D.values()),sum(v[2] for v in D.values() if len(v)>2)]
  T=[n[2] for n in sorted(F,key=lambda n:(-n[1],n[0]))]
  assert T==S or (T==S[:2] and not S[2]) or T==S[:2]+[0,0],f'合計が合わない {T} {S}'
  return [D[d] for d in sorted(D)]
def post(u,t,s,w):   # 記事1本 → 日付、隻数、連続日数、船番、領海侵入。数がそろわない船番は入れない
  s=nk(s);T=nk(t);o={'u':u,'w':w,'t':T[:60]};W=datetime.datetime.fromisoformat(w)
  if not re.search('海警',s) or not re.search('航行|侵入|交代|確認',s):return o
  m=re.search(r'(?:(\d{1,2})月)?(\d{1,2})日(?:に)?[、午]|(?:(\d{1,2})月)?(\d{1,2})日',s)
  if not m:return o
  mo,d=m[1] or m[3],int(m[2] or m[4]);q=W.date()
  for i in range(-1,8):   # 日付の書き間違いで、記事が翌日になっていることがある
    e=q-datetime.timedelta(days=i)
    if e.day==d and (not mo or e.month==int(mo)):break
  else:return o
  if re.search('確認されなかった|確認されていない',s) and not re.search('隻が航行',s):   # 船がいなかった日（連続日数の途切れ）
    z=re.search(r'(?:(\d{1,2})月)?(\d{1,2})日に?(?:は)?、?中国海警局の(?:艦船|船).{0,12}確認され(?:なかった|ていない)',s)
    if z:
      for i in range(8):
        e=W.date()-datetime.timedelta(days=i)
        if e.day==int(z[2]):o['z']=e.isoformat();break
    return o
  n=re.search(r'(?:艦船|船|の)\s*(\d+)隻',s);k=re.search(r'(\d+)日連続(?!で、今年)',s)
  P=[x for x in re.split('。|\n',s) if not re.search('入れ替わり|水域を出た|水域から出|領海を出た',x) or re.search('相次いで侵入|が航行',x)];S=[]
  for x in P:
    for c in re.findall(r'海警\s?(\d{4,5})',x):
      if c not in S:S.append(c)
  c=int(n[1]) if n else len(S)
  if re.search(r'領海に.{0,30}侵入した|領海侵入したのは',s) and not re.search(r'領海侵入したが',s):o['x']=1
  if 0<c<20:o['n']=c
  if k and not o.get('x'):o['k']=int(k[1])
  if S and len(S)==c:o['s']=S
  if o.get('n') or o.get('x'):o['d']=e.isoformat()
  return o
def posts(t):
  O=[];H={}
  for u,b in re.findall(r'<a[^>]+href="(https://www\.yaeyama-nippo\.co\.jp/article/\d+)"[^>]*>(.*?)</a>',t,re.S):
    s=re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',b))).strip()
    if s:H.setdefault(u,[]).append(s)
  for u,A in H.items():
    b=max(A,key=len);m=re.search(r'(\d{4})/(\d\d)/(\d\d) (\d\d:\d\d)$',b);t=min((a for a in A if len(a)>5),key=len)
    if m and len(b)>60 and t!=b and re.search('尖閣|海警',t+b):O.append(post(u,t,b[:m.start()],f'{m[1]}-{m[2]}-{m[3]}T{m[4]}:00+09:00'))
  return O
def news(t,K):   # 一覧ページは更新が遅れるので、トップページの見出しから新しい記事を拾う（1回に3本まで）
  O=[]
  for u,b in re.findall(r'<a[^>]+href="(https://www\.yaeyama-nippo\.co\.jp/article/\d+)"[^>]*>(.*?)</a>',t,re.S):
    if '尖閣' not in b or u in K or u in {x['u'] for x in O} or len(O)>2:continue
    a=get(u).decode('utf8','replace');w=re.search(r'published_time" content="([^"]+)',a);t1=re.search(r'<title>([^<|]+)',a);c=re.search(r'<div class="contents__article">(.*?)<!-- contents article -->',a,re.S)
    if w and t1 and c:O.append(post(u,html.unescape(t1[1]).strip(),re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',c[1]))).strip(),w[1]));time.sleep(1)
  return O
def merge(a,b):
  M={x['u']:x for x in a};M.update({x['u']:x for x in b});cut=(now-datetime.timedelta(days=100)).isoformat();return sorted((x for x in M.values() if x['w']>cut),key=lambda x:x['w'],reverse=True)
if __name__=='__main__':
  S=json.load(open(R+'/senkaku_hist.json'));L=json.load(open(p)) if os.path.exists(p) else {}
  if L.get('v')==1 and now-datetime.datetime.fromisoformat(L['updated'])<datetime.timedelta(minutes=9):print('senkaku fresh');sys.exit()
  old=lambda k,m:k not in L.get('ok',{}) or now-datetime.datetime.fromisoformat(L['ok'][k])>datetime.timedelta(minutes=m)
  h={**S['h'],**L.get('h',{})};y=merge(S['y'],L.get('y',[]));ok=dict(L.get('ok',{}));er=[];asof=L.get('asof','')
  a=now.date().replace(day=1);b=(a-datetime.timedelta(days=1)).replace(day=1)
  for q in(b,a) if old('kaiho',55) else ():
    k=q.strftime('%Y-%m')
    try:
      f=get(f'{KB}data_R{q.year-2018}_{q.month}.pdf');r=month(f);t=upto(f)
      if len(r)>=len(h.get(k,[])):h[k]=r
      if t and t[0]==q.month:asof=max(asof,f'{k}-{t[1]:02}')
      ok['kaiho']=now.isoformat(timespec='seconds')
    except Exception as e:er.append(f'海上保安庁 {k}: {repr(e)[:80]}')
  try:
    if old('list',55):r=posts(get(YB).decode('utf8','replace'));assert r,'記事が読めない';y=merge(y,r);ok['list']=now.isoformat(timespec='seconds')
    y=merge(y,news(get('https://www.yaeyama-nippo.co.jp/').decode('utf8','replace'),{x['u'] for x in y}));ok['yaeyama']=now.isoformat(timespec='seconds')
  except Exception as e:er.append('八重山日報: '+repr(e)[:80])
  # いつもとの比較、交代の間隔、波との関係（senkaku_stats.py）。失敗したら前の結果を残す
  wr=dict(L.get('wr',{}));an=L.get('an')
  try:
    WF=json.load(open(R+'/senkaku_wave.json'))['d']
    if old('wave',360):
      d=json.loads(get('https://marine-api.open-meteo.com/v1/marine?latitude=25.8&longitude=123.5&daily=wave_height_max&timezone=Asia%2FTokyo&past_days=20&forecast_days=1'))['daily']
      wr.update({k:round(v,1) for k,v in zip(d['time'],d['wave_height_max']) if v is not None and k<now.date().isoformat() and k not in WF});ok['wave']=now.isoformat(timespec='seconds')
  except Exception as e:er.append('波: '+repr(e)[:80])
  try:
    import senkaku_stats
    if asof:an=senkaku_stats.stats(h,asof,{**json.load(open(R+'/senkaku_wave.json'))['d'],**wr})
  except Exception as e:er.append('比較: '+repr(e)[:80])
  for e in er:print(e)
  json.dump({'v':1,'updated':now.isoformat(timespec='seconds'),'ok':ok,'asof':asof,'src':'海上保安庁「中国海警局に所属する船舶等の動向」を加工して作成／八重山日報（第11管区海上保安本部の発表）','url':KB+'senkaku.html','h':dict(sorted(h.items())),'y':y,'wr':wr,'an':an},open(p,'w'),ensure_ascii=False,separators=(',',':'))
  print('senkaku',len(h),len(y));sys.exit(1 if not ok else 0)
