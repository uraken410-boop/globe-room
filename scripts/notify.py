# スマホへの通知（ntfy）。送り先は GitHub の Secrets の NTFY_TOPIC から読む。公開情報だけを送る
import datetime as dt,json,os,re,sys,urllib.request as U
p=sys.argv[1];T=os.environ.get('NTFY_TOPIC','').strip();H=os.environ.get('NTFY_URL','https://ntfy.sh');W='https://uraken410-boop.github.io/globe-room/';now=dt.datetime.now(dt.timezone(dt.timedelta(hours=9)));rd=lambda f:json.load(open(f)) if os.path.exists(f) else {}
A=[]
def add(k,t,m,u,pr=3):A.append((k,t,m,u,pr))
age=lambda t:(now-dt.datetime.fromisoformat(t)).total_seconds()/3600
def src():
  l,w,c,m,d,b=(rd(x+'.json') for x in('live','world','cyber','manual','diff','brief'))
  for q in l.get('quakes',{}).get('list',[]):
    if re.match(r'[4-7]',str(q.get('maxi',''))) and age(q['time'])<3:add('q'+q['time']+q['place'],f"地震　{q['place']}　最大震度{q['maxi'].replace('-','弱').replace('+','強')}",f"M{q['mag']}、深さ{q['depth']}km。{q['time'][11:16]}発生。気象庁",'https://www.jma.go.jp/bosai/map.html#contents=earthquake_map',4)
  for q in w.get('quakes',[]):
    if q['mag']>=6.5 and age(q['time'])<6:add('w'+q['id'],f"世界の地震　M{q['mag']:.1f}",f"{q['place']}。米国地質調査所",q['url'])
  for v in l.get('volcano',{}).get('list',[]):
    if v.get('level') and age(v['since'])<24:add(f"v{v['name']}{v['level']}",f"火山　{v['name']}　レベル{v['level']}",v['text']+'。気象庁',l['volcano'].get('url') or W)
  for e in l.get('events',[]):
    if (now.date()-dt.date.fromisoformat(e['date'])).days<=2:add('e'+e['date']+e['text'],f"周辺国の動き　{e['who']}",f"{e['text']}（{e['src']}、{e['date'][5:].replace('-','/')}発表）",e['url'])
  for d0,t,u in c.get('jpcert',{}).get('list',[]):
    if '(公開)' in t and age(d0+':00+09:00')<30:add('c'+u,'サイバーの注意喚起',re.sub(r'^注意喚起:\s*|\s*\(公開\)','',t),u)
  for x in d.get('nklog',[]):
    if x[0]>=(now.date()-dt.timedelta(days=1)).isoformat():add('n'+''.join(x),f'原子炉の状況　{x[1]}',f'{x[2]}から{x[3]}に変わりました。原子力規制委員会','https://www.nra.go.jp/jimusho/operation_status.html')
  for x in d.get('list',[]):
    if x['l']==2 and x['k'][:2] in('tw','cy','cj'):add('d'+x['k']+x['d'][:10],f"いつもより多い　{x['n']}",f"{x['v']:g}{x['u']}（直近の平均 {x['a']:g}{x['u']}）",W)
  if b.get('date')==now.date().isoformat() and 5<=now.hour<12:add('b'+b['date'],'朝のまとめ',b.get('title',''),W)
src();O=rd(p);seen=O.get('seen',{});n=0
if T and not re.fullmatch(r'[A-Za-z0-9_-]{8,64}',T):print('notify: topic format is wrong');T=''
for k,t,m,u,pr in A:
  if k in seen:continue
  if O.get('on') and T and n<5:
    try:U.urlopen(U.Request(H,data=json.dumps({'topic':T,'title':t[:90],'message':m[:300],'click':u,'priority':pr}).encode(),headers={'Content-Type':'application/json'}),timeout=20).read();n+=1
    except Exception as e:print('notify failed',getattr(e,'code',type(e).__name__));continue
  seen[k]=now.isoformat(timespec='seconds')
if T and not O.get('on'):
  try:U.urlopen(U.Request(H,data=json.dumps({'topic':T,'title':'地球情報管制室','message':'通知がつながりました。これから新しい動きを知らせます。','click':W}).encode(),headers={'Content-Type':'application/json'}),timeout=20).read();O['on']=1;n+=1
  except Exception as e:print('notify failed',getattr(e,'code',type(e).__name__))
if not T:
  O.pop('on',None)
  if 'probe' not in O:   # 送り先が決まる前に、GitHubから送れるかだけを使い捨ての宛先で1回確かめる
    import secrets
    try:O['probe']=U.urlopen(U.Request(H,data=json.dumps({'topic':'probe'+secrets.token_hex(12),'message':'probe'}).encode(),headers={'Content-Type':'application/json'}),timeout=20).status
    except Exception as e:O['probe']=getattr(e,'code',type(e).__name__)
    print('notify probe',O['probe'])
O['seen']=dict(sorted(seen.items(),key=lambda x:x[1])[-600:]);json.dump(O,open(p,'w'),ensure_ascii=False);print('notify','on' if T else 'no topic','found',len(A),'sent',n)
json.dump({'ntfy':bool(O.get('on')),'ais':any(x[-1]=='a' for x in rd('ais.json').get('list',[])),'updated':now.isoformat(timespec='seconds')},open('status.json','w'))
