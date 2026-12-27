# 尖閣の記録を比べる計算。海上保安庁の日ごとの公表値だけを使う。過去の事実だけを数え、予測や危険度の判定はしない
import datetime as dt,statistics as st
D=dt.date.fromisoformat;I=lambda d:d.isoformat();add=lambda d,n:d+dt.timedelta(days=n)
def table(h):return {f'{k}-{r[0]:02}':(r[1],r[2] if len(r)>2 else 0) for k,v in h.items() for r in v}
def total(M,a,b):   # aからbまで（両端を含む）の [いた日数, のべ隻数, 領海侵入の日数]
  V=[M[I(add(a,i))] for i in range((b-a).days+1) if I(add(a,i)) in M];return [len(V),sum(v[0] for v in V),sum(v[1]>0 for v in V)]
def place(v,H):   # いつもの範囲（過去の期間の下から1割〜上から1割）と比べる。期間が12より少なければ、まだ言えない
  if len(H)<12:return None
  S=sorted(H);lo,hi=S[len(S)//10],S[-1-len(S)//10];return 1 if v>hi else -1 if v<lo else 0
def swaps(M,a,b):   # 交代とみられる日：前後3日の真ん中の値より、1.6倍以上かつ2隻以上多い日。続いた日は1回と数える
  O=[]
  for i in range((b-a).days+1):
    d=add(a,i);n=M.get(I(d),(0,0))[0];N=[M[I(add(d,j))][0] for j in(-3,-2,-1,1,2,3) if I(add(d,j)) in M]
    if n and len(N)>=3 and n>=1.6*st.median(N) and n>=st.median(N)+2 and not(O and (d-D(O[-1])).days<3):O.append(I(d))
  return O
def stats(h,asof,wave):
  M=table(h);E=D(asof);F=D(min(M));R={'to':asof};w=lambda e:(add(e,-29),e)
  try:ly=E.replace(year=E.year-1)
  except ValueError:ly=E.replace(year=E.year-1,day=28)
  R['d30']=[total(M,*w(E)),total(M,*w(add(E,-30))),total(M,*w(ly))]
  R['mon']=[total(M,E.replace(day=1),E),total(M,ly.replace(day=1),ly)]
  P=[total(M,*w(add(E,-30*i))) for i in range(1,37) if add(E,-30*i-29)>=F];R['n']=len(P);R['lv']=[place(R['d30'][0][i],[p[i] for p in P]) for i in range(3)]
  S=swaps(M,max(F,add(E,-730)),E);G=[(D(b)-D(a)).days for a,b in zip(S,S[1:])]
  R['sw']={'n':len(S),'last':S[-6:],'first':sum(s[8:]=='01' for s in S),'gap':[min(G),round(st.median(G)),max(G)] if len(G)>=8 else None}
  B=[[],[],[],[]]
  for k,v in wave.items():
    if v is not None and k<=asof:B[0 if v<2 else 1 if v<4 else 2 if v<6 else 3].append(M.get(k,(0,0)))
  W=sorted(k for k,v in wave.items() if v is not None and k<=asof)
  if W:R['wv']={'from':W[0],'b':[[len(b),sum(x[0]==0 for x in b),sum(x[1]>0 for x in b)] for b in B]}   # [日数, 船がいなかった日, 領海侵入の日]
  return R
