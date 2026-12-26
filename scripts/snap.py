# 巻き戻し用の記録：1時間ごと。72時間分と、毎日9時ごろの分を30日残す
import datetime as dt,json,os,sys
Z=dt.timezone(dt.timedelta(hours=9));now=dt.datetime.now(Z);D='hist';os.makedirs(D,exist_ok=True);rd=lambda f:json.load(open(f)) if os.path.exists(f) else {};n=f'{now:%Y%m%d%H}'
if not os.path.exists(f'{D}/{n}.json'):
  l,w,s,c,m=(rd(x+'.json') for x in('live','world','news','cyber','market'));a=c.get('attack',{})
  json.dump({'t':now.isoformat(timespec='seconds'),'live':{k:l[k] for k in('quakes','volcano','weather','air','typhoon','updated') if k in l},'world':{k:w[k] for k in('quakes','nature','space','updated') if k in w},'news':{k:s[k] for k in('news','gdacs') if k in s},'cyber':{'attack':{**{k:v for k,v in a.items() if k!='hist'},'hist':{}}} if a else {},'market':{'coin':{'time':m['coin']['time'],'list':[x[:4] for x in m['coin']['list']]},'fx':[[x[0],x[1],x[2][-1]] for x in m['fx']['list']]} if 'coin' in m and 'fx' in m else {}},open(f'{D}/{n}.json','w'),ensure_ascii=False,separators=(',',':'))
F=sorted(f[:-5] for f in os.listdir(D) if f[:10].isdigit());K=[]
seen=set()
for f in F:
  t=dt.datetime.strptime(f,'%Y%m%d%H').replace(tzinfo=Z);o=now-t;first=t.hour>=9 and t.date() not in seen
  if first:seen.add(t.date())
  if o<=dt.timedelta(hours=73) or first and o<=dt.timedelta(days=31):K.append(f)
  else:os.remove(f'{D}/{f}.json')
json.dump(K,open(f'{D}/index.json','w'));print('snap',len(K),K[-1])
