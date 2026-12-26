import json, math, pathlib, struct, tempfile, time, types, wave
import normalize as nz, rf_pipeline as rf


def cfg(d):
    return dict(inbox=str(d / 'in'), data=str(d / 'data'), output=str(d / 'data/rf_events.json'), station_name='試験', timezone_of_files='UTC', keep_days=9999, max_events=100, whisper=dict(enabled=False), vad=dict(frame_ms=30, over_floor_db=9, min_seconds=.6, join_gap_seconds=1, max_seconds=120), kiwi=dict(enabled=True, recorder='k.py', schedule='s.json'), _base=d)


def tone(p, parts, r=8000):
    with wave.open(str(p), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(r); i = 0; b = b''
        for sec, a in parts:
            for _ in range(int(sec * r)):
                b += struct.pack('<h', int(a * math.sin(i * .5) + ((i * 7919) % 41 - 20))); i += 1
        w.writeframes(b)


def test_normalize():
    s = nz.structure('1', 'this is Juliet Alfa One Bravo Charlie Delta near Ishigaki', 7090, 'LSB', .5)
    assert 'JA1BCD' in s['detectedCallsigns'] and s['rawText'].startswith('this is Juliet') and s['detectedLocations'] == ['石垣島'] and s['coords'] and s['eventCategory'] == 'アマチュア'
    s = nz.structure('2', 'All Nippon 123 contact Naha, then Ishigaki', 125000, 'AM', .9); assert 'ANA123' in s['detectedCallsigns'] and s['coords'] is None and s['eventCategory'] == '航空管制'
    s = nz.structure('3', 'MAYDAY drill \ufffd\ufffd', 156800, 'FM', .2); assert s['notableFlag']['value'] and '訓練' in s['notableFlag']['reason'] and '[?]' in s['normalizedText'] and s['confidence'] == '低'
    assert nz.blocked(11175) and nz.blocked(243000) and not nz.blocked(121500)


def test_files():
    d = pathlib.Path(tempfile.mkdtemp()); c = cfg(d); (d / 'in').mkdir(); (d / 'data').mkdir(); db = rf.DB(d / 'data/x.db'); asr = rf.Asr(c['whisper']); size = {}
    f = d / 'in/20261226_113000_7090kHz_USB.txt'; f.write_text('[2026-12-26 11:30:05Z] CQ JA1ABC\n途中', 'utf-8'); assert rf.cycle(c, db, asr, size) == 1
    with open(f, 'a', encoding='utf-8') as h: h.write('の行\n')
    assert rf.cycle(c, db, asr, size) == 1 and rf.cycle(c, db, asr, size) == 0
    (d / 'in/a.csv').write_text('time,freq_khz,mode,snr,text\n2026-12-26T12:00:00Z,14074,FT8,-12,CQ JA1ABC PM95\n', 'utf-8'); assert rf.cycle(c, db, asr, size) == 1
    w = d / 'in/20261226_120000_156.8MHz_FM.wav'; tone(w, [(2, 0), (1.5, 9000), (3, 0), (1, 9000), (1, 0)]); import os; os.utime(w, (time.time() - 60,) * 2); assert rf.cycle(c, db, asr, size) == 2; assert rf.cycle(c, rf.DB(d / 'data/x.db'), asr, {}) == 0
    rf.export(c, db); j = json.loads((d / 'data/rf_events.json').read_text('utf-8')); assert len(j['events']) == 5; e = [x for x in j['events'] if x['freqKhz'] == 156800]; assert {x['timestampUtc'][11:19] for x in e} == {'12:00:01', '12:00:06'} and e[0]['snrDb'] > 9; assert not list((d / 'data').glob('*.tmp'))
    rf.export(c, db, d / 'pub.json'); p = (d / 'pub.json').read_text('utf-8'); assert 'JA1ABC' not in p and '.wav' not in p and '試験' not in p


def test_kiwi_guard():
    d = pathlib.Path(tempfile.mkdtemp()); c = cfg(d); (d / 'data').mkdir(); T = [dict(id='a', enabled=True, target='kiwisdr', host='h1', freqKhz=8828, mode='USB', maxSeconds=999, intervalMinutes=1), dict(id='b', enabled=True, target='kiwisdr', host='h1', freqKhz=6679, mode='USB'), dict(id='m', enabled=True, target='kiwisdr', host='h2', freqKhz=11175, mode='USB')]; (d / 's.json').write_text(json.dumps(dict(tasks=T))); db = rf.DB(d / 'x.db'); calls = []
    k = rf.Kiwi(c, db, lambda a, **o: (calls.append(a), types.SimpleNamespace(returncode=1))[1]); k.asr = rf.Asr(c['whisper']); t = 1_800_000_000
    k.once(t); assert calls[0][calls[0].index('--tlimit') + 1] == '180'; k.once(t + 60); k.once(t + 14 * 60); assert len(calls) == 1; k.once(t + 32 * 60); assert len(calls) == 2; assert all('11175' not in x for x in calls)


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_'): f(); print('OK', n)
