"""受信した文の整理。原文 rawText は必ず残し、推定で直した文は normalizedText に分ける。分からない所は [?] のまま、推測で埋めない"""
import re
PHON = dict(alpha='A', alfa='A', bravo='B', charlie='C', delta='D', echo='E', foxtrot='F', golf='G', hotel='H', india='I', juliet='J', juliett='J', kilo='K', lima='L', mike='M', november='N', oscar='O', papa='P', quebec='Q', romeo='R', sierra='S', tango='T', uniform='U', victor='V', whiskey='W', whisky='W', xray='X', yankee='Y', zulu='Z')
NUM = dict(zero='0', one='1', wun='1', two='2', three='3', tree='3', four='4', fower='4', five='5', fife='5', six='6', seven='7', eight='8', nine='9', niner='9')
AIR = {'ALL NIPPON': 'ANA', 'JAPAN AIR': 'JAL', 'JAPANAIR': 'JAL', 'KOREANAIR': 'KAL', 'KOREAN AIR': 'KAL', 'ASIANA': 'AAR', 'CATHAY': 'CPA', 'DYNASTY': 'CAL', 'EVA': 'EVA', 'UNITED': 'UAL', 'DELTA': 'DAL', 'SINGAPORE': 'SIA', 'SPEEDBIRD': 'BAW', 'LUFTHANSA': 'DLH', 'QANTAS': 'QFA', 'AIR CHINA': 'CCA', 'CHINA EASTERN': 'CES', 'CHINA SOUTHERN': 'CSN'}
PLACES = [('与那国島', 24.455, 122.99, 'yonaguni'), ('石垣島', 24.43, 124.2, 'ishigaki'), ('宮古島', 24.8, 125.3, 'miyako'), ('那覇', 26.2, 127.68, 'naha'), ('沖縄本島', 26.5, 127.95, 'okinawa'), ('奄美大島', 28.3, 129.4, 'amami'), ('種子島', 30.6, 130.98, 'tanegashima'), ('対馬', 34.4, 129.33, 'tsushima'), ('宮古海峡', 25.4, 126.2, 'miyako strait'), ('大隅海峡', 30.95, 130.7, 'osumi strait'), ('台湾海峡', 24.6, 119.4, 'taiwan strait'), ('バシー海峡', 21.4, 121.2, 'bashi channel'), ('高雄', 22.6, 120.25, 'kaohsiung'), ('基隆', 25.15, 121.75, 'keelung'), ('東京', 35.55, 139.78, 'tokyo'), ('横浜', 35.44, 139.65, 'yokohama'), ('神戸', 34.68, 135.2, 'kobe'), ('福岡', 33.6, 130.4, 'fukuoka'), ('香港', 22.3, 114.2, 'hong kong'), ('台北', 25.05, 121.55, 'taipei')]
KEY = re.compile(r'MAYDAY|PAN[- ]?PAN|SECURIT[EÉ]|EMERGENCY|遭難|緊急|救助', re.I)
CALL = re.compile(r'\b(?:J[A-S]\d[A-Z]{1,3}|7[J-N]\d[A-Z]{1,3}|8[J-N]\d[A-Z]{1,4}|[AKNW][A-Z]?\d[A-Z]{1,3}|B[A-Z]\d[A-Z]{1,3}|(?:HL|DS|VR|DU|VK|ZL|UA|RA|G|F|DL)\d[A-Z]{1,4})\b')
FLT = re.compile(r'\b(?:' + '|'.join(sorted(set(AIR.values()))) + r')\s?\d{1,4}[A-Z]?\b')
# 軍の通信に使われる帯や周波数は、取り込まない（kHz）
MILFIX = (4724, 6739, 8992, 11175, 13200, 15016)


def blocked(khz):
    return khz is not None and (225000 <= khz <= 399950 or any(abs(khz - f) < 2 for f in MILFIX))


def category(khz, mode):
    m = (mode or '').upper()
    if m == 'FAX':
        return '気象FAX'
    if m in ('FT8', 'FSK', 'HFDL', 'AIS', 'ADS-B', 'ALE'):
        return 'デジタルデータ'
    if khz is None:
        return '不明'
    if 118000 <= khz <= 137000:
        return '航空管制'
    if 156000 <= khz <= 162050 or abs(khz - 2182) < 2 or abs(khz - 8291) < 2:
        return '海上交通'
    ham = [(1800, 1912), (3500, 3805), (7000, 7200), (10100, 10150), (14000, 14350), (18068, 18168), (21000, 21450), (24890, 24990), (28000, 29700), (50000, 54000), (144000, 146000), (430000, 440000)]
    if any(a <= khz <= b for a, b in ham):
        return 'アマチュア'
    if any(abs(khz - f) < 3 for f in (2863, 3455, 5628, 6655, 6679, 8828, 8951, 10048, 11384, 13282, 13339, 17904)):
        return '航空管制'
    return '不明'


def normalize(raw, prob=None):
    """→ (normalizedText, 直した所の一覧)。確信が持てない語は [?] を付けて残す"""
    t = re.sub(r'\s+', ' ', str(raw or '')).strip()
    notes = []
    t2 = re.sub(r'(?:\ufffd|[□■◆]){1,}|\.{4,}|_{3,}', '[?]', t)
    if t2 != t:
        notes.append('文字化けを [?] にした')
    out, buf, src = [], [], []

    def flush():
        if len(buf) >= 2:
            out.append(''.join(buf)); notes.append(f"{' '.join(src)} → {''.join(buf)}")
        else:
            out.extend(src)
        buf.clear(); src.clear()
    for w in t2.split(' '):
        k = re.sub(r"[^a-z\-]", '', w.lower()).replace('-', '')
        c = PHON.get(k) or NUM.get(k) or (w if re.fullmatch(r'\d', w) else None)
        if c:
            buf.append(c); src.append(w)
            if w[-1:] in ',.':
                flush()
        else:
            flush(); out.append(w)
    flush()
    s = ' '.join(out)
    u = re.sub(r'\b([A-Z]{1,2}) ?(\d) ?([A-Z]) ?([A-Z]) ?([A-Z])\b', lambda m: ''.join(m.groups()), s)
    if u != s:
        notes.append('分かれたコールサインをつないだ')
    for a, b in AIR.items():
        v = re.sub(rf'\b{a}\s+(\d{{1,4}}[A-Z]?)\b', rf'{b}\1', u, flags=re.I)
        if v != u:
            notes.append(f'{a} → {b}'); u = v
    if prob is not None and prob < 0.35 and '[?]' not in u:
        u += ' [?]'; notes.append('聞き取りの確かさが低い')
    return u, notes


def structure(eid, raw, khz=None, mode='', prob=None):
    norm, notes = normalize(raw, prob)
    up = norm.upper()
    calls = list(dict.fromkeys([m.group(0) for m in CALL.finditer(up)] + [m.group(0).replace(' ', '') for m in FLT.finditer(up)]))[:12]
    locs = [p for p in PLACES if p[0] in norm or re.search(rf'\b{p[3]}\b', norm, re.I)]
    locs = [p for p in locs if not any(q is not p and p[3] in q[3] for q in locs)]
    keys = list(dict.fromkeys(k.upper() for k in KEY.findall(norm)))
    drill = re.search(r'訓練|演習|テスト|\b(?:test|drill|exercise)\b', norm, re.I)
    conf = '低' if prob is not None and prob < 0.35 or norm.count('[?]') > 2 else '高' if prob is not None and prob > 0.75 and not notes else '中'
    return dict(id=eid, freqKhz=khz, mode=mode or None, rawText=raw, normalizedText=norm, corrections=notes, confidence=conf, detectedCallsigns=calls, detectedLocations=[p[0] for p in locs],
                coords=dict(lat=locs[0][1], lon=locs[0][2], precision='place-name') if len(locs) == 1 else None, eventCategory=category(khz, mode),
                notableFlag=dict(value=bool(keys), reason=('重要語：' + '、'.join(keys) + ('（訓練の可能性）' if drill else '')) if keys else ''), keywords=keys)
