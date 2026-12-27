"""いまの事実を1つにまとめる：out/facts.json（プログラム用）と out/facts.txt（そのまま読む用）
  python scripts/facts.py facts.json      build.py が、ほかのデータができた後に動かす
  python scripts/facts.py --self-test     通信せずに試す
決まり：公表ずみの情報だけ。文ごとに日付、種類（発表・報道・計測・集計）、出典を付ける。推測、危険度、予測は書かない。
読めないものは「0」にせず unknown に入れる。自衛隊、米軍、海上保安庁の動きと場所は入れない"""
import datetime as dt, json, os, re, sys, unicodedata
JST = dt.timezone(dt.timedelta(hours=9))
OWN = re.compile('自衛隊|海自|空自|陸自|護衛艦|米軍|米海軍|米空母|在日米|巡視船「|統合訓練|共同訓練|合同訓練|演習')
url = lambda u: u if isinstance(u, str) and re.match(r'https?://', u) else ''


def when(s):
    d = dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
    return d if d.tzinfo else d.replace(tzinfo=JST)


def cross(D, today):
    """尖閣の隻数を、日ごとに出どころ別で並べる（新しい順、7日分まで）。同じ日かどうかは「○日連続」の数で合わせる"""
    N = lambda t: unicodedata.normalize('NFKC', str(t or '')); S = D['senkaku']; Q = {}; R = []
    for y in S['y']:   # 記事の日付が、計算した日より前のものは、日がずれているおそれがあるので使わない
        if y.get('n') and y.get('k') and y['w'][:10] >= y['d'] and 0 <= (today - dt.date.fromisoformat(y['d'])).days <= 7 and (y['d'] not in Q or y['w'] > Q[y['d']]['w']):
            Q[y['d']] = y
    H = {f'{m}-{r[0]:02d}': r[1] for m, v in S['h'].items() for r in v}
    T = [(e, N(e.get('title')) + '。' + N(e.get('summary'))) for e in (D.get('timeline_events') or {}).get('events', []) if '尖閣' in e.get('area', '')]
    for d in sorted(Q, reverse=True):
        y = Q[d]; W = [dict(source='八重山日報', value=y['n'], url=url(y['u']))]; left = []; gone = 0
        for e, t in T:
            k = re.search(r'(\d+)日連続', t)
            if not k or int(k[1]) != y['k']:
                continue
            nm = re.sub(r'（.*', '', e.get('sourceName') or ''); n = re.search(r'(?:中国船|海警船|海警局の船|公船)\s*(\d+)\s*隻', N(e['title']))
            if n and nm and nm not in {w['source'] for w in W}:
                W.append(dict(source=nm, value=int(n[1]), url=url(e['sourceUrl'])))
            o = re.findall(r'「海警(\d+)」は\s*(\d{1,2}):(\d\d)ごろ接続水域を出域', t); c = re.search(r'(\d+)隻が出域', t)
            if o:
                left.append(dict(text='、'.join(f'海警{a}が{int(h)}:{m}ごろ接続水域を出た' for a, h, m in o), source=nm, url=url(e['sourceUrl']))); gone = max(gone, len(o))
            elif c:
                left.append(dict(text=f'{c[1]}隻が接続水域を出た', source=nm, url=url(e['sourceUrl']))); gone = max(gone, int(c[1]))
        if d in H:
            W.append(dict(source='海上保安庁の表', value=H[d], url=url(S['url'])))
        v = [w['value'] for w in W]; df = max(v) - min(v)
        R.append(dict(date=d, run=y['k'], sources=W, left=left, result='出どころが1つだけ' if len(W) < 2 else '一致' if not df else '数が違う。船が出る前と後を数えた違いとみられる（推測）' if df == gone else '数が違う。理由は分からない'))
    return R


def build(D, now):
    """D はファイル名→中身。戻り値は facts.json の中身"""
    F, U, C, SK = [], [], [], []
    today = now.date()
    days = lambda s: (today - dt.date.fromisoformat(str(s)[:10])).days

    def add(topic, text, asof, kind, src, u):
        F.append(dict(topic=topic, text=text, asof=asof, kind=kind, source=src, url=url(u), daysOld=max(0, days(asof))))

    def part(name, fn):
        try:
            fn()
        except Exception as e:   # 1つ読めなくても、残りは出す
            U.append(dict(name=name, why=f'読めない（{type(e).__name__}）'))

    def senkaku():
        Y = [x for x in D['senkaku']['y'] if x.get('n')]; y = max(Y, key=lambda x: (x['d'], x['w']))
        add('尖閣', f"海警の船{y['n']}隻を確認" + (f"、{y['k']}日連続" if y.get('k') else '') + (f"（{'、'.join('海警' + s for s in y['s'])}）" if y.get('s') else ''), y['d'], '報道', '八重山日報（第11管区海上保安本部の発表）', y['u'])
        if days(y['d']) > 1:
            U.append(dict(name='尖閣の隻数', why=f"{y['d']}より後の発表をまだ読めていない"))
        S = D['senkaku']; L = [(f'{m}-{r[0]:02d}', r[1], r[2] if len(r) > 2 else 0) for m, v in S['h'].items() for r in v]
        t = max((x for x in L if x[2]), default=None)
        if t:
            add('尖閣', f'公式の表での最後の領海侵入：{t[2]}隻（表は{S["asof"]}まで）', t[0], '発表', '海上保安庁', S['url'])
        SK.extend(cross(D, today))
        z = next((x for x in SK if x['date'] == y['d']), None)
        if z:
            C.append(dict(name=f"尖閣の海警の隻数（{z['date']}）", sources=z['sources'], result=z['result'], left=z['left']))

    def around():
        n = 0
        for e in D['live']['events']:
            if days(e['date']) <= 7 and e['who'] in ('中国', 'ロシア', '北朝鮮', '台湾') and not OWN.search(e['text']):
                add('周辺国', f"{e['who']}：{e['text']}", e['date'], '発表' if re.search('幕僚|防衛省|国防部', e['src']) else '報道', e['src'], e['url']); n += 1
        if not n:
            add('周辺国', '7日以内の新しい発表は、集めた中にない', today.isoformat(), '集計', 'このアプリの集計', '')

    def taiwan():
        r = max(D['pla']['tw'], key=lambda x: x[0]); add('台湾', f'中国の軍機{r[1]}機（うち中間線越えなど{r[2]}機）、軍艦{r[3]}隻、公船{r[4]}隻', r[0], '発表', '台湾国防部', r[5])
        m = max(D['more']['taiwan']['rows'], key=lambda x: x[0])
        if m[0] == r[0]:
            C.append(dict(name=f'台湾周辺の軍機と軍艦（{r[0]}）', sources=[dict(source='台湾国防部', value=[r[1], r[3]], url=url(r[5])), dict(source='国立中山大学の集計（元は同じ発表）', value=[m[1], m[3]], url=url(D['more']['taiwan']['url']))], result='写し違いなし' if [r[1], r[3]] == [m[1], m[3]] else '数が違う'))

    def unusual():
        for x in D['diff']['list']:
            if x.get('l') and x.get('v') is not None and days(x['d']) <= 2:
                add('いつもとの差', f"{x['n']} {x['v']}{x['u']}（過去{x['c']}日の平均{x['a']}、最大{x['m']}）", x['d'], '集計', 'このアプリの集計', x.get('url'))

    def disaster():
        L = D['live']; Q = [q for q in L['quakes']['list'] if (now - when(q['time'])).total_seconds() <= 86400]
        q = max(Q, key=lambda q: (int(re.sub(r'\D', '', str(q['maxi'])) or 0), q['mag'] or 0), default=None)
        add('災害', f"24時間の日本の地震（震源と震度の発表）{len(Q)}件" + (f"。最大は{q['place']} M{q['mag']} 震度{q['maxi'].replace('-', '弱').replace('+', '強')}" if q else ''), (q or dict(time=now.isoformat()))['time'], '計測', '気象庁', L['quakes']['url'])
        n = L['typhoon']['count']; add('災害', f'台風 {n}個' if n else '台風は発生していない', L['updated'], '発表', '気象庁', L['typhoon']['url'])
        V = [v for v in L['volcano']['list'] if v['level'] >= 3]
        add('災害', '火山レベル3以上：' + ('、'.join(f"{v['name']}（{v['level']}）" for v in V) or 'なし'), L['updated'], '発表', '気象庁', L['volcano'].get('url') or 'https://www.jma.go.jp/bosai/map.html#contents=volcano')
        W = [q for q in D['world']['quakes'] if q['mag'] >= 6 and (now - when(q['time'])).total_seconds() <= 86400]
        for q in W:
            add('災害', f"世界の地震 M{q['mag']} {q['place']}", q['time'], '計測', '米国地質調査所', q['url'])

    def gps():
        G = D['gnss']
        add('GPS', f"強く乱れた場所 {len(G['st'])}か所：" + '、'.join(s['near'] or s['n'] for s in G['st'][:5]) + ('など' if len(G['st']) > 5 else ''), G['std'], '集計', 'adsb.lol（航空機の信号から推定）', 'https://adsb.lol')

    def cyber():
        for d, t, u in D['cyber']['jpcert']['list']:
            if days(d) <= 3 and '注意喚起' in t:
                add('サイバー', t.strip(), d, '発表', 'JPCERT/CC', u)

    def sea():
        for w in D['theater']['nw']:
            if w['e'] >= today.isoformat():
                add('海の警報', f"{w['s']}：射撃などの警報（{w['by']}、{w['w']}）", w['d'], '報道', '中国の海事局の発表を伝える記事', w['u'])

    def news():
        seen = 0
        for x in D['news']['jp']['list']:
            if '防衛・安保' in x['g'] and (now - when(x['d'])).total_seconds() <= 86400 and not OWN.search(x['t']) and seen < 12:
                add('見出し', x['t'], x['d'], '報道', x['s'], x['u']); seen += 1

    def brief():
        b = D['brief']
        if days(b['date']) > 1:
            U.append(dict(name='朝のまとめ', why=f"{b['date']}の版のまま"))
        add('朝のまとめ', b['title'], b['time'], '集計', 'このアプリの要約（出典は brief.json）', '')
    for n, f in (('尖閣', senkaku), ('周辺国', around), ('台湾', taiwan), ('いつもとの差', unusual), ('災害', disaster), ('GPS', gps), ('海の警報', sea), ('サイバー', cyber), ('朝のまとめ', brief), ('見出し', news)):
        part(n, f)
    S = []
    for x in (D.get('collector_status') or {}).get('list', []):
        if x['state'] == 'off':
            continue
        m = round((now.timestamp() * 1000 - x['lastOk']) / 6e4) if x.get('lastOk') else None
        S.append(dict(id=x['id'], label=x['label'], state=x['state'], minutesOld=m, count=x.get('count')))
        if x['state'] != 'ok':
            U.append(dict(name=x['label'], why='無料の鍵の登録待ち' if x['state'] == 'nokey' else x.get('msg') or ('取得に失敗。前の結果を使っている' if x.get('lastOk') else 'まだ一度も取れていない')))
    if not S:
        U.append(dict(name='取り込みの状態', why='読めない'))
    return dict(v=1, generated=now.isoformat(timespec='seconds'), rules='公表ずみの情報だけ。事実と出典のみで、推測、危険度、予測は含まない。ここに無いことは「起きていない」という意味ではない', facts=F, cross=C, senkaku=SK, unknown=U, freshness=S)


def text(o):
    L = ['地球情報管制室：いまの事実', f"作成 {o['generated']}（日本時間）", o['rules'], '']
    T = None
    for f in o['facts']:
        if f['topic'] != T:
            T = f['topic']; L += ['', f'■ {T}']
        L.append(f"- [{f['asof'][:16].replace('T', ' ')}・{f['kind']}] {f['text']} ｜{f['source']} {f['url']}".rstrip())
    L += ['', '■ 別の出どころとの突き合わせ'] + [f"- {c['name']}：{c['result']} ｜" + ' / '.join(f"{s['source']}={s['value']}" for s in c['sources']) + ''.join(f" / {x['source']}「{x['text']}」" for x in c.get('left', [])) for c in o['cross']]
    L += ['', '■ 分からないこと、読めなかったもの'] + ([f"- {u['name']}：{u['why']}" for u in o['unknown']] or ['- なし'])
    ok = [s for s in o['freshness'] if s['state'] == 'ok']
    L += ['', f"■ 取り込み：{len(ok)}/{len(o['freshness'])} が正常"] + [f"- {s['label']} {s['minutesOld']}分前" for s in sorted(ok, key=lambda s: -(s['minutesOld'] or 0))[:5]]
    return '\n'.join(L) + '\n'


def self_test():
    now = dt.datetime(2026, 12, 27, 14, 0, tzinfo=JST)
    D = dict(senkaku=dict(asof='2026-12-24', url='https://k.jp/', h={'2026-12': [[8, 4, 2], [24, 4]]}, y=[dict(u='https://y.jp/1', w='2026-12-26T20:00:00+09:00', t='', n=3, k=63, s=['2501'], d='2026-12-26')]),
             timeline_events=dict(events=[dict(area='尖閣諸島周辺', sourceName='宮古新報', sourceUrl='https://m.jp/1', title='中国船４隻　６３日連続　１隻が出域', summary=''), dict(area='尖閣諸島周辺', sourceName='別', sourceUrl='https://b.jp/1', title='中国船４隻　６２日連続', summary='')]),
             live=dict(updated=now.isoformat(), events=[dict(date='2026-12-26', who='中国', text='軍艦が通過', src='統合幕僚監部', url='javascript:alert(1)'), dict(date='2026-12-26', who='日本', text='護衛艦が出港', src='x', url='https://a.jp'), dict(date='2026-12-26', who='中国', text='米空母を監視', src='x', url='https://a.jp')],
                       quakes=dict(url='https://j.jp', list=[]), typhoon=dict(count=0, url='https://j.jp'), volcano=dict(list=[dict(name='桜島', level=3)])), world=dict(quakes=[]),
             collector_status=dict(list=[dict(id='a', label='あ', state='ok', lastOk=now.timestamp() * 1000 - 3e5, count=0), dict(id='b', label='い', state='error', lastOk=None), dict(id='c', label='う', state='off', lastOk=None)]))
    o = build(D, now); t = text(o); J = json.dumps(o, ensure_ascii=False)
    assert 'javascript:' not in J and '護衛艦' not in J and '米空母' not in J
    c = o['cross'][0]; assert [s['source'] for s in c['sources']] == ['八重山日報', '宮古新報'] and '数えた違いとみられる（推測）' in c['result'] and c['left'][0]['text'] == '1隻が接続水域を出た'
    D['timeline_events']['events'][0]['title'] = '中国船４隻　６３日連続'; assert cross(D, now.date())[0]['result'] == '数が違う。理由は分からない'
    D['senkaku']['y'][0]['w'] = '2026-12-25T23:00:00+09:00'; assert cross(D, now.date()) == []   # 日がずれた記事は使わない
    assert {'台湾', 'GPS'} <= {u['name'] for u in o['unknown']} and '台湾' not in {f['topic'] for f in o['facts']}   # 読めないものを0と書かない
    assert any(u['name'] == 'い' for u in o['unknown']) and [s['minutesOld'] for s in o['freshness']] == [5, None]
    assert '最後の領海侵入：2隻' in t and '海警2501' in t
    print('OK まとめ、突き合わせ、読めないときの扱い')


def main():
    if '--self-test' in sys.argv:
        return self_test()
    out = sys.argv[1] if len(sys.argv) > 1 else 'facts.json'; b = os.path.dirname(os.path.abspath(out)); D = {}
    for f in ('senkaku', 'live', 'pla', 'more', 'diff', 'world', 'gnss', 'cyber', 'theater', 'news', 'brief', 'timeline_events', 'collector_status'):
        for p in (f'{b}/{f}.json', f'{b}/collect/{f}.json'):
            if os.path.exists(p):
                try:
                    D[f] = json.load(open(p, encoding='utf-8')); break
                except ValueError:
                    pass
    o = build(D, dt.datetime.now(JST))
    json.dump(o, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); open(re.sub(r'\.json$', '.txt', out), 'w', encoding='utf-8').write(text(o))
    print(len(o['facts']), '件、分からないこと', len(o['unknown']), '件')


if __name__ == '__main__':
    main()
