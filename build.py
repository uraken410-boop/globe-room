# 公開データを取り直して out/ に画面一式を作る。GitHub Actions が約5分おきに動かす
import json,os,shutil,subprocess,sys,time
R=os.path.dirname(os.path.abspath(__file__));O=os.path.join(R,'out');C=os.path.join(R,'cache')
shutil.rmtree(O,ignore_errors=True);shutil.copytree(os.path.join(R,'site'),O);os.makedirs(C,exist_ok=True)
rd=lambda p:json.load(open(p)) if os.path.exists(p) else {}
live=rd(O+'/live.json');old=rd(C+'/live.json')
# 自動作業が書いたデータは page-data ブランチから読む（main には書かない決まり）。読めなければ前の控え、それもなければ site/ の値を使う
def hand(f,need,when):
  import urllib.request as ur
  ok=lambda d:isinstance(d,dict) and all(isinstance(d.get(k),t) for k,t in need.items())
  L=[]
  try:
    d=json.load(ur.urlopen(ur.Request('https://raw.githubusercontent.com/uraken410-boop/globe-room/page-data/data/'+f,headers={'User-Agent':'globe-room/1.0'}),timeout=15))
    if ok(d):L.append(d)
    else:print('page-data',f,'形が違うので使わない')
  except Exception as e:print('page-data',f,repr(e)[:80])
  for d in(rd(f'{C}/hand-{f}'),rd(f'{O}/{f}')):   # 前の控えと、main の site/ にある値。main の方が新しければ、古い版に戻さない
    if ok(d):L.append(d)
  if not L:return
  d=max(L,key=when)   # いちばん新しいものを使う（同じなら、いま読んだもの）
  json.dump(d,open(f'{C}/hand-{f}','w'),ensure_ascii=False);return d
SH=hand('ships.json',dict(updated=str,summary=str,events=list,fleet=list,numbers=dict,sar=dict),lambda d:d['updated'])
if SH:live.update({k:SH[k] for k in ('summary','events','fleet','numbers','sar')})
for f,n,w in (('manual.json',dict(updated=str,senkaku=dict,gov=list),lambda d:d['updated']),('brief.json',dict(date=str,title=str,items=list),lambda d:str(d.get('time') or d['date']))):
  d=hand(f,n,w)
  if d:json.dump(d,open(f'{O}/{f}','w'),ensure_ascii=False)
for k in ('weather','quakes','typhoon','air','sky','volcano'):   # 自動で取れる項目だけ、前回の値を引き継ぐ
  if k in old:live[k]=old[k]
json.dump(live,open(O+'/live.json','w'),ensure_ascii=False)
for f in ('world.json','more.json','cams.json','radio.json','cyber.json','news.json','video.json','watch.json','market.json','nuke.json','diff.json','cams2.json','pla.json','gnss.json','theater.json','naval.json','wind.json','wind.bin','events.json','gates.json','senkaku.json','cloud.jpg','rain.png'):
  if os.path.exists(f'{C}/{f}'):shutil.copy(f'{C}/{f}',O)
# タイムライン：1時間おきの記録（timeline-data ブランチ）を使い、読めなければ前の控え、なければ手元の data/ を使う
def tl():
  import urllib.request as ur
  ok=lambda d:isinstance(d,dict) and isinstance(d.get('events'),list) and d['events']
  try:
    d=json.load(ur.urlopen(ur.Request('https://raw.githubusercontent.com/uraken410-boop/globe-room/timeline-data/data/timeline_events.json',headers={'User-Agent':'globe-room/1.0'}),timeout=15))
    if ok(d):json.dump(d,open(C+'/timeline_events.json','w'),ensure_ascii=False);return d
  except Exception as e:print('timeline',repr(e)[:80])
  for p in (C+'/timeline_events.json',R+'/data/timeline_events.json'):
    d=rd(p)
    if ok(d):return d
T=tl()
if T:json.dump(T,open(O+'/timeline_events.json','w'),ensure_ascii=False)
for d in ('cam','hist','report'):
  if os.path.isdir(f'{C}/{d}'):shutil.copytree(f'{C}/{d}',f'{O}/{d}',dirs_exist_ok=True)
LB=dict(naval='艦艇の発表',auto='天気・地震・台風',sky='空と火山',globe='世界の出来事',more='鉄道・道路など',cams='カメラ',cams2='世界のカメラ',wind='風（GFS）',events='出来事',air='民間機',radio='無線局',cyber='サイバー',news='ニュース',video='動画',watch='サイト見張り',pla='台湾・尖閣の動き',gnss='GPSの乱れ',gates='海峡の通過数',senkaku='尖閣周辺',theater='北と南の海',market='市場',nuke='原子力',diff='前との差',snap='過去の控え',report='日報',facts='事実のまとめ')
ps={x['id']:x for x in (rd(C+'/pystat.json') or [])}
# 取り直す間隔（分）。書いていないものは毎回。相手のサイトに負担をかけないため、変わるのが遅いものは間を空ける
EVERY=dict(air=9,cams=9,video=9,events=14,more=9,theater=9)
def run(s,a,cwd=O):
  t=time.time();q=ps.setdefault(s,{});fn=os.path.join(O,a) if a else ''
  if s in EVERY and q.get('ok') and t*1000-q.get('lastOk',0)<EVERY[s]*6e4-3e4 and os.path.exists(fn) and (s!='air' or 'air' in live):print(s,'まだ新しい',flush=True);return
  q.update(id=s,label=LB.get(s,s),t=int(t*1000))
  try:
    r=subprocess.run([sys.executable,f'{R}/scripts/{s}.py',a]+([C] if s=='gates' else []),cwd=cwd,timeout=420,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    print(f'[{s} {time.time()-t:.0f}秒]',r.stdout.strip()[-1500:],flush=True)
    if r.returncode:raise RuntimeError(f'終了コード {r.returncode}')
    q.update(ok=True,lastOk=int(t*1000));return True
  except Exception as e:q.update(ok=False,errors=q.get('errors',0)+1);print(s,'failed',repr(e)[:200],flush=True)
def lives():   # live.json を書くものは、順番に
  for s,a in (('naval','naval.json'),('auto','live.json'),('sky','live.json')):run(s,a)
def air():   # 民間機は2分かけて測るので、別の写しで動かし、終わったら air だけを移す
  d=os.path.join(C,'tmp-air');os.makedirs(d,exist_ok=True);shutil.copy(O+'/live.json',d);b=live.get('air')
  if run('air','live.json',d):
    v=rd(d+'/live.json').get('air')
    if v and v!=b:return v
import concurrent.futures as cf
with cf.ThreadPoolExecutor(8) as x:   # 互いに関係のないものは、同時に動かす
  A=x.submit(air);J=[x.submit(lives)]+[x.submit(run,s,a) for s,a in (('globe','world.json'),('more','more.json'),('cams','cams.json'),('cams2','cams2.json'),('wind','wind.json'),('events','events.json'),('radio','radio.json'),('cyber','cyber.json'),('news','news.json'),('video','video.json'),('watch','watch.json'),('pla','pla.json'),('gnss','gnss.json'),('gates','gates.json'),('senkaku','senkaku.json'),('theater','theater.json'),('market','market.json'),('nuke','nuke.json'))]
  for f in J:f.result()
  v=A.result()
shutil.rmtree(C+'/tmp-air',ignore_errors=True)
if v:
  d=rd(O+'/live.json');d['air']=v;json.dump(d,open(O+'/live.json','w'),ensure_ascii=False)
for s,a in (('diff','diff.json'),('snap',''),('report','')):run(s,a)   # ほかの結果を使うものは最後に
json.dump(list(ps.values()),open(C+'/pystat.json','w'),ensure_ascii=False)
# 裏の収集（collector/）。失敗しても、前に集めた分をそのまま出す
if os.path.isdir(C+'/collect/public'):shutil.copytree(C+'/collect/public',O+'/collect',dirs_exist_ok=True)
try:
  subprocess.run(['node',R+'/collector/run.mjs','--once','--profile','public','--site',O,'--out',O,'--cache',C],timeout=300,check=True,env={**os.environ,'COLLECT_STORE':'ndjson'})
except Exception as e:print('collector failed',repr(e)[:200])
if os.path.isdir(O+'/collect'):shutil.rmtree(C+'/collect/public',ignore_errors=True);shutil.copytree(O+'/collect',C+'/collect/public')
run('facts','facts.json')   # いまの事実を1枚にまとめる（収集の状態も使うので、収集の後）
json.dump(list(ps.values()),open(C+'/pystat.json','w'),ensure_ascii=False)
for d in ('cam','hist','report'):
  shutil.rmtree(f'{C}/{d}',ignore_errors=True)
  if os.path.isdir(f'{O}/{d}'):shutil.copytree(f'{O}/{d}',f'{C}/{d}')
for f in ('live.json','world.json','more.json','cams.json','radio.json','cyber.json','news.json','video.json','watch.json','market.json','nuke.json','diff.json','cams2.json','pla.json','gnss.json','theater.json','naval.json','wind.json','wind.bin','events.json','gates.json','senkaku.json','cloud.jpg','rain.png'):
  if os.path.exists(f'{O}/{f}'):shutil.copy(f'{O}/{f}',C)
for f in ('ais.json','notify.json'):   # 使わなくなった記録を消す
  if os.path.exists(f'{C}/{f}'):os.remove(f'{C}/{f}')

# 画面が1分ごとに見る、変わったファイルの目印
import hashlib
S={f:hashlib.md5(open(f'{O}/{f}','rb').read()).hexdigest()[:8] for f in sorted(os.listdir(O)) if f.endswith('.json') and f not in ('stamp.json','facts.json')}
if os.path.exists(O+'/hist/index.json'):S['hist/index.json']=hashlib.md5(open(O+'/hist/index.json','rb').read()).hexdigest()[:8]
json.dump(S,open(O+'/stamp.json','w'))
