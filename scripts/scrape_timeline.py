#!/usr/bin/env python3
"""公開情報を巡回して data/timeline_events.json を更新する（標準ライブラリだけで動く）
  python scripts/scrape_timeline.py               更新する
  python scripts/scrape_timeline.py --dry-run     書かずに、見つけた新着だけを表示
  python scripts/scrape_timeline.py --self-test   通信せずに、読み取りを試す
記事の本文は写さず、題名・日付・船や機体の名前・場所だけを使う。自衛隊、海上保安庁、米軍の船や機体の位置は載せない（訓練などの公表は題名だけで、場所を付けない）"""
import argparse, datetime as dt, hashlib, html, json, os, pathlib, re, sys, tempfile, time, urllib.parse as up, urllib.request as ur, xml.etree.ElementTree as X
R = pathlib.Path(__file__).resolve().parent
JST = dt.timezone(dt.timedelta(hours=9))
UA = 'globe-room-timeline/1.0 (+https://github.com/uraken410-boop/globe-room)'
# 地名の辞書（代表の場所）。長い名前を先に見る
GEO = {'与那国島－西表島間': (24.42, 123.38), '与那国島と西表島の間': (24.42, 123.38), '沖縄本島－宮古島間': (25.4, 126.5), '沖縄本島と宮古島の間': (25.4, 126.5), '奄美大島－横当島間': (28.7, 129.1), '与那国島－台湾間': (24.4, 122.4), '宮古海峡': (25.4, 126.5), '大隅海峡': (30.95, 130.7), '対馬海峡': (34.4, 129.6), '津軽海峡': (41.4, 140.4), '宗谷海峡': (45.75, 141.95), '台湾海峡': (24.6, 119.4), 'バシー海峡': (21.4, 121.2), '大隅半島東方沖': (31.2, 131.4), '日向灘': (32.0, 132.0), '奄美大島近海': (28.6, 129.6), '沖縄本島近海': (26.4, 128.0), '宮古島近海': (24.9, 125.4), '石垣島近海': (24.3, 124.2), '西表島付近': (24.3, 123.8), '与那国島近海': (24.4, 122.9), '魚釣島': (25.74, 123.47), '南小島': (25.72, 123.55), '久場島': (25.93, 123.68), '大正島': (25.93, 124.56), '尖閣': (25.75, 123.5), '与那国島': (24.455, 122.99), '西表島': (24.33, 123.8), '石垣島': (24.43, 124.2), '宮古島': (24.8, 125.3), '沖縄本島': (26.5, 127.95), '久米島': (26.35, 126.78), '奄美大島': (28.3, 129.4), '種子島': (30.6, 130.98), '屋久島': (30.34, 130.5), 'トカラ列島': (29.5, 129.7), '硫黄島南岸沖': (24.74, 141.29), '硫黄島沖': (24.78, 141.32), '硫黄島': (24.78, 141.32), '西之島': (27.25, 140.87), '福徳岡ノ場': (24.28, 141.48), '南方諸島': (27, 141), '桜島': (31.593, 130.657), '諏訪之瀬島': (29.64, 129.71), '口永良部島': (30.44, 130.22), '薩摩硫黄島': (30.793, 130.305), '南シナ海': (16, 114.5), '東シナ海': (29, 125.5), '日本海': (39, 134.5)}
# 主な艦級の読み。発表は片仮名なので、そのまま拾って正式な書き方をそろえる
CLASS = {'レンハイ': 'レンハイ級駆逐艦', 'ルーヤンⅢ': 'ルーヤンⅢ級駆逐艦', 'ルーヤンⅡ': 'ルーヤンⅡ級駆逐艦', 'ジャンカイⅡ': 'ジャンカイⅡ級フリゲート', 'ジャンカイⅢ': 'ジャンカイⅢ級フリゲート', 'フユ': 'フユ級高速戦闘支援艦', 'フチ': 'フチ級補給艦', 'ドンディアオ': 'ドンディアオ級情報収集艦', 'ユージャオ': 'ユージャオ級揚陸艦', 'ユーシェン': 'ユーシェン級強襲揚陸艦', 'ウダロイⅢ': 'ウダロイⅢ級駆逐艦', 'ウダロイⅠ': 'ウダロイⅠ級駆逐艦', 'ステレグシチー': 'ステレグシチー級フリゲート', 'スラバ': 'スラバ級巡洋艦', 'ヴィシニャ': 'ヴィシニャ級情報収集艦', 'キロ': 'キロ級潜水艦', 'アリゲーター': 'アリゲーター級揚陸艦', 'バクラザン': 'バクラザン級救難曳船', 'ネデリン': 'ネデリン級観測支援艦', 'グリシャ': 'グリシャ級フリゲート'}
CARRIER = ('遼寧', '山東', '福建')
WRONG = {'evt-20261227-miyako-13dbfa6d'}   # 「約○キロ」をキロ級潜水艦と読み違えて書いた行（2026-12-27に修正）
AIR = re.compile(r'(?<![A-Za-z0-9])(?:Y-\d{1,2}|J-\d{1,2}|H-\d{1,2}|KJ-\d+|Su-\d+|Tu-\d+|IL-\d+|A-50|BZK-\d+|TB-\d+|WZ-\d+|GJ-\d+|MiG-\d+|Z-\d+)(?![0-9])', re.I)
NFK = lambda s: __import__('unicodedata').normalize('NFKC', s)
_last = {}


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def get(url, tries=2):
    """同じサイトへは1.5秒以上あける。10秒で打ち切る"""
    h = up.urlsplit(url).netloc
    for i in range(tries):
        w = _last.get(h, 0) + 1.5 - time.time()
        if w > 0:
            time.sleep(w)
        try:
            with ur.urlopen(ur.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'ja'}), timeout=10) as r:
                return r.read(8_000_000)
        except Exception:
            if i == tries - 1:
                raise
        finally:
            _last[h] = time.time()


def text(s):
    s = re.sub(r'<(script|style)[\s\S]*?</\1>', ' ', re.sub(r'<!\[CDATA\[|\]\]>', '', s or ''), flags=re.I)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def geocode(t):
    for k in sorted(GEO, key=len, reverse=True):
        if k in t.replace('ー', '－') or k in t:
            return k, dict(lat=GEO[k][0], lon=GEO[k][1], precision='area-center')
    return '', None


def cls(n, k, strict):
    """艦級の名前。記事では「○○級」「○○型」と書いてあるものだけを拾う（「約50キロ」の距離をキロ級と読み違えないため）"""
    k = re.escape(NFK(k)); return re.search(k + '[I0-9]*(?:級|型)' if strict else r'(?<![0-9.約数])' + k, n)


def entities(t, strict=False):
    n = NFK(t); o = ['海警' + m for m in re.findall(r'海警\s*[「『]?\s*(\d{4,5})', n)]
    o += [m[0].upper() + m[1:] if m[:2].lower() in ('su', 'tu', 'il', 'mi') else m.upper() for m in AIR.findall(n)]
    o += [f'空母「{c}」' for c in CARRIER if c in t]
    o += [v for k, v in CLASS.items() if cls(n, k, strict)]
    if 'ルーヤンIII級駆逐艦' in ''.join(map(NFK, o)):
        o = [x for x in o if NFK(x) != 'ルーヤンII級駆逐艦']
    if re.search('推定中国無人機|UAV', t):
        o.append('推定中国無人機')
    return list(dict.fromkeys(o))


def eid(src, date, title, url):
    return f'evt-{date.replace("-", "")}-{src}-' + hashlib.sha256((url or date + title).encode()).hexdigest()[:8]


def make(src, title, date, url, time_=None, cat='security', sev=1, summary='', area='', coords=None, ent=None):
    """時刻が発表にないときは timePrecision を day にし、時刻を作らない"""
    return dict(id=eid(src['id'], date, title, url), timestamp=time_ or f'{date}T00:00:00+09:00', timePrecision='minute' if time_ else 'day', category=cat, severity=sev, title=title[:90], summary=summary[:200], entities=(ent or [])[:12], area=area, coords=coords, sourceName=src['name'], sourceUrl=url, sourceType=src['sourceType'])


def mod_press(src, raw):
    s = raw.decode('utf-8-sig', 'replace'); o = []
    for m in re.finditer(r'<a[^>]+href="([^"]+/p(20\d{6})_\d+\.pdf)"[^>]*>([\s\S]*?)</a>', s):
        t = text(m[3]); d = m[2]
        try:
            date = dt.date(int(d[:4]), int(d[4:6]), int(d[6:])).isoformat()   # ひな形の行（01月00日など）はここで落ちる
        except ValueError:
            continue
        t = re.sub(r'^20\d\d年\d+月\d+日\s*公表\s*', '', t); url = up.urljoin(src['url'], m[1])
        if re.search('災害派遣|急患輸送|海賊対処|緊急発進|しらせ|人事|セミナー|情報収集に従事', t):
            continue
        who = '中国' if re.search('中国', t) else 'ロシア' if 'ロシア' in t else '北朝鮮' if '北朝鮮' in t else ''
        if who:
            a, c = geocode(t); e = entities(t); air = '機' in t.split('（')[0].split('(')[0]
            sev = 3 if re.search('空母|領空|弾道|ミサイル', t) or len(e) > 3 else 2
            q = re.search(r'／([^／）)]*(?:進|西進|東進|北上|南下|へ))', t)
            o.append(make(src, re.sub('の動向について', '', t), date, url, None, 'china' if who == '中国' else 'security', sev, f"統合幕僚監部が{who}の{'機体' if air else '艦艇'}の動きを公表。{('、'.join(e) + '。') if e else ''}{(q[1] + '。') if q else ''}", a, c, e))
        elif re.search('訓練|演習', t):
            o.append(make(src, t, date, url, None, 'security', 1, '訓練や演習の公表。くわしくは出典へ。'))
    return o


def jma_quake(src, raw):
    o, seen = [], set(); A = src.get('area') or {}
    for q in json.loads(raw):
        if q.get('eid') in seen or not q.get('cod') or not q.get('anm'):
            continue
        m = re.match(r'([+-]\d+(?:\.\d+)?)([+-]\d+(?:\.\d+)?)([+-]\d+)?', q['cod'])
        try:
            mag = float(q.get('mag') or 0)
        except ValueError:
            mag = 0
        if not m:
            continue
        la, lo, mi = float(m[1]), float(m[2]), str(q.get('maxi') or '0'); it = int(re.sub(r'\D', '', mi) or 0)
        near = A and A['lat'][0] <= la <= A['lat'][1] and A['lon'][0] <= lo <= A['lon'][1]
        if not (it >= src['minIntensity'] or mag >= src['minMagnitude'] or near and (it >= A['minIntensity'] and mag >= A['minMagnitude'])):
            continue
        seen.add(q['eid']); g = mi.replace('-', '弱').replace('+', '強')
        e = make(src, f"{q['anm']}で地震（M{q.get('mag') or '不明'}、最大震度{g or 'なし'}）", q['at'][:10], 'https://www.jma.go.jp/bosai/map.html#contents=earthquake_map', q['at'], 'disaster', 3 if it >= 5 or mag >= 7 else 2 if it >= 4 or mag >= 6 else 1, f"震源の深さ {abs(int(m[3])) // 1000}km。" if m[3] else '', q['anm'], dict(lat=la, lon=lo, precision='epicenter'), [])
        e['id'] = f"evt-{q['at'][:10].replace('-', '')}-quake-{q['eid'][-6:]}"; o.append(e)
    return o


def jma_eqvol(src, raw):
    ns = {'a': 'http://www.w3.org/2005/Atom'}; o = []
    for e in X.fromstring(raw).findall('a:entry', ns):
        t = e.findtext('a:title', '', ns); c = text(e.findtext('a:content', '', ns)); u = e.findtext('a:id', '', ns)
        if not re.search('噴火警報|噴火速報|津波警報|津波注意報|大津波', t + c) or re.search('降灰予報|噴火に関する火山観測報', t):
            continue
        k = dt.datetime.fromisoformat(e.findtext('a:updated', '', ns).replace('Z', '+00:00')).astimezone(JST); a, g = geocode(c)
        o.append(make(src, f'{t}　{c[:60]}'.strip(), k.date().isoformat(), u, k.isoformat(timespec='seconds'), 'disaster', 3 if '津波' in t or '速報' in t or '警報' in t and '予報' not in t else 2, '', a, g))
    return o


def news_event(src, title, body, url, when):
    t = NFK(title + '。' + body); a, g = geocode(title + body); e = entities(title + '。' + body, True); ccg = bool(re.search('海警|中国', t))
    # 海保や自衛隊の船の名前や位置は拾わない。中国側の船と、起きたことだけを短く書く
    act = [n for n, r in (('領海に侵入', r'領海(?:に|へ)(?:侵入|入っ)'), ('接続水域を航行', '接続水域'), ('領海の外へ出た', '領海を出|領海から出'), ('漁船に近づいた', '漁船に(?:近づ|接近)')) if re.search(r, re.sub('領海(?:に|へ)(?:侵入|入ら)し?ない', '', t))][:2]; days = re.search(r'(\d+)日(?:間)?連続', t); m = re.search(r'(\d+)隻', NFK(title)); area = '尖閣諸島周辺' if '尖閣' in title + body else a
    s = ('、'.join(e) + ('など' if m and int(m[1]) > len(e) else '') + 'を確認。' if e else '') + ('、'.join(act) + '。' if act else '') + (f'{days[1]}日連続。' if days else '')
    return make(src, title, when.date().isoformat(), url, when.isoformat(timespec='seconds'), 'china' if ccg else 'security', 3 if '領海に侵入' in act else 2 if ccg else 1, s, area, dict(lat=25.75, lon=123.5, precision='area-center') if area.startswith('尖閣') else g, e)


def rss(src, raw):
    o = []
    for i in X.fromstring(raw).iter('item'):
        t = text(i.findtext('title')); u = (i.findtext('link') or '').strip(); b = text(i.findtext('{http://purl.org/rss/1.0/modules/content/}encoded') or i.findtext('description'))
        if not re.search(src['match'], t) or not u.startswith('https://'):
            continue
        try:
            w = __import__('email.utils', fromlist=['x']).parsedate_to_datetime(i.findtext('pubDate')).astimezone(JST)
        except Exception:
            continue
        o.append(news_event(src, t, b, u, w))
    return o


def page(src, raw):
    s = raw.decode('utf8', 'replace'); o = []
    for m in re.finditer(r'<a[^>]+href="([^"#]+)"[^>]*>([\s\S]*?)</a>', s):
        t = text(m[2]); u = up.urljoin(src['url'], m[1])
        if len(t) < 8 or not re.search(src['match'], t) or not u.startswith('https://') or up.urlsplit(u).netloc != up.urlsplit(src['url']).netloc:
            continue
        near = NFK(text(re.split('</a>', s[max(0, m.start() - 160):m.start()], flags=re.I)[-1])[-40:] + ' ' + t); d = re.findall(r'(20\d\d)[年/.\-](\d{1,2})[月/.\-](\d{1,2})', near) or [(str(2018 + int(a)), b, c) for a, b, c in re.findall(r'令和(\d+)年(\d{1,2})月(\d{1,2})', near)] or [('20' + a, b, c) for a, b, c in re.findall(r'(?<![\d/])(\d\d)/(\d{1,2})/(\d{1,2})(?![\d/])', near)]
        if not d:
            continue   # 日付が分からないものは載せない
        try:
            date = dt.date(*map(int, d[-1])).isoformat()
        except ValueError:
            continue
        a, g = geocode(t); o.append(make(src, t, date, u, None, 'disaster' if re.search('火山|噴火|軽石|変色', t) else 'security', 2 if re.search('噴火|方針|警報', t) else 1, '', a, g))
    return o


KIND = dict(mod_press=mod_press, jma_quake=jma_quake, jma_eqvol=jma_eqvol, rss=rss, html=page)
okurl = lambda u: isinstance(u, str) and re.match(r'https?://', u)


def valid(e):
    try:
        dt.datetime.fromisoformat(e['timestamp']); c = e.get('coords')
        return e['id'] and e['title'] and okurl(e['sourceUrl']) and e['category'] in ('security', 'china', 'ship', 'gps', 'disaster', 'news', 'radio') and e['severity'] in (1, 2, 3) and (c is None or -90 <= c['lat'] <= 90 and -180 <= c['lon'] <= 180)
    except (KeyError, TypeError, ValueError):
        return False


def keys(e):
    t = re.sub(r'[\s　（）()・、,]', '', NFK(e['title'])); u = e['sourceUrl']
    return {e['id'], e['timestamp'][:10] + t} | ({u} if re.search(r'\.pdf$|/article/\d+|/\d{4,}/?$|\.xml$', u) else set())


def merge(old, new, cap=500):
    """URL・題名と日付で二重を弾く。別の社が同じ日に同じ船を書いた記事は、also に束ねる"""
    L, K = [e for e in old if valid(e)], set(); add, more = [], 0
    for e in L:
        K |= keys(e)
    for e in new:
        if not valid(e) or keys(e) & K:
            continue
        p = next((x for x in L + add if x['timestamp'][:10] == e['timestamp'][:10] and x['category'] == e['category'] and x['sourceName'] != e['sourceName'] and len({n for n in x['entities'] if n.startswith('海警')} & set(e['entities'])) >= 2), None)
        if p:
            if not any(a['url'] == e['sourceUrl'] for a in p.setdefault('also', [])):
                p['also'].append(dict(name=e['sourceName'], url=e['sourceUrl'])); more += 1
            K |= keys(e); continue
        K |= keys(e); add.append(e)
    n = len(add) + more; A = add + L; A.sort(key=lambda e: dt.datetime.fromisoformat(e['timestamp']), reverse=True); return A[:cap], A[cap:], n


def repair(L):
    """前に読み違えて書いた艦級の名前を、記事から作った行からだけ外す。直した件数を返す"""
    n = 0; V = set(CLASS.values())
    for e in L:
        if e.get('sourceType') != 'verified-news':
            continue
        t = NFK(e['title']); bad = [x for x in e.get('entities', []) if x in V and not cls(t, next(k for k, v in CLASS.items() if v == x), True)]
        if bad and e['id'] in WRONG:
            e['entities'] = [x for x in e['entities'] if x not in bad]; n += 1
            for b in bad:
                e['summary'] = e['summary'].replace('、' + b, '').replace(b + '、', '').replace(b + 'を確認。', '')
    return n


def write(p, o):
    p.parent.mkdir(parents=True, exist_ok=True); fd, t = tempfile.mkstemp(dir=p.parent, suffix='.tmp')
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1); f.write('\n')
    os.chmod(t, 0o644); os.replace(t, p)


def self_test():
    S = dict(id='t', name='試験', sourceType='official-release', url='https://x.jp/js/press/index.html', match='尖閣', minIntensity=3, minMagnitude=5, area=dict(lat=[22, 34.5], lon=[121, 134], minIntensity=1, minMagnitude=4))
    m = mod_press(S, '<a href="/js/pdf/2027/p20270100_01.pdf">2027年01月00日 公表 タイトル！！</a><a href="/js/pdf/2026/p20261221_03.pdf"><p>2026年12月21日 公表 中国海軍艦艇の動向について（空母「遼寧」ほか３隻／沖縄本島－宮古島間北西進）</p></a><a href="/js/pdf/2026/p20261221_01.pdf">2026年12月21日 公表 日米共同訓練の実施について</a><a href="/js/pdf/2026/p20261221_09.pdf">2026年12月21日 公表 急患輸送実績について</a>'.encode())
    assert len(m) == 2 and m[0]['entities'] == ['空母「遼寧」'] and m[0]['severity'] == 3 and m[0]['coords']['lat'] == 25.4 and m[0]['timePrecision'] == 'day' and m[1]['coords'] is None
    q = jma_quake(S, json.dumps([dict(eid='20261226105400', at='2026-12-26T10:54:00+09:00', anm='大隅半島東方沖', cod='+31.3+131.6-20000/', mag='4.2', maxi='2'), dict(eid='20261226164428', at='2026-12-26T16:44:00+09:00', anm='新潟県下越地方', cod='+37.8+139.3-10000/', mag='2.3', maxi='1')]).encode()); assert len(q) == 1 and q[0]['coords']['lon'] == 131.6
    w = dt.datetime(2026, 12, 26, 20, 21, tzinfo=JST); n = news_event(S, '尖閣周辺に中国船３隻　63日連続航行', '接続水域で「海警２５０１」「海警２３０４」が航行。海保の巡視船が領海に侵入しないよう警告。', 'https://a.jp/article/1', w); assert n['entities'] == ['海警2501', '海警2304'] and '領海に侵入' not in n['summary'] and '63日連続' in n['summary'] and '巡視船' not in n['summary'] and n['severity'] == 2
    k1 = news_event(S, '尖閣周辺に中国船４隻', '「海警２５０１」が魚釣島の北約５０キロ、「海警２３０１」が数キロの海域を航行。時速２０キロ。', 'https://a.jp/article/2', w); assert k1['entities'] == ['海警2501', '海警2301'] and 'キロ級' not in k1['summary']
    assert 'キロ級潜水艦' in news_event(S, 'ロシアのキロ級潜水艦', '対馬海峡', 'https://a.jp/article/3', w)['entities'] and 'キロ級潜水艦' in entities('ロシア海軍艦艇（キロ、バクラザン／宗谷海峡西進）')
    g = page(dict(S, url='https://x.jp/k/', match='火山'), '<h3>26/12/17&nbsp;\n<a href="post-1.html">硫黄島南岸沖の火山活動について（第2報）</a></h3><p>発表日</p><h3><a href="post-2.html">日付のない火山のお知らせ</a></h3>'.encode()); assert len(g) == 1 and g[0]['timestamp'][:10] == '2026-12-17' and g[0]['area'] == '硫黄島南岸沖' and g[0]['category'] == 'disaster'
    n2 = dict(n, id='z', sourceName='別の社', sourceUrl='https://b.jp/99999/', title='別の題')
    L, _, k = merge([], [n, n2, dict(n)])
    assert len(L) == 1 and L[0]['also'][0]['url'] == 'https://b.jp/99999/'
    assert merge(L, [n, n2])[2] == 0
    assert merge([], [dict(n, also=[]), n2, dict(n, id='y', title='あ', timestamp='2026-12-20T00:00:00+09:00', sourceUrl='https://a.jp/article/7')])[2] == 3
    assert not valid(dict(n, sourceUrl='javascript:alert(1)'))
    assert len(merge([], [dict(n, id=str(i), title=str(i), sourceUrl=f'https://a.jp/article/{i}', entities=[]) for i in range(9)], 5)[0]) == 5
    print('OK 読み取り、重複の整理、検査')


def main():
    a = argparse.ArgumentParser(); a.add_argument('--config', default=str(R / 'timeline_sources.json')); a.add_argument('--out', default=str(R.parent / 'data/timeline_events.json')); a.add_argument('--dry-run', action='store_true'); a.add_argument('--self-test', action='store_true'); a = a.parse_args()
    if a.self_test:
        return self_test()
    C = json.loads(pathlib.Path(a.config).read_text('utf-8')); out = pathlib.Path(a.out); D = json.loads(out.read_text('utf-8')) if out.exists() else {}; old = D.get('events', []); fixed = repair(old); new, ok = [], 0; now = dt.datetime.now(JST)
    for s in C['sources']:
        if not s.get('enabled', True):
            continue
        try:
            L = KIND[s['type']](s, get(s['url'])); L = [e for e in L if dt.timedelta(minutes=-15) <= now - dt.datetime.fromisoformat(e['timestamp']) <= dt.timedelta(days=C['maxAgeDays'])]; new += L; ok += 1; log(f"{s['name']}（{s['id']}）：{len(L)}件")
        except Exception as x:
            log(f"{s['name']}（{s['id']}）：読めないので飛ばす {type(x).__name__} {str(x)[:100]}")
    if not ok:
        log('すべて読めなかったので、前のまま残す'); sys.exit(1)
    L, trimmed, n = merge(old, new, C['maxEvents']); log(f'新着 {n}件、合計 {len(L)}件' + (f'、前の誤りを直した {fixed}件' if fixed else ''))
    if a.dry_run:
        k = {e['id'] for e in old}; [print(e['timestamp'][:16], e['category'], e['title'], e['area'], e['entities']) for e in L if e['id'] not in k]; return
    if n or fixed:
        write(out, dict(schemaVersion='1.0', generatedAt=now.isoformat(timespec='seconds'), events=L))
        if trimmed:
            p = out.with_name('timeline_archive.json'); z = json.loads(p.read_text('utf-8')) if p.exists() else dict(events=[]); write(p, dict(schemaVersion='1.0', events=(trimmed + z['events'])[:5000]))


if __name__ == '__main__':
    main()
