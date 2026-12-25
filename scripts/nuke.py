# 日本の原子炉の運転状況（原子力規制委員会のページ）を6時間おきに読む
import datetime,html,json,os,re,sys,urllib.request as U
p=sys.argv[1];now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)));L=json.load(open(p)) if os.path.exists(p) else {}
if L.get('list') and now-datetime.datetime.fromisoformat(L['updated'])<datetime.timedelta(hours=6):print('nuke fresh');sys.exit()
u='https://www.nra.go.jp/jimusho/operation_status.html';t=U.urlopen(U.Request(u,headers={'User-Agent':'globe-room (personal dashboard)'}),timeout=40).read().decode('utf8','replace');t=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',t)));d=re.search(r'最終更新日：(\d+)年(\d+)月(\d+)日',t);V={};last=None
for a in re.split(r'の現在の運転状況 ',t[t.index('発電所別状況')+6:].strip()):
  m=re.search(r'([^ ]+) ?株式会社 ([^ ]+)$|(日本原子力研究開発機構) (.+)$',a)
  S=re.findall(r'(\d号機|-) : (運転中|停止中|建設中|廃止措置中|廃止)',a)
  if S and last:V.setdefault(last[1],[]).extend([(last[0][:2]+'電力' if last[1]=='東通原子力発電所' and x=='-' else x),y] for x,y in S)
  last=(m[1] or m[3],m[2] or m[4]) if m else None
assert len(V)>12,len(V);json.dump({'updated':now.replace(microsecond=0).isoformat(),'date':f'{d[1]}-{int(d[2]):02}-{int(d[3]):02}','url':u,'list':V},open(p,'w'),ensure_ascii=False,separators=(',',':'));print('nuke',len(V))
