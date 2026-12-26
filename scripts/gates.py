# 海峡の通過数：Open Waters AIS の公開情報から、仮想の線を横切った船を数える。出すのは1時間ごとの集計だけ
# 船の番号と位置は cache/gates_pos.json に最長6時間だけ置き（線を横切ったかの判定用）、画面には出さず配布もしない
import datetime,json,os,re,sys,time,urllib.request as U
p,C=sys.argv[1],sys.argv[2];now=time.time();L=json.load(open(p)) if os.path.exists(p) else {}
if L and now-L['t']<480:print('gates fresh');sys.exit()
PP=C+'/gates_pos.json';P=json.load(open(PP)) if os.path.exists(PP) else {}
# 名前, 取りに行く範囲(南西北東), 線(緯度,経度), [線の左へ抜ける向き, 右へ抜ける向き]
G=[['対馬海峡',[33,127.6,36.2,131.2],[(35.1,129.05),(34.68,129.45),(34.1,129.25),(33.8,129.7),(33.55,130.1)],['日本海へ','東シナ海へ']],
['津軽海峡',[40.3,139,42.6,142.2],[(41.26,140.34),(41.4,140.2)],['日本海へ','太平洋へ']],
['台湾海峡',[22.8,117.6,27,122],[(25.55,119.8),(24.85,120.92)],['北へ','南へ']],
['バシー海峡',[18.2,119,23,124.2],[(21.92,120.85),(20.45,121.97),(18.58,122.13)],['太平洋へ','南シナ海へ']],
['宮古海峡',[23.8,123.8,27.2,128.6],[(24.9,125.25),(26.1,127.65)],['東シナ海へ','太平洋へ']],
['大隅海峡',[29.9,129.4,32,132.6],[(30.99,130.66),(30.83,131.0)],['太平洋へ','東シナ海へ']],
['宗谷海峡',[44.8,140.5,46.8,143.8],[(45.52,141.94),(45.9,142.08)],['日本海へ','オホーツク海へ']]]
MIL=re.compile(r'\b(NAVY|NAVAL|WAR ?SHIPS?|MILITARY|JMSDF|JS [A-Z]+|USS|USNS|ROKS|ROCS|ROCN|PLAN|HMS|HMAS|BRP)\b',re.I)
GOV=re.compile(r'\b(COAST ?GUARD|JCG|USCGC?|KCG|PCG|POLICE|PATROL|CUSTOMS|MARITIME SAFETY|MUGUNGHWA)\b|COASTGUARD|^JS ?|\bPL[HM]?\d',re.I)
def kind(q):   # 画面の除外と同じ考え。数えない船は None
  c=q.get('type') or 0;n=q.get('name') or '';cn=str(q['mmsi'])[:3] in('412','413','414')
  if c==35 or MIL.search(n) or(not cn and(c==55 or GOV.search(n))) or c in(36,37):return None
  if c==30:return None if 0<(q.get('length') or 0)<24 else 'f'
  return 'c' if 70<=c<80 else 't' if 80<=c<90 else 'p' if 40<=c<50 or 60<=c<70 else 'o'
def hit(a,b,line):   # a→b が線を横切るか。1=左へ、-1=右へ
  x=lambda o,u,v:(u[1]-o[1])*(v[0]-o[0])-(u[0]-o[0])*(v[1]-o[1])
  for c,d in zip(line,line[1:]):
    s,e=x(c,d,a),x(c,d,b)
    if (s>0)!=(e>0) and (x(a,b,c)>0)!=(x(a,b,d)>0):return (1 if e>0 else -1),s/(s-e)
  return None
def nm(a,b):
  import math;return 60*math.hypot(a[0]-b[0],(a[1]-b[1])*math.cos(math.radians((a[0]+b[0])/2)))
def main():
  N={g['n']:g for g in L.get('g',[])};Q={};out=[];H=int(now//3600);bad=0
  for n,bb,line,di in G:
    g=N.get(n) or {'n':n,'h':{}};g.update(l=[list(x) for x in line],d=di);h=g['h']
    try:
      r=json.load(U.urlopen(U.Request('https://ais.openwaters.io/v1/vessels?bbox='+','.join(map(str,bb)),headers={'User-Agent':'globe-room/1.0 (+https://github.com/uraken410-boop/globe-room)'}),timeout=60))
    except Exception as e:
      print(n,repr(e)[:120]);bad+=1;out.append(g)
      for k,v in P.items():
        if k.startswith(n+':'):Q[k]=v
      continue
    o=P;near=0
    for f in r['features']:
      q=f['properties']
      if q.get('kind')!='vessel' or q.get('source')=='aisstream':continue
      t=datetime.datetime.fromisoformat(q['seen'].replace('Z','+00:00')).timestamp();k=kind(q)
      if k is None or now-t>21600:continue
      lo,la=f['geometry']['coordinates'];K=f"{n}:{q['mmsi']}";a=o.get(K);last=a[3] if a else 0
      if now-t<3600 and (q.get('sog') or 0)>3:near+=1
      if a and t>a[0]:
        D=nm((a[1],a[2]),(la,lo));kt=D/max(.01,(t-a[0])/3600);c=hit((a[1],a[2]),(la,lo),line)
        if c and 1.5<kt<45 and abs(t-abs(last))>1800:
          T=a[0]+(t-a[0])*c[1];u=str(int(T//3600));e=h.setdefault(u,{});x=e.setdefault('l' if c[0]>0 else 'r',{});m=str(q['mmsi'])[:3];fl='CN' if m in('412','413','414') else 'JP' if m in('431','432') else 'KR' if m in('440','441') else 'TW' if m=='416' else 'XX'
          x[k+fl]=x.get(k+fl,0)+1;last=T
      Q[K]=[t,round(la,4),round(lo,4),last] if not a or t>a[0] else a
    e=h.setdefault(str(H),{});e['n']=e.get('n',0)+1;e['m']=max(e.get('m',0),near)   # n=見た回数 m=動いている船
    g['h']={k:v for k,v in h.items() if int(k)>H-24*15};out.append(g);time.sleep(1)
  if bad==len(G):raise SystemExit('gates: no data')
  json.dump(Q,open(PP,'w'))
  json.dump({'t':int(now),'t0':L.get('t0') or int(now),'g':out},open(p,'w'),ensure_ascii=False,separators=(',',':'))
  print('gates',[(g['n'],sum(sum(v.get('l',{}).values())+sum(v.get('r',{}).values()) for v in g['h'].values()),g['h'].get(str(H),{}).get('m')) for g in out])
if __name__=='__main__':main()
