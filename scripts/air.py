# 使い方: python3 air.py live.json  日本周辺の民間旅客機・貨物機の位置を1分おきに3回取り、live.json の air を書き換える（約2分）。標準のPythonとcurlだけで動く
# データ: adsb.fi（個人の非営利利用に限る。出典の表示が必要）。軍用機と、下の一覧にない便名（自衛隊、米軍、官公庁、自家用など）は載せない
import json,subprocess,sys,re,time,datetime as dt
p=sys.argv[1];N=int(sys.argv[2]) if len(sys.argv)>2 else 3
AL=dict(x.split('=') for x in '''ANA=全日空 JAL=日本航空 JTA=日本トランスオーシャン航空 JAC=日本エアコミューター RAC=琉球エアーコミューター APJ=ピーチ JJP=ジェットスター・ジャパン SKY=スカイマーク SNJ=ソラシドエア ADO=エア・ドゥ SFJ=スターフライヤー IBX=アイベックス FDA=フジドリームエアラインズ TZP=ジップエア SJO=スプリング・ジャパン AKX=ANAウイングス AJX=エアージャパン NCA=日本貨物航空 ORC=オリエンタルエアブリッジ AHX=天草エアライン TOK=トキエア JLJ=ジェイエア HAC=北海道エアシステム
KAL=大韓航空 AAR=アシアナ航空 JJA=チェジュ航空 JNA=ジンエアー TWB=ティーウェイ航空 ABL=エアプサン ASV=エアソウル ESR=イースター航空 APZ=エアプレミア EOK=エアロK AIH=エアインチョン PTA=パラタ航空
EVA=エバー航空 CAL=チャイナエアライン SJX=スターラックス航空 TTW=タイガーエア台湾 MDA=マンダリン航空 UIA=ユニー航空 CPA=キャセイパシフィック航空 HKE=香港エクスプレス CRK=香港航空 HGB=大湾区航空 AHK=エアホンコン AMU=マカオ航空
CCA=中国国際航空 CES=中国東方航空 CSN=中国南方航空 CHH=海南航空 CSH=上海航空 CQH=春秋航空 DKH=吉祥航空 CXA=厦門航空 CSZ=深圳航空 CSC=四川航空 CDG=山東航空 CBJ=首都航空 OKA=奥凱航空 GCR=天津航空 LKE=祥鵬航空 HXA=華夏航空 CDC=長龍航空 CYZ=中国郵政航空 CSS=順豊航空 CKK=中国貨運航空 CAO=国貨航 YZR=揚子江航空 MGL=ミアットモンゴル航空
SIA=シンガポール航空 TGW=スクート THA=タイ国際航空 TVJ=タイ・ベトジェット AIQ=タイ・エアアジア TAX=タイ・エアアジアX TLM=タイ・ライオン・エア HVN=ベトナム航空 VJC=ベトジェットエア PAL=フィリピン航空 CEB=セブパシフィック航空 APG=エアアジア・フィリピン MAS=マレーシア航空 XAX=エアアジアX AXM=エアアジア GIA=ガルーダ・インドネシア航空 AIC=エア・インディア IGO=インディゴ ALK=スリランカ航空 RBA=ロイヤルブルネイ航空
UAL=ユナイテッド航空 DAL=デルタ航空 AAL=アメリカン航空 HAL=ハワイアン航空 ASA=アラスカ航空 ACA=エア・カナダ WJA=ウエストジェット AMX=アエロメヒコ航空 QFA=カンタス航空 JST=ジェットスター航空 VOZ=ヴァージン・オーストラリア ANZ=ニュージーランド航空 FJI=フィジー・エアウェイズ ANG=ニューギニア航空
UAE=エミレーツ航空 QTR=カタール航空 ETD=エティハド航空 THY=ターキッシュ・エアラインズ SVA=サウディア ETH=エチオピア航空 MSR=エジプト航空 AFR=エールフランス BAW=ブリティッシュ・エアウェイズ DLH=ルフトハンザ KLM=KLMオランダ航空 SWR=スイス航空 FIN=フィンエアー SAS=スカンジナビア航空 LOT=LOTポーランド航空 ITY=ITAエアウェイズ AUA=オーストリア航空 IBE=イベリア航空 VIR=ヴァージンアトランティック航空 AFL=アエロフロート SDM=ロシア航空 AUL=オーロラ航空 SBI=S7航空
FDX=フェデックス UPS=UPS航空 GTI=アトラス航空 CKS=カリッタ航空 PAC=ポーラーエアカーゴ CLX=カーゴルックス GEC=ルフトハンザカーゴ BOX=エアロロジック'''.split())
C=[(35,135),(35,142),(40.5,141),(43.5,143),(32,129),(26,127),(25,121),(28.5,134),(40,133)];J=dt.timezone(dt.timedelta(hours=9));A={};T=[];t0=time.time()
for i in range(N):
  while time.time()<t0+i*60:time.sleep(1)
  n=dt.datetime.now(J);ok=0;m=round((time.time()-t0)/60,1);seen=set()
  for la,lo in C:
    r=None
    for w in (2,5):
      try:r=json.loads(subprocess.run(['curl','-s','-f','-m','15',f'https://opendata.adsb.fi/api/v3/lat/{la}/lon/{lo}/dist/250'],capture_output=True).stdout);break
      except Exception:time.sleep(w)
    if r is None:continue
    ok+=1;time.sleep(1.3)
    for a in r.get('ac') or []:
      f=(a.get('flight') or '').strip();q=re.match(r'([A-Z]{3})\d+[A-Z]*$',f);h=a.get('alt_baro')
      if not q or q[1] not in AL or a.get('dbFlags',0)&1 or 'lat' not in a or not isinstance(h,(int,float)) or a.get('seen_pos',99)>45 or a['hex'] in seen:continue
      if not(116.8<a['lon']<151.6 and 20.2<a['lat']<46.8):continue
      seen.add(a['hex']);e=A.setdefault(f,{'f':f,'a':AL[q[1]],'t':a.get('t',''),'p':[]});e['p'].append([m,round(a['lon'],3),round(a['lat'],3),int(h),round(a.get('gs') or 0),round(a.get('track') or 0)])
  if ok>=5:T.append(n.replace(second=0,microsecond=0).isoformat())
  print(i,ok,len(seen),flush=True)
L=json.load(open(p));V=[e for e in A.values() if len(e['p'])>1]
if len(T)>=3 and V:L['air']={'start':T[0],'end':T[-1],'min':round((N-1),1),'list':sorted(V,key=lambda e:e['f']),'src':'adsb.fi','url':'https://adsb.fi/'};json.dump(L,open(p,'w'),ensure_ascii=False,indent=0);print('air',len(V),T[0],T[-1])
else:print('air failed: 前の値を残す')
