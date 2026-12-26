# 世界の情勢：日本語の見出し（GDELT）、外務省の海外安全情報、災害の警報（GDACS）
import concurrent.futures as cf,datetime,html,io,json,os,re,sys,urllib.request as U,zipfile,xml.etree.ElementTree as X
from email.utils import parsedate_to_datetime as pd
p=sys.argv[1];R=os.path.dirname(os.path.abspath(__file__));Z=datetime.timezone(datetime.timedelta(hours=9));now=datetime.datetime.now(Z);iso=now.replace(microsecond=0).isoformat()
L=json.load(open(p)) if os.path.exists(p) else {};CC=json.load(open(R+'/countries.json'))['cc']
def get(u,t=40):return U.urlopen(U.Request(u,headers={'User-Agent':'globe-room (personal dashboard)'}),timeout=t).read()
NM=sorted(((v[0],k) for k,v in CC.items() if len(v[0])>1 and k!='JP'),key=lambda x:-len(x[0]))+[('米国','US'),('トランプ','US'),('ホワイトハウス','US'),('英国','GB'),('ガザ','PS'),('韓国','KR'),('北朝鮮','KP'),('ＵＡＥ','AE'),('UAE','AE'),('モスクワ','RU'),('プーチン','RU'),('ゼレンスキー','UA'),('キーウ','UA'),('北京','CN'),('習近平','CN'),('豪州','AU'),('テヘラン','IR'),('ネタニヤフ','IL')]
def where(t):
  s=[]
  for n,k in NM:
    if n in t and k not in s and k in CC and not (n=='インド' and 'インドネシア' in t) and not(n=='ギニア' and '赤道' in t):s.append(k)
  for w,k in (('米',"US"),('中国','CN'),('露','RU'),('ロ','')):
    if k=='US' and re.search(r'(^|[、・　 「])米|米(軍|大統領|政府|国防|国務|議会|中|朝|露|ロ)|日米',t) and k not in s:s.append(k)
  return s[:3]
KEY=re.compile(r'戦闘|戦争|軍|停戦|和平|首脳|政権|政府|会談|協議|防衛|死亡|輸出|合意|抗議|拘束|大使|議会|大統領|首相|外相|制裁|ミサイル|国連|侵攻|侵略|NATO|ＮＡＴＯ|空爆|攻撃|核|領空|領海|関税|クーデター|選挙|難民|テロ|爆発|無人機|ドローン|安保|同盟|海峡|人質|デモ|外交');NG=re.compile(r'プロ野球|サッカー|ドラマ|映画|アニメ|ゲーム|競馬|将棋|占い|芸能|俳優|五輪|Ｊリーグ|Jリーグ|レシピ|将軍|軍配|Wiki')
B='https://storage.googleapis.com/data.gdeltproject.org/gdeltv2/'
def one(k):
  try:
    z=zipfile.ZipFile(io.BytesIO(get(f'{B}{k}.translation.gkg.csv.zip',60)))
    if sum(i.file_size for i in z.infolist())>3e8:return []
    s=z.read(z.namelist()[0]).decode('utf8','replace')
  except Exception:return []
  o=[]
  for l in s.split('\n'):
    if 'srclc:jpn' not in l:continue
    r=l.split('\t');m=re.search(r'<PAGE_TITLE>(.*?)</PAGE_TITLE>',r[-1])
    if m and len(r)>9 and r[4].startswith('http'):o.append((k,r[3],r[4],html.unescape(m[1])))
  return o
def news():
  O=L.get('news',{});V={x['u']:x for x in O.get('list',[])};e=int(re.search(r'(\d{14})',get(B+'lastupdate-translation.txt').decode())[1]);u=datetime.timezone.utc;T=datetime.datetime.strptime(str(e),'%Y%m%d%H%M%S').replace(tzinfo=u);K=[]
  while len(K)<64 and T.strftime('%Y%m%d%H%M%S')>(O.get('cur','') if 'jp' in L else ''):K.append(T.strftime('%Y%m%d%H%M%S'));T-=datetime.timedelta(minutes=15)
  with cf.ThreadPoolExecutor(5) as x:A=[a for r in x.map(one,K) for a in r]
  CT=[('災害・気象',r'地震|津波|台風|大雨|豪雨|大雪|噴火|警報|避難|土砂|洪水|寒波|気象庁|猛暑|震度|積雪'),('防衛・安保',r'自衛隊|防衛|米軍|安保|ミサイル|海警|尖閣|領海|領空|護衛艦|軍事|北朝鮮|台湾|戦闘機|弾道'),('沖縄・九州',r'沖縄|那覇|石垣|宮古島|与那国|八重山|先島|九州|熊本|福岡|長崎|鹿児島|宮崎|大分|佐賀'),('経済',r'株|円安|円高|日銀|物価|賃上げ|企業|決算|関税|経済|金利|投資|輸出|市場|値上げ|半導体|景気'),('科学・IT',r'ＡＩ|AI|人工知能|宇宙|ロケット|JAXA|ＪＡＸＡ|NASA|研究|大学|サイバー|衛星|スマホ|量子|ロボット|発見'),('政治',r'首相|内閣|国会|自民|立憲|維新|選挙|知事|議員|法案|政府|外相|官房|与党|野党|予算'),('社会',r'逮捕|事故|火災|裁判|判決|警察|死亡|事件|容疑|停電|鉄道|学校|病院|行方不明|送検')]
  G={x['u']:x for x in L.get('jp',{}).get('list',[])};H={re.sub(r'\W','',x['t'])[:12] for x in G.values()}
  for k,s,url,t in A:
    t=re.sub(r'\s+',' ',t).strip();t=re.split(r'\s?[|｜]\s?|\s-\s|\s[:：]\s|[:：](?=[^：]*(?:新聞|ニュース|コム|オンライン|デジタル|新聞社)$)',t)[0].strip();h=re.sub(r'\W','',t)[:12]
    t=re.sub(r'^(ASCII\.jp|動画)[:：]','',t)
    if len(t)<12 or h in H or NG.search(t) or re.search(r'ameblo|note\.com|fc2|hatena|livedoor|jcp\.or|jimin|komei|cdp-|ishin|prtimes|atpress|gendai|asagei|cyzo|jprime',s) or re.search(r'ラグビー|駅伝|スポーツ|サッカー|野球|模型|イベント開催|株式会社',t) or re.search(r'[<>]|芸能|ドラマ|アイドル|俳優|女優|競馬|占い|レシピ|グルメ|PR TIMES|プレスリリース|セール|キャンペーン|予想|選手|監督|優勝|歌手|映画|アニメ|ゲーム|新発売|不倫|結婚|グラビア',t):continue
    g=[n for n,q in CT if re.search(q,t)]
    if g:H.add(h);G[url]={'t':t[:90],'u':url,'s':s[:40],'g':g[:2],'d':datetime.datetime.strptime(k,'%Y%m%d%H%M%S').replace(tzinfo=u).astimezone(Z).isoformat()}
  L['jp']={'time':iso,'cat':[n for n,_ in CT],'list':sorted((x for x in G.values() if x['d']>(now-datetime.timedelta(hours=36)).isoformat()),key=lambda x:x['d'],reverse=True)[:260]}
  for k,s,url,t in A:
    t=re.sub(r'\s+',' ',t).strip();t=re.split(r'\s?[|｜]\s?|\s-\s|\s[:：]\s|[:：](?=[^：]*(?:新聞|ニュース|コム|オンライン|デジタル|新聞社)$)',t)[0].strip();w=where(t)
    if len(t)<10 or not w or not KEY.search(t) or NG.search(t) or re.search(r'[<>]',t) or any(t[:9]==x['t'][:9] for x in V.values() if x['u']!=url):continue
    V[url]={'t':t[:90],'u':url,'s':s[:40],'c':w,'d':datetime.datetime.strptime(k,'%Y%m%d%H%M%S').replace(tzinfo=u).astimezone(Z).isoformat()}
  c=(now-datetime.timedelta(hours=48)).isoformat();L['news']={'time':iso,'cur':str(e),'list':sorted((x for x in V.values() if x['d']>c),key=lambda x:x['d'],reverse=True)[:140]};return f"{len(K)} files {len(A)} jp {len(L['news']['list'])} kept"
def due(k,m):return k not in L or now-datetime.datetime.fromisoformat(L[k]['time'])>datetime.timedelta(minutes=m)
def mofa():
  if not due('mofa',55):return 'fresh'
  V=[]
  for i in X.fromstring(get('https://www.anzen.mofa.go.jp/rss/news.xml')).iter('item'):
    t=(i.findtext('title') or '').strip();u=(i.findtext('link') or '').strip();d=i.findtext('description') or ''
    if not u.startswith('https://www.anzen.mofa.go.jp/'):continue
    lv=[int(x) for x in re.findall(r'レベル([1-4１-４])',d)];V.append({'t':t[:90],'u':u,'d':pd(i.findtext('pubDate')).isoformat(),'c':where(t),'lv':max(lv) if lv and '危険情報' in t else 0})
  L['mofa']={'time':iso,'list':V[:25]};return len(V)
def gdacs():
  if not due('gdacs',25):return 'fresh'
  g='{http://www.gdacs.org}';V=[];N={'EQ':'地震','TC':'熱帯低気圧','FL':'洪水','VO':'火山','DR':'干ばつ','WF':'山火事','TS':'津波'}
  for i in X.fromstring(get('https://www.gdacs.org/xml/rss.xml',60)).iter('item'):
    a=i.findtext(g+'alertlevel');y=i.findtext(g+'eventtype');pt=(i.findtext('{http://www.georss.org/georss}point') or '').split()
    if a not in('Orange','Red') or len(pt)!=2 or now-pd(i.findtext(g+'datemodified') or i.findtext('pubDate'))>datetime.timedelta(days=10):continue
    k=i.findtext(g+'country') or '';V.append({'id':i.findtext('guid'),'y':N.get(y,y),'a':a,'n':(i.findtext(g+'eventname') or '')[:40],'k':k[:60],'la':float(pt[0]),'lo':float(pt[1]),'v':(i.findtext(g+'severity') or '')[:90],'u':(i.findtext('link') or '').replace('http://','https://'),'d':pd(i.findtext(g+'datemodified') or i.findtext('pubDate')).astimezone(Z).isoformat()})
  L['gdacs']={'time':iso,'list':V[:60]};return len(V)
for f in(news,mofa,gdacs):
  try:print(f.__name__,f())
  except Exception as e:print(f.__name__,'failed',repr(e)[:200])
L['updated']=iso;L['pt']={k:v for k,v in CC.items()};json.dump(L,open(p,'w'),ensure_ascii=False,separators=(',',':'))
