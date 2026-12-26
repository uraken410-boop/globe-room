"""受信ログの自動整理（Windows 常駐向け）
  python rf_pipeline.py                 常駐
  python rf_pipeline.py --once          1回だけ
  python rf_pipeline.py --sanitize-public public.json   公開向けに中身を落としたJSONを書いて終わる
聞いた内容を他人に伝えたり利用したりすることは、電波法59条で禁じられています。rf_events.json は自分だけで使ってください。"""
import argparse, csv, datetime as dt, hashlib, io, json, os, pathlib, random, re, sqlite3, subprocess, sys, tempfile, time, wave
from zoneinfo import ZoneInfo
import normalize as nz
UTC = dt.timezone.utc
KIWI_MAX, KIWI_COOL = 180, 15 * 60   # 公開受信機を守る上限。設定では変えられない


def load_config(p):
    import yaml
    c = yaml.safe_load(open(p, encoding='utf-8')) or {}
    base = pathlib.Path(p).resolve().parent
    for k in ('inbox', 'data', 'output'):
        c[k] = str((base / c[k]).resolve())
    c['_base'] = base
    return c


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode('utf-8')).hexdigest()


def iso(t):
    return dt.datetime.fromtimestamp(t, UTC).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def meta(name, tz='UTC'):
    """YYYYMMDD_HHMMSS_7090kHz_USB.wav のような名前から読む"""
    d = re.search(r'(20\d{6})[_-]?(\d{6})', name)
    f = re.search(r'(\d+(?:\.\d+)?)\s*(k|m)hz', name, re.I)
    m = re.search(r'(?:^|[_\-. ])(USB|LSB|NFM|WFM|FM|AM|CW|FT8|FSK|ALE|HFDL|FAX)(?=[_\-. ]|$)', name, re.I)
    t = dt.datetime.strptime(d[1] + d[2], '%Y%m%d%H%M%S').replace(tzinfo=ZoneInfo(tz) if tz != 'UTC' else UTC).timestamp() if d else None
    return dict(t=t, khz=float(f[1]) * (1000 if f[2].lower() == 'm' else 1) if f else None, mode=m[1].upper() if m else '')


def when(s):
    s = str(s).strip().replace(' ', 'T', 1)
    s = re.sub(r'Z$', '+00:00', s)
    d = dt.datetime.fromisoformat(s)
    return (d if d.tzinfo else d.replace(tzinfo=UTC)).timestamp()


class DB:
    def __init__(self, path):
        self.c = sqlite3.connect(path)
        self.c.executescript('PRAGMA journal_mode=WAL;CREATE TABLE IF NOT EXISTS seen(h TEXT PRIMARY KEY,at REAL);CREATE TABLE IF NOT EXISTS ev(id TEXT PRIMARY KEY,t REAL,j TEXT);CREATE TABLE IF NOT EXISTS off(p TEXT PRIMARY KEY,o INTEGER,m REAL,s INTEGER,head TEXT);CREATE TABLE IF NOT EXISTS kiwi(k TEXT PRIMARY KEY,last REAL,fail INTEGER,next REAL)')

    def new(self, h):
        r = self.c.execute('INSERT OR IGNORE INTO seen VALUES(?,?)', (h, time.time())).rowcount
        return r > 0

    def add(self, t, e):
        self.c.execute('INSERT OR REPLACE INTO ev VALUES(?,?,?)', (e['id'], t, json.dumps(e, ensure_ascii=False)))


def event(h, t, raw, m, cfg, src='local-live', station=None, dur=None, snr=None, prob=None, audio=None):
    s = nz.structure('rf' + h[:16], raw, m.get('khz'), m.get('mode', ''), prob)
    return dict(id=s['id'], timestampUtc=iso(t), stationName=station or cfg.get('station_name', '手元の受信機'), stationType='kiwisdr' if src.startswith('kiwi') else 'local', freqKhz=m.get('khz'), mode=m.get('mode') or 'VOICE_ASR', durationSec=dur, snrDb=snr,
                text=s['normalizedText'], rawText=raw, normalizedText=s['normalizedText'], corrections=s['corrections'], summary='', eventCategory=s['eventCategory'], notableFlag=s['notableFlag'],
                extractedEntities=dict(callsigns=s['detectedCallsigns'], locations=s['detectedLocations'], keywords=s['keywords'], numbers=re.findall(r'\b\d{3,}(?:\.\d+)?\b', s['normalizedText'])[:12]), coords=s['coords'], audioRef=audio, sourceType=src, confidence=s['confidence'])


def read_wav(p):
    import numpy as np
    with wave.open(str(p), 'rb') as w:
        n, r, c, b = w.getnframes(), w.getframerate(), w.getnchannels(), w.getsampwidth()
        d = w.readframes(n)
    if b == 1:
        a = (np.frombuffer(d, np.uint8).astype(np.float32) - 128) / 128
    elif b == 2:
        a = np.frombuffer(d, '<i2').astype(np.float32) / 32768
    elif b == 4:
        a = np.frombuffer(d, '<i4').astype(np.float32) / 2147483648
    else:
        raise ValueError(f'{b * 8}ビットのWAVは読めません')
    return a.reshape(-1, c).mean(1) if c > 1 else a, r


def vad(a, r, v):
    """静かな時の音量を基準に、声のある区間 [(開始秒, 終了秒, SNR)] を返す"""
    import numpy as np
    n = max(1, int(r * v['frame_ms'] / 1000)); k = len(a) // n
    if not k:
        return []
    db = 20 * np.log10(np.sqrt((a[:k * n].reshape(k, n) ** 2).mean(1)) + 1e-6)
    lo = float(np.percentile(db, 15)); on = db > max(lo + v['over_floor_db'], -55)
    if float(np.percentile(db, 95)) - lo < v['over_floor_db'] and np.median(db) > -40:   # 無音のない、切り出しずみの録音
        return [(0, min(k * n / r, v['max_seconds']), None)]
    S, f = [], n / r
    for i in np.flatnonzero(on):
        if S and i * f - S[-1][1] <= v['join_gap_seconds'] and (i + 1) * f - S[-1][0] <= v['max_seconds']:
            S[-1][1] = (i + 1) * f
        else:
            S.append([i * f, (i + 1) * f])
    return [(max(0, x - .2), min(len(a) / r, y + .3), round(float(db[int(x / f):max(int(x / f) + 1, int(y / f))].mean()) - lo, 1)) for x, y in S if y - x >= v['min_seconds']]


class Asr:
    def __init__(self, c):
        self.c, self.m = c, None

    def __call__(self, a, r):
        """→ (文, 確かさ)。使えないときは (None, None)"""
        if not self.c.get('enabled'):
            return None, None
        import numpy as np
        if self.m is None:
            from faster_whisper import WhisperModel
            self.m = WhisperModel(self.c['model'], device=self.c['device'], compute_type='default' if self.c['compute_type'] == 'auto' else self.c['compute_type'])
        if r != 16000:
            a = np.interp(np.arange(0, len(a), r / 16000), np.arange(len(a)), a).astype(np.float32)
        seg, _ = self.m.transcribe(a, language=self.c.get('language') or None, beam_size=5, condition_on_previous_text=False)
        L = [s for s in seg if s.no_speech_prob < .7]
        return (' '.join(s.text.strip() for s in L), float(np.exp(np.mean([s.avg_logprob for s in L])))) if L else ('', 0.0)


def do_wav(p, cfg, db, asr, src='local-live', station=None):
    import numpy as np
    raw = p.read_bytes(); h = sha(raw)
    if not db.new(h):
        return 0
    m = meta(p.name, cfg.get('timezone_of_files', 'UTC')); t0 = m['t'] or p.stat().st_mtime
    if nz.blocked(m['khz']):
        return 0
    a, r = read_wav(p); n = 0; clip = pathlib.Path(cfg['data'], 'clips'); clip.mkdir(parents=True, exist_ok=True)
    for x, y, snr in vad(a, r, cfg['vad']):
        z = a[int(x * r):int(y * r)]
        text, prob = asr(z, r)
        if text == '':
            continue
        k = sha(f'{h}|{x:.2f}'); q = clip / f'{k[:16]}.wav'
        with wave.open(str(q), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(r); w.writeframes((np.clip(z, -1, 1) * 32767).astype('<i2').tobytes())
        db.add(t0 + x, event(k, t0 + x, text or '（文字起こしなし）', m, cfg, src, station, round(y - x, 1), snr, prob, q.name)); n += 1
    return n


def rows_text(name, text, m, t0):
    """文の行 → (時刻, 文, 周波数など)。時刻のない行はファイルの時刻を使う"""
    for l in text.splitlines():
        if not l.strip():
            continue
        q = re.match(r'\[?(\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d)?(?:\.\d+)?(?:Z|[+-]\d\d:?\d\d)?)\]?\s*[,|]?\s*', l)
        f = re.search(r'(\d+(?:\.\d+)?)\s*(k|m)hz', l, re.I)
        y = dict(m)
        if f and not y['khz']:
            y['khz'] = float(f[1]) * (1000 if f[2].lower() == 'm' else 1)
        yield (when(q[1]) if q else t0), (l[q.end():] if q else l).strip(), y, None, None


def pick(d, *ks):
    for k in ks:
        for a in d:
            if a and re.sub(r'[^a-z]', '', a.lower()) == k and d[a] not in (None, ''):
                return d[a]


def rows_dict(L, m, t0):
    for d in L:
        t = pick(d, 'timestamputc', 'timestamp', 'time', 'datetime', 'ts'); k = pick(d, 'freqkhz', 'frequencykhz', 'freq', 'frequency'); y = dict(m)
        if k is not None:
            try:
                y['khz'] = float(k)
            except ValueError:
                pass
        y['mode'] = str(pick(d, 'mode') or y['mode']).upper(); s = pick(d, 'snrdb', 'snr')
        try:
            tt = when(t) if t else t0 + float(pick(d, 'start') or 0)
        except ValueError:
            continue
        yield tt, str(pick(d, 'text', 'message', 'decoded') or '').strip(), y, float(s) if s not in (None, '') and re.fullmatch(r'-?\d+(\.\d+)?', str(s)) else None, pick(d, 'stationname', 'station')


def do_text(p, cfg, db):
    s = p.stat(); key = str(p); o = db.c.execute('SELECT o,m,s,head FROM off WHERE p=?', (key,)).fetchone() or (0, 0, 0, '')
    if (s.st_mtime, s.st_size) == (o[1], o[2]):
        return 0
    m = meta(p.name, cfg.get('timezone_of_files', 'UTC')); t0 = m['t'] or s.st_mtime; ext = p.suffix.lower(); off, head = (0, '') if s.st_size < o[0] else (o[0], o[3] or '')
    if ext == '.json':
        try:
            j = json.loads(p.read_text('utf-8-sig'))
        except ValueError:
            return 0   # 書きかけ。次の回に読み直す
        R = list(rows_dict(j if isinstance(j, list) else j.get('events') or j.get('segments') or [j], m, t0)); off = s.st_size
    else:
        with open(p, 'rb') as f:
            f.seek(off); b = f.read(50_000_000)
        e = b.rfind(b'\n') + 1
        if not e:
            return 0
        t = b[:e].decode('utf-8-sig' if off == 0 else 'utf-8', 'replace')
        if ext == '.csv':
            if off == 0:
                head = t.splitlines()[0]
            R = list(rows_dict(csv.DictReader(io.StringIO(t if off == 0 else head + '\n' + t)), m, t0))
        elif t.lstrip().startswith('{'):
            L = []
            for l in t.splitlines():
                try:
                    L.append(json.loads(l))
                except ValueError:
                    pass
            R = list(rows_dict(L, m, t0))
        else:
            R = list(rows_text(p.name, t, m, t0))
        off += e
    n = 0
    for tt, x, y, snr, st in R:
        if not x or nz.blocked(y['khz']):
            continue
        h = sha(f'{tt:.0f}|{y["khz"]}|{x}')
        if db.new(h):
            db.add(tt, event(h, tt, x, y, cfg, station=st, snr=snr)); n += 1
    db.c.execute('INSERT OR REPLACE INTO off VALUES(?,?,?,?,?)', (key, off, s.st_mtime, s.st_size, head)); return n


def atomic(path, obj):
    path = pathlib.Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    fd, t = tempfile.mkstemp(dir=path.parent, suffix='.tmp')
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    for i in range(6):   # Windows では、ほかの人が開いていると置きかえに失敗することがある
        try:
            os.replace(t, path); return
        except PermissionError:
            time.sleep(.3 * (i + 1))
    os.unlink(t)


def sanitize(e):
    """公開向け：文、原文、コールサイン、音声、場所、局名を落とし、いつ・どの帯・どの種類かだけを残す"""
    k = e.get('freqKhz')
    return dict(id=sha(e['id'])[:12], timestampUtc=e['timestampUtc'][:15] + '0:00Z', stationName='非公開' if e['stationType'] == 'local' else '公開受信機', stationType=e['stationType'], freqKhz=round(k, -2) if k else None, mode=e['mode'], durationSec=e['durationSec'], snrDb=None, text='', summary=e.get('eventCategory', ''), extractedEntities=dict(callsigns=[], locations=[], keywords=[]), coords=None, audioRef=None, sourceType=e['sourceType'], confidence=None)


def export(cfg, db, public=None):
    since = time.time() - cfg['keep_days'] * 86400
    E = [json.loads(r[0]) for r in db.c.execute('SELECT j FROM ev WHERE t>=? ORDER BY t DESC LIMIT ?', (since, cfg['max_events']))]
    atomic(public or cfg['output'], dict(schemaVersion='1.0', generatedAt=iso(time.time()), sanitized=bool(public), events=[sanitize(e) for e in E] if public else E)); return len(E)


class Kiwi:
    """公開KiwiSDR：同時に1局、1回180秒まで、同じ局は15分空ける。失敗したら間隔を倍に延ばし、ほかの局を探し回らない"""
    def __init__(self, cfg, db, run=subprocess.run):
        self.cfg, self.db, self.run = cfg, db, run

    def due(self, now=None):
        now = now or time.time(); p = pathlib.Path(self.cfg['_base'], self.cfg['kiwi']['schedule'])
        T = [t for t in json.loads(p.read_text('utf-8')).get('tasks', []) if t.get('enabled') and t.get('target') == 'kiwisdr' and t.get('host') and not nz.blocked(float(t['freqKhz']))]
        for t in sorted(T, key=lambda t: t.get('priority', 9)):
            a = self.db.c.execute('SELECT last,fail,next FROM kiwi WHERE k=?', ('task:' + t['id'],)).fetchone() or (0, 0, 0)
            h = self.db.c.execute('SELECT last,fail,next FROM kiwi WHERE k=?', ('host:' + t['host'],)).fetchone() or (0, 0, 0)
            if now >= a[2] and now - h[0] >= KIWI_COOL and now >= h[2]:
                return t

    def once(self, now=None):
        k = self.cfg['kiwi']; t = self.due(now) if k.get('enabled') and k.get('recorder') else None
        if not t:
            return 0
        now = now or time.time(); sec = max(5, min(KIWI_MAX, int(t.get('maxSeconds', 60)))); d = pathlib.Path(self.cfg['data'], 'kiwi'); d.mkdir(parents=True, exist_ok=True)
        name = f"{dt.datetime.fromtimestamp(now, UTC):%Y%m%d_%H%M%S}_{float(t['freqKhz']):g}kHz_{t['mode']}"; bw = int(t.get('bandwidthHz', 2700)); lo, hi = {'USB': (300, bw), 'LSB': (-bw, -300)}.get(t['mode'], (-bw // 2, bw // 2)); ok = False
        try:
            r = self.run([sys.executable, k['recorder'], '-s', t['host'], '-p', str(t.get('port', 8073)), '-f', str(t['freqKhz']), '-m', t['mode'].lower().replace('fm', 'nbfm'), '-L', str(lo), '-H', str(hi), '--tlimit', str(sec), '--filename', name, '-q'], cwd=d, timeout=sec + 45, capture_output=True); ok = r.returncode == 0 and any(d.glob(name + '*.wav'))
        except (subprocess.TimeoutExpired, OSError):
            pass
        for key, base in (('host:' + t['host'], KIWI_COOL), ('task:' + t['id'], max(15, int(t.get('intervalMinutes') or 60)) * 60)):
            f = 0 if ok else (self.db.c.execute('SELECT fail FROM kiwi WHERE k=?', (key,)).fetchone() or (0,))[0] + 1
            self.db.c.execute('INSERT OR REPLACE INTO kiwi VALUES(?,?,?,?)', (key, now, f, now + min(86400, base * 2 ** min(f, 6)) + random.uniform(0, 60)))
        self.db.c.commit(); return sum(do_wav(p, self.cfg, self.db, self.asr, 'kiwisdr-scheduled', t['host']) for p in d.glob(name + '*.wav')) if ok else 0


def cycle(cfg, db, asr, size):
    n = 0; root = pathlib.Path(cfg['inbox']); root.mkdir(parents=True, exist_ok=True)
    for p in sorted(root.rglob('*')):
        if not p.is_file() or p.name.startswith('.'):
            continue
        try:
            if p.suffix.lower() == '.wav':
                s = p.stat(); k = (s.st_size, s.st_mtime)
                if size.get(p) == ('done', k):
                    continue
                if time.time() - s.st_mtime < 3 or size.get(p) not in (None, k) and size.get(p)[0] != 'done':   # 録音中は待つ
                    size[p] = k; continue
                n += do_wav(p, cfg, db, asr); size[p] = ('done', k)
            elif p.suffix.lower() in ('.csv', '.json', '.jsonl', '.txt', '.log'):
                n += do_text(p, cfg, db)
        except Exception as e:
            print('読めないファイル', p.name, repr(e)[:160], flush=True)
    db.c.commit(); return n


def main():
    a = argparse.ArgumentParser(); a.add_argument('--config', default=str(pathlib.Path(__file__).with_name('config.yaml'))); a.add_argument('--once', action='store_true'); a.add_argument('--no-asr', action='store_true'); a.add_argument('--sanitize-public', metavar='FILE'); a = a.parse_args()
    cfg = load_config(a.config); pathlib.Path(cfg['data']).mkdir(parents=True, exist_ok=True); db = DB(pathlib.Path(cfg['data'], 'rf.db'))
    if a.sanitize_public:
        print('公開向けに書いた件数', export(cfg, db, a.sanitize_public)); return
    if a.no_asr:
        cfg['whisper']['enabled'] = False
    asr, size = Asr(cfg['whisper']), {}; kiwi = Kiwi(cfg, db); kiwi.asr = asr; first = True
    print('見張るフォルダ', cfg['inbox'], '（止めるときは Ctrl+C）', flush=True)
    try:
        while True:
            n = cycle(cfg, db, asr, size) + kiwi.once()
            if n or first:
                print(dt.datetime.now().strftime('%H:%M:%S'), '新しい記録', n, '合計', export(cfg, db), flush=True); first = False
            if a.once:
                return
            time.sleep(cfg['poll_seconds'])
    except KeyboardInterrupt:
        db.c.commit()


if __name__ == '__main__':
    main()
