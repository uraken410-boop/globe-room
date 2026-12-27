# 日報：その日の公表情報を PowerPoint と Excel にまとめる。アプリの「日報」も同じ中身（json）を見せる
# 載せるのは公表ずみの中国・ロシアの艦船、海警、台湾国防部の数だけ。自衛隊・米軍・海保の位置や動きは入れない。予測や危険度の判定はしない
import bisect,datetime as dt,json,math,os,re,sys
import senkaku_stats as ss
R=os.path.dirname(os.path.abspath(__file__));Z=dt.timezone(dt.timedelta(hours=9));DAY=dt.timedelta(days=1)
D=dt.date.fromisoformat;md=lambda d:f'{d.month}/{d.day}';rd=lambda p:json.load(open(p)) if os.path.exists(p) else None
G=json.load(open(R+'/report_geo.json'));PAGE='https://uraken410-boop.github.io/globe-room/'
SC=['tsushima','soya','tsugaru','osumi','miyako','yonaguni_iriomote','taiwan_gap','amami']
KN={'AOE':'補給艦','AOR':'補給艦','DDG':'駆逐艦','DD':'駆逐艦','CV':'空母','FFG':'フリゲート','AGI':'情報収集艦','CG':'巡洋艦','LPD':'揚陸艦','LHD':'強襲揚陸艦','LST':'揚陸艦','AGS':'測量艦','FFL':'コルベット'}
def xy(q):
  if q.get('route'):
    r=G['RT'].get(q['route']);return tuple(r[1]) if r else None
  if q.get('ref') not in G['RF'] or q.get('brg') not in G['BG']:return None
  a,c=G['RF'][q['ref']];w=G['BG'].index(q['brg'])*math.pi/8;return a+q['km']*math.sin(w)/(111.32*math.cos(math.radians(c))),c+q['km']*math.cos(w)/111.2
def where(q):
  if q.get('route'):
    n=G['RN'].get(q['route'],['海域']);return n[0]+(f'を{n[2 if q.get("dir",1)<0 else 1]}へ' if len(n)>1 else '')
  return f'{q["ref"]}の{q["brg"]}約{q["km"]}km'+(f'、{q["to"]}へ' if q.get('to') else '')
class Data:   # 集めた公表データを、日付で引ける形にする
  def __init__(s,O):
    f=lambda n:rd(f'{O}/{n}.json') or {}
    s.live,s.sk,s.pla,more=f('live'),f('senkaku'),f('pla'),f('more');s.T=ss.table(s.sk.get('h',{}));s.asof=s.sk.get('asof') or (max(s.T) if s.T else '')
    s.S={d:{'n':v[0],'x':v[1],'src':'海上保安庁'} for d,v in s.T.items()}
    for y in sorted(s.sk.get('y',[]),key=lambda y:y['w']):
      d=y.get('d')
      if not d:continue
      q=s.S.setdefault(d,{'n':0,'x':0,'src':'八重山日報'})
      if q['src']!='海上保安庁':q['n']=max(q['n'],y.get('n') or 0);q['x']=max(q['x'],(y.get('n') or 1) if y.get('x') else 0)
      if y.get('s') and (not y.get('x') or 's' not in q):q['s']=y['s']
      q['u']=y['u']
    s.W={r[0]:r for r in s.pla.get('tw',[])}
    for r in (more.get('taiwan') or {}).get('rows',[]):s.W.setdefault(r[0],[*r[:5],'https://ips.nsysu.edu.tw/explore/strait'])
    s.F=[]
    for v in s.live.get('fleet',[]):
      if v.get('code')=='海警' or v['nation'] not in('中国','ロシア'):continue
      for q in v['s']:s.F.append(dict(d=q['t'][:10],t=q['t'],nat=v['nation'],no=v.get('no',''),name=v.get('name',''),cls=v.get('cls',''),kind=v.get('kind',''),w=where(q),p=xy(q),r=q.get('route',''),u=q.get('url','')))
    s.F.sort(key=lambda r:(r['t'],r['nat'],r['no']));s.J=[dict(d=x[0],e=x[1] or x[0],nat={'CN':'中国','RU':'ロシア'}[x[3]],no=x[4],cls=x[5],kind=KN.get(x[6],'艦艇'),u=x[9],g=x[10]) for x in s.pla.get('jp',[]) if x[2]=='s'];s.E=s.live.get('events',[])
  def senk(s,d):   # その日の隻数。記録があるはずの日に載っていなければ0、まだ分からない日は None
    k=d.isoformat();q=s.S.get(k);return q['n'] if q else 0 if s.T and min(s.T)<=k<=s.asof else None
  def x(s,d):k=d.isoformat();return (s.S.get(k) or {}).get('x',0)>0
  def run(s,d):
    n=0
    while s.senk(d):n+=1;d-=DAY
    return n
  def mean(s,f,d,n):
    V=[v for v in (f(d-DAY*i) for i in range(1,n+1)) if v is not None];return sum(V)/len(V) if len(V)>=max(3,n*.6) else None
  def tw(s,i):return lambda d:(s.W.get(d.isoformat()) or [None]*6)[i]
  def ships(s,a,b):return [r for r in s.F if a.isoformat()<=r['d']<=b.isoformat()]
f1=lambda v,u='':'－' if v is None else (f'{v:,.1f}' if isinstance(v,float) and abs(v-round(v))>.04 else f'{round(v):,}')+u
MET=[('尖閣の海警の船','隻',lambda s:s.senk),('台湾周辺の中国軍機','機',lambda s:s.tw(1)),('うち中間線越えなど','機',lambda s:s.tw(2)),('台湾周辺の中国軍艦','隻',lambda s:s.tw(3)),('台湾周辺の中国公船','隻',lambda s:s.tw(4))]
def sumk(V):   # 同じ種類は番号をまとめる：「ミサイル駆逐艦 103・104、空母 16「遼寧」」
  B={}
  for v in V:B.setdefault(v['kind'] or '艦船',[]).append(v)
  return '、'.join(k+(' '+'・'.join(v['no'] or v['cls'] for v in L)).rstrip()+(f'「{L[0]["name"]}」' if len(L)==1 and L[0]['name'] else '') for k,L in B.items())
def model(s,d,now):   # 1日分の中身。PowerPoint もアプリも、これを見せるだけ
  I=d.isoformat();W=lambda n:(d-DAY*(n-1),d);S=[];last=next((d-DAY*i for i in range(6) if s.senk(d-DAY*i) is not None),None);tl=next((d-DAY*i for i in range(6) if s.tw(1)(d-DAY*i) is not None),None)
  P=[];sh7=s.ships(*W(7));sd=s.ships(d,d)
  if last:
    q=s.S.get(last.isoformat(),{'n':0,'x':0});rn=s.run(last);P.append(f'尖閣：海警の船は{q["n"]}隻、{rn}日連続（{md(last)}）'+('。領海侵入の発表あり' if q['x'] else '') if q['n'] else f'尖閣：海警の船は確認されず（{md(last)}）')
  if tl:
    a=s.mean(s.tw(1),tl,30);P.append(f'台湾周辺：中国軍機{s.tw(1)(tl)}機、軍艦{s.tw(3)(tl)}隻（{md(tl)}の発表）'+(f'。軍機の30日平均は{f1(a)}機' if a is not None else ''))
  n7=len({(r['nat'],r['no'] or r['cls']) for r in sh7});P.append(f'中国・ロシアの艦船：7日間に{n7}隻の動きが公表' if n7 else '中国・ロシアの艦船：7日間に新しい公表なし')
  for e in [e for e in s.E if e['date']==I and '日連続' not in e['text']][:2]:P.append(f'{e["who"]}：{e["text"]}（{e["src"]}）')
  S.append(dict(k='cover',title='日本周辺の動き　日報',date=f'{d.year}年{d.month}月{d.day}日（{"月火水木金土日"[d.weekday()]}）',points=P[:5],note=f'{now:%m/%d %H:%M}までに公表された情報で作成'))
  if last:
    y0=dt.date(last.year,1,1);X=[y0+DAY*i for i in range((last-y0).days+1)];xy_=sum(s.x(v) for v in X);x30=sum(s.x(last-DAY*i) for i in range(30));C=[last-DAY*i for i in range(59,-1,-1)];n=s.senk(last);a30=s.mean(s.senk,last,30)
    ly=last-DAY*365;S.append(dict(k='stat',title=f'尖閣：海警の船は{n}隻、{s.run(last)}日連続' if n else '尖閣：海警の船は確認されず',stats=[[f'隻数（{md(last)}）',f1(n),'隻',f'30日平均 {f1(a30)}隻'],['連続日数',f1(s.run(last)),'日','接続水域で毎日確認'],['領海侵入（直近30日）',f1(x30),'日',f'1年前の同じ30日は{sum(s.x(ly-DAY*i) for i in range(30))}日'],[f'領海侵入（{last.year}年）',f1(xy_),'日','この日までの合計']],
      chart=dict(cats=[md(v) for v in C],series=[['領海侵入',[(s.S.get(v.isoformat()) or {}).get('x',0) for v in C],'x'],['接続水域',[max(0,(s.senk(v) or 0)-(s.S.get(v.isoformat()) or {}).get('x',0)) for v in C],'y']],stack=1,unit='隻'),note='1日ごとの隻数。船の交代の日は、入れ替わりの両方を数えるため多く見えます',src=[['海上保安庁の月ごとの表を加工して作成',s.sk.get('url','')],['八重山日報（第11管区海上保安本部の発表）',s.S.get(last.isoformat(),{}).get('u','')]]))
  # 航路：7日。同じ時刻と場所の船を1つの番号にまとめる
  B={}
  for r in sh7:
    if r['p']:B.setdefault((r['t'],r['w']),[]).append(r)
  K=list(B.items())[-9:];L=[]
  for i,((t,w),V) in enumerate(K,1):L.append(dict(n=i,nat=V[0]['nat'],p=V[0]['p'],h=f'{md(D(t[:10]))}　{w}',t=sumk(V),r=V[0]['r'],dir=None,u=V[0]['u']))
  J=lambda a,b:[j for j in s.J if j['d']<=b.isoformat() and j['e']>=a.isoformat()]
  ck=max((k for k in s.pla.get('cg',{}) if (d-DAY*6).isoformat()<=k<=I),default=None);cg=[l for x in s.pla['cg'][ck] if x[0]=='c' for l in x[3]] if ck else []
  S.append(dict(k='map',title=f'航路：7日間に{n7}隻の動きが公表' if n7 else '航路：7日間に新しい艦船の公表なし',map='a',draw=dict(marks=L,tracks=[[j['nat'],g] for j in J(*W(7)) for g in j['g']],cg=cg),list=[[x['n'],x['nat'],x['h'],x['t']] for x in L],legend=[['中国の艦船','cn'],['ロシアの艦船','ru']]+([[f'海警の航跡（{md(D(ck))}、台湾寄り）','cg']] if cg else []),note='番号は、発表で場所が示された所です。いまの位置ではありません',src=[['統合幕僚監部','https://www.mod.go.jp/js/press/'],['報導者 The Reporter, Taiwan（CC BY 4.0）','https://pla-tracker.twreporter.org/']]))
  # 航路の比較：30日と、その前の30日
  a,b=W(30),(d-DAY*59,d-DAY*30);first=min((r['d'] for r in s.F),default=I);ok=first<=(b[0]+DAY*7).isoformat();FA,FB=s.ships(*a),s.ships(*b);cnt=lambda F,r:len({(x['nat'],x['no'],x['d']) for x in F if x['r']==r});rows=[[G['RN'][r][0],f1(cnt(FA,r),'回'),f1(cnt(FB,r),'回') if ok else '－'] for r in SC if cnt(FA,r) or cnt(FB,r)];u=lambda F:len({(r['nat'],r['no'] or r['cls']) for r in F})
  S.append(dict(k='map2',title='航路の比較：この30日と、その前の30日',map='b',draw=dict(now=[g for j in J(*a) for g in j['g']]+[G['RT'][r] for r in SC if cnt(FA,r)],old=[g for j in J(*b) for g in j['g']]+[G['RT'][r] for r in SC if cnt(FB,r)] if ok or J(*b) else []),head=['公表された動き',f'{md(a[0])}〜{md(a[1])}',f'{md(b[0])}〜{md(b[1])}'],rows=[['艦船の数',f1(u(FA),'隻'),f1(u(FB),'隻') if ok else '－']]+rows,legend=[['この30日','now'],['その前の30日','old']],note='公表された分だけの比較です。線は、発表の図と、通過した海峡をなぞったもので、実際の航路とは細部が違います',src=[['統合幕僚監部','https://www.mod.go.jp/js/press/']]))
  Q=sh7 if sh7 else s.ships(*W(30));nm='7日間' if sh7 else '30日間';V=list(reversed(Q));S.append(dict(k='table',title=f'公表された艦船（{nm}）',head=['日付','国','艦番号・艦名','種類','確認された場所'],rows=[[md(D(r['d'])),r['nat'],(r['no']+(' '+r['name'] if r['name'] else '')).strip() or '－',r['kind']+(f'（{r["cls"]}）' if r['cls'] else ''),r['w']] for r in V[:9]] or [['－','－','－','－','公表なし']],w=[1,1.1,2.4,3.4,4.2],note=(f'ほか{len(V)-9}件は Excel に載せています。' if len(V)>9 else '')+'出典のリンクは Excel にあります',src=[['統合幕僚監部','https://www.mod.go.jp/js/press/']]))
  if tl:
    C=[tl-DAY*i for i in range(29,-1,-1)];T1=s.tw(1);av=s.mean(T1,tl,30);S.append(dict(k='stat',title=f'台湾の周り：中国軍機{T1(tl)}機、軍艦{s.tw(3)(tl)}隻',stats=[[n,f1(g(s)(tl)),u,f'30日平均 {f1(s.mean(g(s),tl,30))}{u}'] for n,u,g in [(m[0].replace('台湾周辺の',''),m[1],m[2]) for m in MET[1:]]],chart=dict(cats=[md(v) for v in C],series=[['軍機',[T1(v) for v in C],'a'],['軍艦',[s.tw(3)(v) for v in C],'b'],['公船',[s.tw(4)(v) for v in C],'c']],stack=0,unit='',line=1),note=f'台湾国防部が{md(tl)}の朝に発表した24時間分です'+('。線の途切れは、記録がない日です' if any(f(v) is None for v in C for f in(T1,s.tw(3),s.tw(4))) else ''),src=[['台湾国防部',(s.W[tl.isoformat()][5] or 'https://www.mnd.gov.tw/')]]))
  cr=[]
  for n,uu,g in MET:
    f=g(s);b0=last if n.startswith('尖閣') else tl
    if not b0:continue
    v,p,m7,m30,l1=f(b0),f(b0-DAY),s.mean(f,b0,7),s.mean(f,b0,30),f(b0.replace(year=b0.year-1) if (b0.month,b0.day)!=(2,29) else b0-DAY*365);cr.append([n+f'（{md(b0)}）',f1(v,uu),f1(p,uu),f1(m7,uu),f1(m30,uu),f1(l1,uu)])
  n0,n1=u(sh7),u(s.ships(d-DAY*13,d-DAY*7));cr.append(['公表された中露の艦船（7日）',f'{n0}隻',f'{n1}隻*','－',f1(u(s.ships(*W(30)))/30*7 if s.F else None,'隻*'),'－'])
  S.append(dict(k='table',title='過去との比較',head=['','この日','前の日','前の7日平均','前の30日平均','1年前'],rows=cr,w=[3.8,1.5,1.5,1.7,1.7,1.5],num=1,note='* 艦船は、前の7日間の数と、30日間の数を7日分にならした値です。－は記録がないことを表し、0とは違います',src=[['海上保安庁',s.sk.get('url','')],['台湾国防部','https://www.mnd.gov.tw/'],['統合幕僚監部','https://www.mod.go.jp/js/press/']]))
  U={}
  for q in S:
    for n,l in q.get('src',[]):
      if l:U.setdefault(n,l)
  S.append(dict(k='src',title='出典と注意',src=[[n,l] for n,l in U.items()]+[['地図：Natural Earth（パブリックドメイン）','https://www.naturalearthdata.com/']],points=['公表された情報だけを使っています。公表されていない動きは入っていません','艦船の場所は、発表で示された日時のもので、いまの位置ではありません','自衛隊、米軍、海上保安庁の位置や動きは載せていません','予測や、危険度の判定はしていません','発表の追加や訂正で、数が変わることがあります'],note=PAGE))
  return dict(v=1,date=I,gen=now.isoformat(timespec='seconds'),slides=S)
COL=dict(cn='#ff7466',ru='#b79bff',cg='#ffb03a',now='#ff9a3c',old='#5fb4ff')
def fit(q,ar=1.22):   # 動きのある範囲に寄せる。狭くなりすぎないよう、南北は8度以上
  P=[m['p'] for m in q.get('marks',[])]+[p for m in q.get('marks',[]) if m['r'] for p in G['RT'][m['r']]]+[(l[i],l[i+1]) for _,l in q.get('tracks',[]) for i in range(0,len(l),2)]
  for l in q.get('now',[])+q.get('old',[]):P+=[tuple(p) for p in l] if isinstance(l[0],(list,tuple)) else [(l[i],l[i+1]) for i in range(0,len(l),2)]
  P=[p for p in P if 116<p[0]<155 and 15<p[1]<52] or [(122,23.5),(131,29)];x0,x1,y0,y1=min(p[0] for p in P),max(p[0] for p in P),min(p[1] for p in P),max(p[1] for p in P);cx,cy=(x0+x1)/2,(y0+y1)/2;k=math.cos(math.radians(cy));h=max(8,y1-y0+2.4,((x1-x0+2.4)*k)/ar);w=h*ar/k
  return cx-w/2,cy-h/2,cx+w/2,cy+h/2
def draw(o,q,coast,box,w=1500):   # 地図。文字は入れず、番号だけを描く（名前は資料側の文字で重ねる）
  from PIL import Image,ImageDraw,ImageFont
  a,b,c,e=box;k=math.cos(math.radians((b+e)/2));h=round(w*(e-b)/((c-a)*k));A=2;X=lambda p:((p[0]-a)/(c-a)*w*A,(e-p[1])/(e-b)*h*A);im=Image.new('RGB',(w*A,h*A),'#0c2430');g=ImageDraw.Draw(im)
  for lo in range(100,175,5):g.line([X((lo,b)),X((lo,e))],fill='#15343f',width=A)
  for la in range(0,60,5):g.line([X((a,la)),X((c,la))],fill='#15343f',width=A)
  for l in coast:g.polygon([X((l[i],l[i+1])) for i in range(0,len(l),2)],fill='#29463f',outline='#6fae9e')
  def line(P,col,wd,dash=0):
    P=[X(p) for p in P]
    if dash:
      for p,r in zip(P,P[1:]):
        L=math.hypot(r[0]-p[0],r[1]-p[1]);n=max(1,int(L/(18*A)))
        for i in range(n):f,t=i/n,(i+.58)/n;g.line([(p[0]+(r[0]-p[0])*f,p[1]+(r[1]-p[1])*f),(p[0]+(r[0]-p[0])*t,p[1]+(r[1]-p[1])*t)],fill=col,width=wd*A)
    else:g.line(P,fill=col,width=wd*A,joint='curve')
  F=lambda l:[(l[i],l[i+1]) for i in range(0,len(l),2)]
  if 'marks' in q:
    for l in q['cg']:line(F(l),COL['cg'],2)
    for n,l in q['tracks']:line(F(l),COL['cn' if n=='中国' else 'ru'],5)
    for m in q['marks']:
      if m['r']:line(G['RT'][m['r']],COL['cn' if m['nat']=='中国' else 'ru'],4,1)
    try:ft=ImageFont.load_default(34*A)
    except TypeError:ft=ImageFont.load_default()
    U=[];r=27*A
    for m in q['marks']:
      x,y=X(m['p']);t=0
      while any(math.hypot(x-i,y-j)<2*r+2 for i,j in U) and t<24:t+=1;x,y=X(m['p']);x+=math.cos(t*1.05)*(2*r+4)*(1+t//6);y+=math.sin(t*1.05)*(2*r+4)*(1+t//6)
      x=min(max(x,r+4),w*A-r-4);y=min(max(y,r+4),h*A-r-4);U.append((x,y));g.ellipse([x-r,y-r,x+r,y+r],fill=COL['cn' if m['nat']=='中国' else 'ru'],outline='#ffffff',width=3*A);g.text((x,y),str(m['n']),fill='#1a0b08',font=ft,anchor='mm')
  else:
    fx=lambda l:l if isinstance(l[0],(list,tuple)) else F(l)
    for l in q['old']:line([(p[0]-.13,p[1]-.13) for p in fx(l)],COL['old'],5)
    for l in q['now']:line(fx(l),COL['now'],5)
  im.resize((w,h),Image.LANCZOS).save(o,quality=88);return w,h
PL=[['対馬',129.33,34.4],['宮古',125.3,24.8],['石垣',124.2,24.4],['奄美',129.4,28.3],['福岡',130.4,33.6],['鹿児島',130.55,31.6],['上海',121.4,31.2],['福州',119.3,26.0],['済州島',126.5,33.4],['佐渡',138.4,38.0],['ウラジオストク',131.9,43.1],['サハリン',142.8,47.5],['沖縄',127.9,26.5],['尖閣',123.6,25.85],['与那国',123,24.45],['台湾',121,23.7],['九州',131,32.6],['東京',139.75,35.7],['北海道',142.8,43.4],['韓国',127.8,36.4],['中国',119.9,29.2]]
def labels(box,marks=()):   # 番号や、ほかの地名と重なるものは、上にずらすか外す
  a,b,c,e=box;f=lambda x,y:((x-a)/(c-a),(e-y)/(e-b));M=[f(*m['p']) for m in marks];O=[];big={'尖閣','与那国','沖縄','台湾','対馬','東京','九州','北海道','韓国','中国'}
  for n,x,y in sorted(PL,key=lambda v:v[0] not in big):
    x,y=f(x,y)
    if any(abs(x-i)<.06 and abs(y-j)<.045 for i,j in M):y-=.075
    if .05<x<.95 and .04<y<.96 and not any(abs(x-i)<.085 and abs(y-j)<.045 for _,i,j in O) and not any(abs(x-i)<.05 and abs(y-j)<.04 for i,j in M):O.append([n,round(x,4),round(y,4)])
  return O
def pptx(o,m,folder):
  from pptx import Presentation
  from pptx.util import Inches as I,Pt
  from pptx.chart.data import CategoryChartData
  from pptx.enum.chart import XL_CHART_TYPE as CT,XL_LEGEND_POSITION as LP
  from pptx.enum.dml import MSO_THEME_COLOR as TC
  from pptx.enum.shapes import MSO_SHAPE as MS
  from pptx.enum.text import PP_ALIGN as AL,MSO_ANCHOR as AN
  from pptx.dml.color import RGBColor
  p=Presentation(R+'/report_template.pptx');LY={l.name:l for l in p.slide_layouts};A=TC;hexc=lambda h:RGBColor.from_string(h.lstrip('#').upper())
  p.core_properties.title=f'日本周辺の動き 日報 {m["date"]}';p.core_properties.author='地球情報管制室'
  def txt(s,x,y,w,h,runs,size=14,color=A.TEXT_1,bold=False,al=AL.LEFT,an=AN.TOP,name='文字'):   # runs：段落のリスト。段落は文字か [文字,大きさ,色,太字,リンク] のリスト
    b=s.shapes.add_textbox(I(x),I(y),I(w),I(h));b.name=name;t=b.text_frame;t.word_wrap=True;t.margin_left=t.margin_right=t.margin_top=t.margin_bottom=0;t.vertical_anchor=an
    for i,q in enumerate(runs if isinstance(runs,list) else [runs]):
      g=t.paragraphs[0] if i==0 else t.add_paragraph();g.alignment=al
      for u in (q if isinstance(q,list) else [(q,)]):
        u=list(u)+[None]*(5-len(u));r=g.add_run();r.text=u[0];r.font.size=Pt(u[1] or size);r.font.bold=bool(bold if u[3] is None else u[3])
        if u[4]:r.hyperlink.address=u[4]
        else:
          c=u[2] if u[2] is not None else color
          if isinstance(c,str):r.font.color.rgb=hexc(c)
          else:r.font.color.theme_color=c
    return b
  def foot(s,q,n):
    if q.get('note'):txt(s,.6,6.62,12.1,.28,q['note'],11,A.ACCENT_6,name='注記')
    L=[('出典：',11,A.ACCENT_6)]
    for i,(a,u) in enumerate([z for z in q.get('src',[]) if z[1]]):L+=([('、',11,A.ACCENT_6)] if i else [])+[(a,11,None,None,u)]
    if len(L)>1:txt(s,.6,6.92,11.2,.28,[L],11,name='出典')
    txt(s,12.1,6.92,.6,.28,str(n),11,A.ACCENT_6,al=AL.RIGHT,name='ページ番号')
  def table(s,x,y,w,rows,head,ws,rh,size=14,num=0):
    t=s.shapes.add_table(len(rows)+1,len(head),I(x),I(y),I(w),I(rh*(len(rows)+1)));t.name='表';t=t.table;T=sum(ws)
    tp=t._tbl.tblPr;tp.set('bandRow','0');tp.set('firstRow','1')
    for i,v in enumerate(ws):t.columns[i].width=I(w*v/T)
    for i,row in enumerate([head]+rows):
      t.rows[i].height=I(rh)
      for j,v in enumerate(row):
        c=t.cell(i,j);c.margin_left=c.margin_right=I(.1);c.margin_top=c.margin_bottom=I(.03);c.vertical_anchor=AN.MIDDLE;c.fill.solid();c.fill.fore_color.theme_color=A.TEXT_2 if i==0 else A.BACKGROUND_2 if i%2==0 else A.BACKGROUND_1
        g=c.text_frame.paragraphs[0];g.alignment=AL.RIGHT if num and j else AL.LEFT;r=g.add_run();r.text=str(v);r.font.size=Pt(size);r.font.bold=i==0 or (num and j==1);r.font.color.theme_color=A.BACKGROUND_1 if i==0 else A.TEXT_1
  for n,q in enumerate(m['slides'],1):
    s=p.slides.add_slide(LY['表紙' if q['k']=='cover' else '本文']);H={h.placeholder_format.idx:h for h in s.placeholders};H[100].text_frame.text=q['title'];H[100].name='題名'
    for h in H.values():h.text_frame.margin_left=h.text_frame.margin_right=0
    notes=[q['title']]
    if q['k']=='cover':
      H[101].text_frame.text=q['date'];t=H[102].text_frame
      for i,v in enumerate(q['points']):
        g=t.paragraphs[0] if i==0 else t.add_paragraph();g.text=v;g.space_after=Pt(12)
      txt(s,.8,6.75,11.7,.3,q['note'],12,A.BACKGROUND_2,name='作成時刻');notes+=q['points']
    elif q['k']=='stat':
      for i,(a,v,u,c) in enumerate(q['stats']):
        x,y=.6+(i%2)*2.3,1.55+(i//2)*2.45;b=s.shapes.add_shape(MS.ROUNDED_RECTANGLE,I(x),I(y),I(2.15),I(2.25));b.name=a;b.adjustments[0]=.05;b.fill.solid();b.fill.fore_color.theme_color=A.BACKGROUND_2;b.line.fill.background();b.shadow.inherit=False
        txt(s,x+.12,y+.15,1.91,.55,a,12,A.ACCENT_6,al=AL.CENTER,name=a+'の名前');txt(s,x+.05,y+.72,2.05,.8,[[(v,38,A.ACCENT_4 if '侵入' in a else A.TEXT_2,True),(' '+u,14,A.TEXT_1,False)]],al=AL.CENTER,an=AN.MIDDLE,name=a+'の数');txt(s,x+.1,y+1.6,1.95,.5,c,11.5,A.TEXT_1,al=AL.CENTER,name=a+'の補足')
      c=q['chart'];d=CategoryChartData();d.categories=c['cats']
      for a,v,_ in c['series']:d.add_series(a,v)
      f=s.shapes.add_chart(CT.COLUMN_STACKED if c['stack'] else CT.LINE,I(5.35),I(1.5),I(7.4),I(4.95),d);f.name='グラフ';h=f.chart;h.font.size=Pt(12);h.font.color.theme_color=A.TEXT_1;h.has_legend=True;h.legend.position=LP.TOP;h.legend.include_in_layout=False;h.has_title=False
      va,ca=h.value_axis,h.category_axis;va.major_gridlines.format.line.color.rgb=RGBColor(0xDD,0xE5,0xE2);va.format.line.fill.background();va.tick_labels.number_format='0';va.tick_labels.number_format_is_linked=False;ca.format.line.color.rgb=RGBColor(0x9A,0xAA,0xA6)
      from lxml import etree
      k=max(1,len(c['cats'])//8);ns='{http://schemas.openxmlformats.org/drawingml/2006/chart}'
      for tag in('tickLblSkip','tickMarkSkip'):
        e=etree.SubElement(ca._element,ns+tag);e.set('val',str(k));ca._element.remove(e);nm=ca._element.find(ns+'noMultiLvlLbl');nm.addprevious(e) if nm is not None else ca._element.append(e)
      CO=dict(x=A.ACCENT_4,y=A.ACCENT_5,a=A.ACCENT_2,b=A.ACCENT_3,c=A.ACCENT_6)
      for a,(_,_,z) in zip(h.plots[0].series,c['series']):
        if c['stack']:a.format.fill.solid();a.format.fill.fore_color.theme_color=CO[z]
        else:a.format.line.color.theme_color=CO[z];a.format.line.width=Pt(2.5);a.smooth=False;a.marker.style=None
      if c['stack']:h.plots[0].gap_width=25;h.plots[0].overlap=100
      notes+=[f'{a}：{v}{u}（{c}）' for a,v,u,c in q['stats']]
    elif q['k'] in('map','map2'):
      w,h=q['size'];MH=5.0;MW=MH*w/h;pic=s.shapes.add_picture(f'{folder}/{m["date"]}-{q["map"]}.jpg',I(.6),I(1.5),height=I(MH));pic.name='地図';pic._element.nvPicPr.cNvPr.set('descr',q['title']+'の地図')
      for a,x,y in q['labels']:txt(s,.6+x*MW-.5,1.5+y*MH-.11,1,.22,a,10,'#dff3ec',al=AL.CENTER,an=AN.MIDDLE,name='地名 '+a)
      X=.6+MW+.35;WR=12.73-X;lg=[]
      for a,c in q['legend']:lg+=[('■ ',12,COL[c],True),(a+'　',12,A.TEXT_1)]
      txt(s,X,1.5,WR,.3,[lg],12,name='凡例')
      if q['k']=='map':
        if not q['list']:txt(s,X,2.1,WR,.6,'この7日間に、場所の分かる艦船の公表はありません。',16,name='公表なし')
        rh=min(.72,4.6/max(1,len(q['list'])))
        for i,(a,nat,hh,t) in enumerate(q['list']):
          y=2.0+i*rh;b=s.shapes.add_shape(MS.OVAL,I(X),I(y+.03),I(.36),I(.36));b.name=f'番号{a}';b.fill.solid();b.fill.fore_color.rgb=hexc(COL['cn' if nat=='中国' else 'ru']);b.line.fill.background();b.shadow.inherit=False;g=b.text_frame;g.margin_left=g.margin_right=g.margin_top=g.margin_bottom=0;g.vertical_anchor=AN.MIDDLE;g=g.paragraphs[0];g.alignment=AL.CENTER;r=g.add_run();r.text=str(a);r.font.size=Pt(12);r.font.bold=True;r.font.color.theme_color=A.TEXT_1
          txt(s,X+.5,y,WR-.5,rh,[[(hh,12.5,None,True)],[(t if len(t)<50 else t[:48]+'…',11,None,False)]],name=f'説明{a}');notes.append(f'{a}. {hh}　{t}')
      else:table(s,X,2.0,WR,q['rows'],q['head'],[2.4,1.5,1.5],.44,13,1);notes+=['　'.join(r) for r in q['rows']]
    elif q['k']=='table':table(s,.6,1.5,12.13,q['rows'],q['head'],q['w'],.48 if len(q['rows'])>7 else .62,14,q.get('num',0));notes+=['　'.join(map(str,r)) for r in q['rows']]
    else:
      b=txt(s,.6,1.5,5.8,4.8,[[(v,15)] for v in q['points']],15,name='注意')
      for g in b.text_frame.paragraphs:g.space_after=Pt(12)
      z=s.shapes.add_shape(MS.ROUNDED_RECTANGLE,I(6.8),I(1.5),I(5.93),I(4.8));z.name='出典の枠';z.adjustments[0]=.03;z.fill.solid();z.fill.fore_color.theme_color=A.BACKGROUND_2;z.line.fill.background();z.shadow.inherit=False
      b=txt(s,7.1,1.75,5.4,4.3,[[(a,14,None,None,u)] for a,u in q['src']],14,name='出典の一覧')
      for g in b.text_frame.paragraphs:g.space_after=Pt(10)
    if q['k']=='src':txt(s,.6,6.92,11,.28,[[('地球情報管制室',11,None,None,q['note'])]],11,name='ページへのリンク');txt(s,12.1,6.92,.6,.28,str(n),11,A.ACCENT_6,al=AL.RIGHT,name='ページ番号')
    elif q['k']!='cover':foot(s,q,n)
    s.notes_slide.notes_text_frame.text='\n'.join(notes+[f'出典：{a} {u}' for a,u in q.get('src',[]) if u])
  p.save(o)
def xlsx(o,s,d,m):   # 式には計算ずみの値も入れておく（スマホの表示では計算されないため）
  import xlsxwriter
  w=xlsxwriter.Workbook(o,{'strings_to_urls':False});w.set_properties({'title':f'日本周辺の動き 日報 {d}','author':'地球情報管制室'});F=lambda **k:w.add_format({'font_name':'Yu Gothic','font_size':11,'valign':'vcenter',**k})
  hd,tx,dy,nm,av,ti,nt,ip,lk,wr=F(bold=1,bg_color='#0B2E2B',font_color='#FFFFFF',text_wrap=1,border=1,border_color='#C9D6D2'),F(),F(num_format='yyyy/mm/dd',align='left'),F(num_format='#,##0'),F(num_format='#,##0.0',align='right'),F(bold=1,font_size=16,font_color='#0B2E2B'),F(font_color='#6B7F7A',text_wrap=1,valign='top'),F(num_format='yyyy/mm/dd',bg_color='#FFFF00',font_color='#0000FF',bold=1,align='left',border=1),F(font_color='#0F8F6B',underline=1),F(text_wrap=1)
  C,K,T,Y,V,Q=[w.add_worksheet(n) for n in('比較','尖閣_日ごと','台湾_日ごと','尖閣_年ごと','艦船の記録','出典')]
  for z in(C,K,T,Y,V,Q):z.hide_gridlines(2)
  X=lambda v:dt.datetime(v.year,v.month,v.day);days=[k for k in s.S if k<=d.isoformat()];ks=[];a=D(min(days)) if days else d;b=D(max(days)) if days else d
  while a<=b:ks.append(a);a+=DAY
  for z,H,W in((K,['日付','隻数','うち領海侵入','船番（新聞の記事から）','出どころ'],[12,9,13,34,14]),(T,['発表日','軍機','中間線越えなど','軍艦','公船','出典'],[12,9,15,9,9,48])):
    for i,(h,u) in enumerate(zip(H,W)):z.write(0,i,h,hd);z.set_column(i,i,u)
    z.freeze_panes(1,1)
  for i,k in enumerate(ks,1):
    q=s.S.get(k.isoformat());n=s.senk(k);K.write_datetime(i,0,X(k),dy)
    if n is not None:K.write_number(i,1,n,nm);K.write_number(i,2,q['x'] if q else 0,nm)
    K.write(i,3,'、'.join('海警'+v for v in (q or {}).get('s',[])),tx);K.write(i,4,(q or {}).get('src','海上保安庁' if n==0 else '記録なし'),tx)
  tk=sorted(k for k in s.W if k<=d.isoformat())
  for i,k in enumerate(tk,1):
    r=s.W[k];T.write_datetime(i,0,X(D(k)),dy)
    for j in range(1,5):
      if r[j] is not None:T.write_number(i,j,r[j],nm)
    T.write_string(i,5,r[5] or '',tx)
  K.autofilter(0,0,len(ks),4);T.autofilter(0,0,max(1,len(tk)),5);nK,nT=len(ks)+1,len(tk)+1
  C.set_column(0,0,26);C.set_column(1,5,14);C.write(0,0,'過去との比較',ti);C.set_row(0,26);C.write(2,0,'比べる日',F(bold=1));base=min([v for v in(ks[-1] if ks else d,D(tk[-1]) if tk else d)]);C.write_datetime(2,1,X(base),ip);C.write(2,2,'← 黄色いセルの日付を変えると、表の数字が変わります',F(font_color='#6B7F7A'))
  for i in range(1,14):C.set_row(i,20)
  C.set_landscape();C.set_paper(9);C.fit_to_pages(1,1)
  for z in(K,T,V,Q,Y):z.set_landscape();z.set_paper(9);z.fit_to_pages(1,0)
  for i,h in enumerate(['項目','この日','前の日','前の7日平均','前の30日平均','1年前']):C.write(4,i,h,hd)
  pv=lambda v,f:'－' if v is None else v
  for i,(n,u,g) in enumerate(MET):
    r=5+i;sh,col,N=('尖閣_日ごと','B',nK) if i==0 else ('台湾_日ごと','BCDE'[i-1],nT);A=f"'{sh}'!$A$2:$A${N}";B=f"'{sh}'!${col}$2:${col}${N}";f=g(s);C.write(r,0,f'{n}（{u}）',tx)
    one=lambda e:f'=IFERROR(IF(INDEX({B},MATCH({e},{A},0))="","－",INDEX({B},MATCH({e},{A},0))),"－")';mean=lambda k:f'=IFERROR(AVERAGEIFS({B},{A},">="&($B$3-{k}),{A},"<"&$B$3),"－")'
    def am(k):V_=[v for v in (f(base-DAY*j) for j in range(1,k+1)) if v is not None];return sum(V_)/len(V_) if V_ else None
    ly=base.replace(year=base.year-1) if (base.month,base.day)!=(2,29) else base.replace(year=base.year-1,day=28);R_=F(num_format='#,##0',align='right')
    for c,(e,v,z) in enumerate(((one('$B$3'),f(base),R_),(one('$B$3-1'),f(base-DAY),R_),(mean(7),am(7),av),(mean(30),am(30),av),(one('EDATE($B$3,-12)'),f(ly),R_)),1):C.write_formula(r,c,e,z,pv(v,0))
  C.merge_range(11,0,12,5,'－は記録がないことを表し、0とは違います。平均は、記録のある日だけで計算します。数え方の都合で、船の交代の日は隻数が多く見えます。',nt)
  if ks:
    ch=w.add_chart({'type':'column'});i0=max(2,nK-59);ch.add_series({'name':'隻数','categories':f"='尖閣_日ごと'!$A${i0}:$A${nK}",'values':f"='尖閣_日ごと'!$B${i0}:$B${nK}",'fill':{'color':'#D9A520'},'gap':25});ch.add_series({'name':'うち領海侵入','categories':f"='尖閣_日ごと'!$A${i0}:$A${nK}",'values':f"='尖閣_日ごと'!$C${i0}:$C${nK}",'fill':{'color':'#D03B3B'},'overlap':100})
    ch.set_title({'name':'尖閣の海警の船（直近60日）','name_font':{'size':13},'overlay':False});ch.set_x_axis({'date_axis':True,'num_format':'m/d','major_unit':7,'major_unit_type':'days'});ch.set_y_axis({'major_gridlines':{'visible':1,'line':{'color':'#DDE5E2'}},'num_format':'0'});ch.set_legend({'position':'bottom'});ch.set_size({'width':760,'height':300});C.insert_chart(14,0,ch,{'object_position':3})
  if tk:
    ch=w.add_chart({'type':'line'});i0=max(2,nT-29)
    for n,c,z in(('軍機','B','#E8791A'),('軍艦','D','#3B7FC4'),('公船','E','#6B7F7A')):ch.add_series({'name':n,'categories':f"='台湾_日ごと'!$A${i0}:$A${nT}",'values':f"='台湾_日ごと'!${c}${i0}:${c}${nT}",'line':{'color':z,'width':2.25}})
    ch.set_title({'name':'台湾の周り（直近30回の発表）','name_font':{'size':13},'overlay':False});ch.set_x_axis({'date_axis':True,'num_format':'m/d','major_unit':5,'major_unit_type':'days'});ch.set_y_axis({'major_gridlines':{'visible':1,'line':{'color':'#DDE5E2'}},'num_format':'0'});ch.set_legend({'position':'bottom'});ch.set_size({'width':760,'height':300});C.insert_chart(31,0,ch,{'object_position':3})
  for i,(h,u) in enumerate(zip(['年','いた日数','のべ隻数','領海侵入の日数','注'],[8,12,12,16,34])):Y.write(0,i,h,hd);Y.set_column(i,i,u)
  ys=sorted({k.year for k in ks})
  for i,y in enumerate(ys,1):
    A,B,E=[f"'尖閣_日ごと'!${c}$2:${c}${nK}" for c in'ABC'];z=f'{A},">="&DATE({y},1,1),{A},"<="&DATE({y},12,31)';vs=[(s.senk(k) or 0,s.x(k)) for k in ks if k.year==y];Y.write_string(i,0,str(y),tx)
    for c,(e,v) in enumerate(((f'=COUNTIFS({z},{B},">0")',sum(a>0 for a,_ in vs)),(f'=SUMIFS({B},{z})',sum(a for a,_ in vs)),(f'=COUNTIFS({z},{E},">0")',sum(b for _,b in vs))),1):Y.write_formula(i,c,e,nm,v)
    Y.write(i,4,'9月14日から' if y==2012 else f'{md(ks[-1])}まで' if y==ys[-1] else '',tx)
  Y.freeze_panes(1,0)
  for i,(h,u) in enumerate(zip(['日時','国','艦番号','艦名','級','種類','確認された場所','緯度（目安）','経度（目安）','出典'],[17,8,9,12,18,18,34,12,12,60])):V.write(0,i,h,hd);V.set_column(i,i,u)
  L=list(reversed([r for r in s.F if r['d']<=d.isoformat()]))
  for i,r in enumerate(L,1):
    for j,v in enumerate((r['t'].replace('T',' '),r['nat'],r['no'],r['name'],r['cls'],r['kind'],r['w'])):V.write_string(i,j,v,tx)
    if r['p']:V.write_number(i,7,round(r['p'][1],2),F(num_format='0.00'));V.write_number(i,8,round(r['p'][0],2),F(num_format='0.00'))
    if r['u'].startswith('https://'):V.write_url(i,9,r['u'],lk,r['u'])
  V.freeze_panes(1,0);V.autofilter(0,0,max(1,len(L)),9)
  Q.set_column(0,0,48);Q.set_column(1,1,70);Q.write(0,0,'出典と注意',ti);r=2;z=m['slides'][-1]
  for a,u in z['src']:Q.write(r,0,a,wr);Q.write_url(r,1,u,lk,u);r+=1
  r+=1
  for v in z['points']+['緯度と経度は、発表の「島から見た方角と距離」や海峡の真ん中から計算した目安です',f'作成：{m["gen"][:16].replace("T"," ")}（日本時間）']:Q.merge_range(r,0,r,1,v,wr);r+=1
  w.close()
def make(s,d,out,now,coast):
  m=model(s,d,now);os.makedirs(out,exist_ok=True);I=d.isoformat()
  for q in m['slides']:
    if 'draw' in q:g=q.pop('draw');b=fit(g);q['size']=draw(f'{out}/{I}-{q["map"]}.jpg',g,coast,b);q['labels']=labels(b,g.get('marks',()))
  pptx(f'{out}/{I}.pptx',m,out);xlsx(f'{out}/{I}.xlsx',s,d,m);json.dump(m,open(f'{out}/{I}.json','w'),ensure_ascii=False,separators=(',',':'));return m
def main(O='.',keep=31,back=14,per=3):
  now=dt.datetime.now(Z);out=O+'/report';os.makedirs(out,exist_ok=True);X=rd(out+'/index.json') or {'v':1,'list':[]};L={x['d']:x for x in X['list'] if os.path.exists(f'{out}/{x["d"]}.pptx')};s=Data(O)
  if not s.live.get('fleet') or not s.S:raise SystemExit('元のデータがない')
  td=now.date();old=lambda d,mn:d.isoformat() not in L or (now-dt.datetime.fromisoformat(L[d.isoformat()]['gen'])).total_seconds()>mn*60;todo=[]
  if old(td,55):todo.append(td)
  y=td-DAY;g=L.get(y.isoformat())
  if not g or (dt.datetime.fromisoformat(g['gen']).date()<=y) or (now.hour>=12 and dt.datetime.fromisoformat(g['gen'])<now.replace(hour=12,minute=0,second=0,microsecond=0)):todo.append(y)
  todo+=[d for d in(td-DAY*i for i in range(2,back)) if d.isoformat() not in L];coast=(rd(O+'/coast.json') or {'p':[]})['p']
  for d in todo[:per]:
    m=make(s,d,out,now,coast);L[d.isoformat()]={'d':d.isoformat(),'gen':m['gen'],'p':m['slides'][0]['points'][0],'size':[os.path.getsize(f'{out}/{d}.{e}') for e in('pptx','xlsx')]};print('report',d)
  L=dict(sorted(L.items(),reverse=True)[:keep])
  for f in os.listdir(out):
    if f!='index.json' and f[:10] not in L:os.remove(f'{out}/{f}')
  json.dump({'v':1,'updated':now.isoformat(timespec='seconds'),'list':list(L.values())},open(out+'/index.json','w'),ensure_ascii=False,separators=(',',':'))
if __name__=='__main__':main()
