# 世界の風（地上10m）：米国海洋大気庁の予報モデルGFS。2度おき、3日先まで6時間ごと。必要: eccodes, numpy
import concurrent.futures as cf,datetime as dt,io,json,os,sys,urllib.request as U
p=sys.argv[1];J=dt.timezone(dt.timedelta(hours=9));u=dt.timezone.utc;now=dt.datetime.now(u);old=json.load(open(p)) if os.path.exists(p) and os.path.exists('wind.bin') else {}
run=(now-dt.timedelta(hours=5)).replace(minute=0,second=0,microsecond=0);run=run.replace(hour=run.hour//6*6)
if old.get('run')==run.isoformat():print('wind fresh');sys.exit()
import eccodes as E,numpy as np
H=list(range(0,73,6))
def one(h):
  q=f'https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_1p00.pl?dir=%2Fgfs.{run:%Y%m%d}%2F{run:%H}%2Fatmos&file=gfs.t{run:%H}z.pgrb2.1p00.f{h:03}&var_UGRD=on&var_VGRD=on&lev_10_m_above_ground=on'
  b=U.urlopen(U.Request(q,headers={'User-Agent':'globe-room (personal dashboard)'}),timeout=60).read();assert b[:4]==b'GRIB';o={};i=0
  while i<len(b):
    n=int.from_bytes(b[i+8:i+16],'big');g=E.codes_new_from_message(b[i:i+n]);o[E.codes_get(g,'shortName')]=E.codes_get_values(g).reshape(181,360)[::2,::2];E.codes_release(g);i+=n
  return b''.join(np.clip(np.round(o[k]*3),-127,127).astype(np.int8).tobytes() for k in('10u','10v'))
try:
  with cf.ThreadPoolExecutor(2) as e:D=list(e.map(one,H))
  open('wind.bin','wb').write(b''.join(D));json.dump({'run':run.isoformat(),'updated':now.astimezone(J).isoformat(timespec='seconds'),'nx':180,'ny':91,'scale':3,'times':[(run+dt.timedelta(hours=h)).astimezone(J).isoformat() for h in H],'url':'https://www.nco.ncep.noaa.gov/pmb/products/gfs/'},open(p,'w'));print('wind',run,sum(map(len,D)))
except Exception as x:print('wind failed',repr(x)[:160])
