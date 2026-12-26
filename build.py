# 公開データを取り直して out/ に画面一式を作る。GitHub Actions が10分おきに動かす
import json,os,shutil,subprocess,sys
R=os.path.dirname(os.path.abspath(__file__));O=os.path.join(R,'out');C=os.path.join(R,'cache')
shutil.rmtree(O,ignore_errors=True);shutil.copytree(os.path.join(R,'site'),O);os.makedirs(C,exist_ok=True)
rd=lambda p:json.load(open(p)) if os.path.exists(p) else {}
live=rd(O+'/live.json');old=rd(C+'/live.json')
for k in ('weather','quakes','typhoon','air','sky','volcano'):   # 自動で取れる項目だけ、前回の値を引き継ぐ
  if k in old:live[k]=old[k]
json.dump(live,open(O+'/live.json','w'),ensure_ascii=False)
for f in ('world.json','more.json','cams.json','radio.json','cyber.json','news.json','video.json','watch.json','market.json','nuke.json','diff.json','cams2.json','pla.json','gnss.json','theater.json','naval.json','wind.json','wind.bin','events.json','gates.json','cloud.jpg','rain.png'):
  if os.path.exists(f'{C}/{f}'):shutil.copy(f'{C}/{f}',O)
for d in ('cam','hist'):
  if os.path.isdir(f'{C}/{d}'):shutil.copytree(f'{C}/{d}',f'{O}/{d}',dirs_exist_ok=True)
for s,a in (('naval','naval.json'),('auto','live.json'),('sky','live.json'),('globe','world.json'),('more','more.json'),('cams','cams.json'),('cams2','cams2.json'),('wind','wind.json'),('events','events.json'),('air','live.json'),('radio','radio.json'),('cyber','cyber.json'),('news','news.json'),('video','video.json'),('watch','watch.json'),('pla','pla.json'),('gnss','gnss.json'),('gates','gates.json'),('theater','theater.json'),('market','market.json'),('nuke','nuke.json'),('diff','diff.json'),('snap','')):
  try:subprocess.run([sys.executable,f'{R}/scripts/{s}.py',a]+([C] if s=='gates' else []),cwd=O,timeout=420,check=True)
  except Exception as e:print(s,'failed',repr(e)[:200])
for d in ('cam','hist'):
  shutil.rmtree(f'{C}/{d}',ignore_errors=True)
  if os.path.isdir(f'{O}/{d}'):shutil.copytree(f'{O}/{d}',f'{C}/{d}')
for f in ('live.json','world.json','more.json','cams.json','radio.json','cyber.json','news.json','video.json','watch.json','market.json','nuke.json','diff.json','cams2.json','pla.json','gnss.json','theater.json','naval.json','wind.json','wind.bin','events.json','gates.json','cloud.jpg','rain.png'):
  if os.path.exists(f'{O}/{f}'):shutil.copy(f'{O}/{f}',C)
for f in ('ais.json','notify.json'):   # 使わなくなった記録を消す
  if os.path.exists(f'{C}/{f}'):os.remove(f'{C}/{f}')

# 画面が1分ごとに見る、変わったファイルの目印
import hashlib
S={f:hashlib.md5(open(f'{O}/{f}','rb').read()).hexdigest()[:8] for f in sorted(os.listdir(O)) if f.endswith('.json') and f!='stamp.json'}
if os.path.exists(O+'/hist/index.json'):S['hist/index.json']=hashlib.md5(open(O+'/hist/index.json','rb').read()).hexdigest()[:8]
json.dump(S,open(O+'/stamp.json','w'))
