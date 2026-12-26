# 公表ずみの発表を約10分おきに取り込む。統合幕僚監部（中国・ロシアの艦艇だけ）と USNI News の週1回の記事（空母と強襲揚陸艦の海域だけ）
# 自衛隊・米軍・海保の船の今の位置は扱わない。読み取りに少しでも合わない所があれば、その発表は入れずに飛ばす
import datetime,html,io,json,math,os,re,sys,unicodedata,urllib.request as U,xml.etree.ElementTree as X
Z=datetime.timezone(datetime.timedelta(hours=9));UA='globe-room/1.0 (+https://github.com/uraken410-boop/globe-room)'
def get(u):return U.urlopen(U.Request(u,headers={'User-Agent':UA}),timeout=30).read(8000000)
nf=lambda s:unicodedata.normalize('NFKC',s)
REF='対馬 宮古島 与那国島 喜界島 奄美大島 沖ノ島 久米島 沖縄本島 魚釣島 大正島 西表島 石垣島 波照間島 都井岬 佐多岬 種子島 屋久島 下甑島 男女群島 宗谷岬 礼文島 襟裳岬 龍飛崎 竜飛崎 尻屋崎 奥尻島 積丹岬 神威岬 納沙布岬 舳倉島 隠岐 佐渡島 犬吠埼 御蔵島 八丈島 三宅島 父島 沖ノ鳥島 沖大東島 南鳥島'.split()
B8=['北','北東','東','南東','南','南西','西','北西'];D8=dict((b,i) for i,b in enumerate(B8))
RT=[('miyako',r'沖縄本島と宮古島',3),('amami',r'奄美大島と横当島',5),('yonaguni_iriomote',r'与那国島と西表島',1),('taiwan_gap',r'与那国島と台湾',4),('tsushima','対馬海峡',1),('soya','宗谷海峡',2),('tsugaru','津軽海峡',2),('osumi','大隅海峡',2)]
CD={'空母':'CV','ミサイル巡洋艦':'CG','ミサイル駆逐艦':'DDG','駆逐艦':'DD','フリゲート':'FFG','コルベット':'FFL','小型フリゲート':'FFL','潜水艦':'SS','ドック型揚陸艦':'LPD','ヘリコプター揚陸艦':'LHD','揚陸艦':'LPD','戦車揚陸艦':'LST','補給艦':'AOR','高速戦闘支援艦':'AOE','情報収集艦':'AGI','測量艦':'AGS','海洋観測艦':'AGS','救難船':'ATS','潜水艦救難艦':'ATS'}
KIND='|'.join(sorted(CD,key=len,reverse=True))
SHIP=re.compile(r'(?:([ァ-ヴー・IVX]+級)(改)?)?('+KIND+r')(?:「([^」\d]+)」)?(?:(\d+)隻)?\(艦番号((?:「\d+」(?:及び|、|・)?)+)\)')
DATE=r'(?:(\d+)月)?(\d+)日\([日月火水木金土]\)'
rom=lambda c:re.sub('III|II|IV|I',lambda m:{'III':'Ⅲ','II':'Ⅱ','IV':'Ⅳ','I':'Ⅰ'}[m[0]],c)
def tm(s):
  m=re.search(r'(午前|午後)(\d+)時',s)
  return None if '正午' not in s and not m else 12 if '正午' in s else int(m[2])%12+(12 if m[1]=='午後' else 0)
def pdftext(b):
  from pypdf import PdfReader
  return ''.join(p.extract_text() for p in PdfReader(io.BytesIO(b)).pages)
def parse(t):
  """発表の文章から [(国, 級, 艦種, 名前, 番号, [記録])] と、警戒監視にあたった部隊を返す。合わないときは None"""
  t=re.sub(r'\s+','',nf(t));m=re.search(r'令和(\d+)年(\d+)月(\d+)日\([日月火水木金土]\)',t)
  if not m or '艦艇の動向' not in t:return None
  Y=2018+int(m[1]);t=t[m.start():];e=t.find('防衛省・自衛隊は')
  if e<0:return None
  w=re.match(r'防衛省・自衛隊は、?(.*?)により',t[e:]);body=re.sub(r'\((?:[^()]{1,6}[都道府県])\)','',re.sub(r'^令和\d+年','',t[:e]))
  units='、'.join(f'「{a}」（{b}）' for a,b in re.findall(r'「([^」]+)」\(([^)]+)\)',w[1])) if w else ''
  mo=int(m[2]);cur=None;O={};grp=[];S=[s for s in body.split('。') if s]
  def day(s):
    nonlocal mo
    x=re.findall(DATE,s)
    if not x:return None
    a,b=x[-1]
    if a:mo=int(a)
    return datetime.date(Y,mo,int(b))
  for s in S:
    if '同一である' in s or s.startswith('なお'):continue
    ds=day(s) or cur
    if not ds:return None
    first='海軍' in s and SHIP.search(s)
    if first:
      sh=[];last='中国' if '中国海軍' in s else 'ロシア'
      for q in SHIP.finditer(s):
        k=[(n.group(0),n.start()) for n in re.finditer('中国海軍|ロシア海軍',s) if n.start()<q.start()];na=k[-1][0][:-2] if k else last
        N=re.findall(r'\d+',q[6])
        if q[5] and int(q[5])!=len(N):return None
        sh+=[(na,(q[1] or '')+(q[2] or ''),q[3],q[4] or '',n) for n in N]
      if s.count('艦番号')!=len(SHIP.findall(s)):return None
      c=re.search(r'の?計(\d+)隻',s)
      if c and int(c[1])!=len(sh) or not c and len(sh)>1 and not re.search(r'\d+隻',s):return None
      cur=ds;grp=[(x[0],x[4]) for x in sh]
      for x in sh:O.setdefault((x[0],x[4]),[(x[0],rom(x[1]),*x[2:]),[]])
      r=re.search(r'('+'|'.join(REF)+r')の([東西南北]{1,3})約(\d+)km',s);d=re.search(r'([東西南北]{1,2})進する',s);h=tm(s)
      if r and d and d[1] in D8:rec={'t':ds.isoformat()+(f'T{h:02d}:00' if h is not None else ''),'ref':r[1],'brg':r[2],'km':int(r[3]),'to':d[1]}
      else:rec=None
      who=grp
    else:
      rec=None;q=re.search(r'\(艦番号((?:「\d+」)+)\)',s);who=[g for g in grp if g[1] in re.findall(r'\d+',q[1])] if q else grp
      if not grp:return None
      if q and not who:return None
    if rec:
      for g in who:O[g][1].append(rec)
    if '反転' in s:continue   # 向きが途中で変わる文は、通過として数えない
    for k,p,plus in RT:
      z=re.search(p+r'[^、。]*?を([東西南北]{1,2})進し',s)
      if z and z[1] in D8:
        a=(D8[z[1]]-plus)%8;a=min(a,8-a)
        if a!=2:
          for g in who:O[g][1].append({'t':ds.isoformat(),'route':k,'dir':1 if a<2 else -1})
  R=[(*x,r) for x,r in O.values()]
  return (R,units) if R and all(x[5] for x in R) else None
# USNI News
SEA={'Arabian Sea':('アラビア海',16,63.5,5.5),'North Arabian Sea':('アラビア海北部',21,63,3.5),'South China Sea':('南シナ海',14,114.5,5),'Philippine Sea':('フィリピン海',19,131,6.5),'East China Sea':('東シナ海',29,125,3),'Sea of Japan':('日本海',40,134.5,3.5),'Western Pacific':('西太平洋',18,145,9),'Pacific':('太平洋',22,-160,10),'Eastern Pacific':('東太平洋',30,-124,6),'Indian Ocean':('インド洋',-5,78,10),'Red Sea':('紅海',19.5,38.6,3),'Gulf of Aden':('アデン湾',12.3,48,2.5),'Persian Gulf':('ペルシャ湾',26.8,51.5,2),'Gulf of Oman':('オマーン湾',24.8,58.5,1.5),'Mediterranean Sea':('地中海',35.5,18,5),'Eastern Mediterranean Sea':('地中海東部',34,30,3),'Eastern Mediterranean':('地中海東部',34,30,3),'Adriatic Sea':('アドリア海',42.8,15.8,2),'Caribbean Sea':('カリブ海',15,-73,6),'Caribbean':('カリブ海',15,-73,6),'Baltic Sea':('バルト海',57,19.5,3),'North Sea':('北海',56,3,3),'Norwegian Sea':('ノルウェー海',67,3,5),'Atlantic Ocean':('大西洋',35,-45,10),'Western Atlantic':('大西洋西部',34,-70,6),'Atlantic':('大西洋',35,-45,10),'Eastern Atlantic':('大西洋東部',40,-18,6),'Bay of Bengal':('ベンガル湾',14,88,5),'Andaman Sea':('アンダマン海',10.5,95.5,3),'Coral Sea':('珊瑚海',-17,153,5),'Southern Pacific':('南太平洋',-20,-140,10),'Gulf of Thailand':('タイランド湾',10,101.5,2)}
PORT={'Yokosuka':('横須賀に入港中',35.29,139.67),'Sasebo':('佐世保に入港中',33.16,129.72),'Singapore':('シンガポールに寄港',1.3,103.85),'Map Ta Phut':('タイのマプタプットに寄港',12.65,101.15),'Laem Chabang':('タイのレムチャバンに寄港',13.08,100.88),'Phuket':('タイのプーケットに寄港',7.9,98.3),'Guam':('グアムに寄港',13.45,144.66),'Busan':('韓国の釜山に寄港',35.1,129.08),'Manila':('フィリピンのマニラに寄港',14.55,120.9),'Pearl Harbor':('パールハーバーに寄港',21.35,-157.95),'Souda Bay':('ギリシャのソウダ湾に寄港',35.5,24.1),'Bahrain':('バーレーンに寄港',26.2,50.6)}
CAP={'CVN-68':'ニミッツ','CVN-69':'ドワイト・D・アイゼンハワー','CVN-70':'カール・ビンソン','CVN-71':'セオドア・ルーズベルト','CVN-72':'エイブラハム・リンカーン','CVN-73':'ジョージ・ワシントン','CVN-74':'ジョン・C・ステニス','CVN-75':'ハリー・S・トルーマン','CVN-76':'ロナルド・レーガン','CVN-77':'ジョージ・H・W・ブッシュ','CVN-78':'ジェラルド・R・フォード','CVN-79':'ジョン・F・ケネディ','LHA-6':'アメリカ','LHA-7':'トリポリ','LHA-8':'ブーゲンビル','LHD-1':'ワスプ','LHD-2':'エセックス','LHD-3':'キアサージ','LHD-4':'ボクサー','LHD-5':'バターン','LHD-7':'イオー・ジマ','LHD-8':'マキン・アイランド'}
MON={m:i+1 for i,m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())}
def usni(title,link,body):
  """海域の見出しごとに空母と強襲揚陸艦をまとめる。米本土の港と、場所の決まらないものは入れない"""
  m=re.search(r'Fleet and Marine Tracker: ([A-Z][a-z]{2})[a-z]*\.? (\d+), (\d{4})',title)
  if not m:return None
  date=f'{m[3]}-{MON[m[1]]:02d}-{int(m[2]):02d}';G={};done=set();miss=[]
  P=re.split(r'<h2[^>]*>(.*?)</h2>',body,flags=re.S);tx=lambda s:re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',s))).strip()
  for h,b in zip(P[1::2],P[2::2]):
    h=re.sub(r'^In (the )?','',tx(h));b=re.sub(r'<figure.*?</figure>|<figcaption.*?</figcaption>','',b,flags=re.S)
    for l in re.split(r'</p>|</li>|<br ?/?>|</h3>',b):
      l=tx(l)
      if re.search(r'\bphoto\b',l,re.I):continue
      for s in re.split(r'(?<=[a-z\)]\.) (?=[A-Z])',l):
        for c in re.findall(r'\((CVN-\d+|LHA-\d+|LHD-\d+)\)',s):
          if c in done or c not in CAP:continue
          if re.search(r'\breturned\b|homecoming|departed (?:from )?(?:San Diego|Norfolk)|maintenance|workups?|pre-deployment',s):done.add(c);continue
          pl=h if h not in('Japan',) else s
          p=next((k for k in PORT if k in pl or (re.search(r'\b(in port|pulled into|port (?:visit|call)|moored)\b',s) and k in s)),None);z=None
          if p:z=(p,*PORT[p],0)
          else:
            k=h if h in SEA else next((k for k in sorted(SEA,key=len,reverse=True) if k in s),None) if h=='Japan' else None
            if k:z=(k,*SEA[k])
          done.add(c)
          if not z:miss.append(c);continue
          G.setdefault(z[0],[re.sub(r'\W+','-',z[0].lower()),*z[1:],[]])[5].append(('空母' if c[0]=='C' else '強襲揚陸艦')+CAP[c]+f'（{c}）')
  return {'date':date,'url':link,'src':'USNI News（米海軍協会のニュース）','list':list(G.values()),'miss':miss} if sum(len(g[5]) for g in G.values())>=2 else None
def feed(u):
  V=[]
  for i in X.fromstring(get(u)).iter('item'):
    c=i.find('{http://purl.org/rss/1.0/modules/content/}encoded');r=c is not None and c.text and usni(i.findtext('title') or '',i.findtext('link') or '',c.text)
    if r:V.append(r)
  return max(V,key=lambda r:r['date'],default=None)
def main(p):
  now=datetime.datetime.now(Z);iso=now.replace(microsecond=0).isoformat();L=json.load(open(p)) if os.path.exists(p) else {};S=L.setdefault('js',{});L['v']=1
  try:
    b=get('https://www.mod.go.jp/js/press/index.html').decode('utf8','replace');cut=(now.date()-datetime.timedelta(days=21)).strftime('%Y%m%d');n=0
    for m in re.finditer(r'<a[^>]*href="(/js/pdf/\d{4}/p(\d{8})_\d+\.pdf)"[^>]*>(.*?)</a>',b,re.S):
      u='https://www.mod.go.jp'+m[1]
      if u in S or m[2]<cut or m[2]>now.strftime('%Y%m%d') or n>=8:continue
      if not re.search(r'(中国|ロシア).*艦艇',nf(re.sub('<[^>]+>','',m[3]))):continue
      n+=1
      try:r=parse(pdftext(get(u)))
      except Exception as e:print('pdf',m[1],repr(e)[:80]);continue
      S[u]={'t':nf(re.sub('<[^>]+>','',m[3])).strip()[:60],'d':f'{m[2][:4]}-{m[2][4:6]}-{m[2][6:]}','r':r and r[0],'w':r and r[1],'at':iso}
      print(m[1],'ok' if r else '読み取れず')
    L['js']={u:v for u,v in S.items() if v['d'].replace('-','')>=cut};L['ok']=iso
  except Exception as e:print('js failed',repr(e)[:120])
  if now-datetime.datetime.fromisoformat(L.get('ut') or '2026-01-01T00:00:00+09:00')>datetime.timedelta(minutes=28):
    for u in('https://news.usni.org/feed','https://news.usni.org/category/fleet-tracker/feed'):
      try:
        r=feed(u);L['ut']=iso
        if r and r['date']>=(L.get('us') or {}).get('date',''):L['us']=r
      except Exception as e:print('usni failed',repr(e)[:120])
  json.dump(L,open(p,'w'),ensure_ascii=False,separators=(',',':'))
  # live.json と pub.json に重ねる。人が入れた記録があるものは、そちらを優先する
  if os.path.exists('live.json'):
    D=json.load(open('live.json'));F=D.setdefault('fleet',[]);E=D.setdefault('events',[]);have={u for f in F for s in f['s'] for u in [s.get('url')]};ev={e.get('url') for e in E};W={}
    for u,v in sorted(L['js'].items()):
      if v.get('w'):W[u]=v['w']
      if u in have or u in ev:continue
      if not v['r']:   # 読み取れなかった発表は、題名だけを新着に出す
        E.insert(0,{'date':v['d'],'who':'ロシア' if 'ロシア' in v['t'] and '中国' not in v['t'] else '中国','kind':'ship','text':v['t']+'（くわしくは発表へ）','route':'','dir':1,'src':'統合幕僚監部（自動）','url':u});continue
      for na,cl,ki,nm,no,rec in v['r']:
        f=next((f for f in F if f['nation']==na and f['no']==no),None)
        if not f:f={'nation':na,'no':no,'cls':cl or '級名の発表なし','kind':ki,'code':CD[ki],'name':nm,'s':[]};F.append(f)
        dup=lambda x:'route' in x and any(y.get('route')==x['route'] and y.get('dir')==x['dir'] and abs((datetime.date.fromisoformat(y['t'][:10])-datetime.date.fromisoformat(x['t'][:10])).days)<2 for y in f['s'])
        f['s']=sorted(f['s']+[{**x,'url':u} for x in rec if not dup(x)],key=lambda x:x['t'] if 'T' in x['t'] else x['t']+'T23:59')
      x=v['r'][0];q=next((r for r in x[5][::-1] if 'route' in r),None);N=len(v['r']);E.insert(0,{'date':v['d'],'who':x[0],'kind':'ship','text':f'{x[2]}{"など" if N>1 else ""}{N}隻の動きを発表','route':q['route'] if q else '','dir':q['dir'] if q else 1,'src':'統合幕僚監部（自動）','url':u})
    D['events']=sorted(E,key=lambda e:e['date'],reverse=True);D['navy_ok']=L.get('ok');json.dump(D,open('live.json','w'),ensure_ascii=False)
    if os.path.exists('pub.json'):
      P=json.load(open('pub.json'));P['wt']={**W,**P['wt']}
      if L.get('us') and L['us']['date']>P['us']['date']:P['us']=L['us']
      json.dump(P,open('pub.json','w'),ensure_ascii=False,separators=(',',':'))
  print('naval',len(L['js']),(L.get('us') or {}).get('date'))
if __name__=='__main__':main(sys.argv[1])
