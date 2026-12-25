# 為替（欧州中央銀行の参考値）と暗号資産（Kraken）
import datetime,json,os,sys,time,urllib.request as U
p=sys.argv[1];now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)));iso=now.replace(microsecond=0).isoformat();L=json.load(open(p)) if os.path.exists(p) else {}
def get(u):return json.loads(U.urlopen(U.Request(u,headers={'User-Agent':'globe-room (personal dashboard)'}),timeout=30).read())
def due(k,m):return k not in L or now-datetime.datetime.fromisoformat(L[k]['time'])>datetime.timedelta(minutes=m)
def fx():
  if not due('fx',180):return 'fresh'
  s=(now-datetime.timedelta(days=92)).date();r=get(f'https://api.frankfurter.dev/v1/{s}..?base=JPY&symbols=USD,EUR,GBP,CNY,KRW,AUD,TWD');D=sorted(r['rates']);V=[]
  for c,n,u in(('USD','米ドル',1),('EUR','ユーロ',1),('GBP','英ポンド',1),('CNY','人民元',1),('AUD','豪ドル',1),('KRW','韓国ウォン（100）',100)):
    h=[round(u/r['rates'][d][c],3) for d in D if c in r['rates'][d]]
    if h:V.append([c,n,h])
  L['fx']={'time':iso,'date':D[-1],'list':V};return len(V)
C=(('XBTUSD','ビットコイン','BTC'),('ETHUSD','イーサリアム','ETH'),('XRPUSD','XRP','XRP'),('SOLUSD','ソラナ','SOL'),('BNBUSD','BNB','BNB'),('DOGEUSD','ドージコイン','DOGE'),('ADAUSD','カルダノ','ADA'),('TRXUSD','トロン','TRX'),('LINKUSD','チェーンリンク','LINK'),('LTCUSD','ライトコイン','LTC'),('BCHUSD','ビットコインキャッシュ','BCH'),('DOTUSD','ポルカドット','DOT'))
def coin():
  r=get('https://api.kraken.com/0/public/Ticker?pair='+','.join(c[0] for c in C))['result'];K={k.replace('XXBTZ','XBT').replace('XETHZ','ETH').replace('XXRPZ','XRP').replace('XLTCZ','LTC').replace('XDGUSD','DOGEUSD').replace('XXDGZUSD','DOGEUSD'):v for k,v in r.items()};o={x[0]:x[4] for x in L.get('coin',{}).get('list',[])};V=[];h=due('hist',360)
  for k,n,s in C:
    if k not in K:print('no',k);continue
    H=o.get(s)
    if h or not H:
      try:
        q=get(f'https://api.kraken.com/0/public/OHLC?pair={k}&interval=1440')['result'];H=[float(x[4]) for x in next(v for a,v in q.items() if a!='last')][-90:];time.sleep(1.1)
      except Exception as e:print(k,repr(e)[:60]);H=H or []
    V.append([s,n,float(K[k]['c'][0]),float(K[k]['o']),H])
  if h:L['hist']={'time':iso}
  L['coin']={'time':iso,'list':V};return len(V)
for f in(fx,coin):
  try:print(f.__name__,f())
  except Exception as e:print(f.__name__,'failed',repr(e)[:200])
L['updated']=iso;json.dump(L,open(p,'w'),ensure_ascii=False,separators=(',',':'))
