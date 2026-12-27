"""画面の点検を1回で行う。直した後と、プルリクエストの前に動かす（要 playwright）
  python3 tools/check.py                 公開中のデータを読み、手元の site/index.html を点検
  python3 tools/check.py --live          公開ページそのものを点検
  python3 tools/check.py --shot 保存先    画面の写真も残す
見るもの：エラー、横はみ出し、文字切れ、ボタンの重なり（幅375・390・430）、全部のボタンが動くか、http と https 以外のリンク"""
import argparse, functools, http.server, os, pathlib, threading, urllib.request
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parent.parent
LIVE = 'https://uraken410-boop.github.io/globe-room/'
JS = '''()=>{const o=[],W=innerWidth,V=e=>e.offsetParent;if(document.documentElement.scrollWidth>W)o.push('横はみ出し '+document.documentElement.scrollWidth);
for(const s of ['vw','md','nv','mpo']){const B=[...document.querySelectorAll('#'+s+' button')].filter(V).map(e=>[e,e.getBoundingClientRect()]);B.forEach(([e,r],i)=>{if(r.left<-.5||r.right>W+.5)o.push('画面の外 '+e.textContent);if(e.scrollWidth>e.clientWidth+1)o.push('文字切れ '+e.textContent);const p=i&&B[i-1][1];if(p&&Math.abs(p.top-r.top)<2&&r.left<p.right-.5)o.push('重なり '+e.textContent)})}
for(const a of document.querySelectorAll('a[href]'))if(!/^(https?|blob):$/.test(a.protocol))o.push('リンク '+a.href.slice(0,60));return [...new Set(o)]}'''


class H(http.server.SimpleHTTPRequestHandler):
    """手元の site/ にあれば出し、なければ公開中のものを取り次ぐ。データ（.json）は公開中のものを先に使う"""
    def do_GET(self):
        p = self.path.split('?')[0].lstrip('/'); f = R / 'site' / (p or 'index.html')
        if p.endswith('.json') or not f.is_file():
            try:
                with urllib.request.urlopen(LIVE + p, timeout=20) as r:
                    b = r.read(); self.send_response(200); self.send_header('Content-Type', r.headers.get('Content-Type', '')); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b); return
            except OSError:
                pass
        super().do_GET()

    def log_message(self, *a):
        pass


def main():
    a = argparse.ArgumentParser(); a.add_argument('--live', action='store_true'); a.add_argument('--shot'); a = a.parse_args(); bad = []
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=str(R / 'site'))); threading.Thread(target=s.serve_forever, daemon=True).start()
    U = LIVE if a.live else f'http://localhost:{s.server_port}/'
    if a.shot:
        os.makedirs(a.shot, exist_ok=True)
    with sync_playwright() as p:
        x = os.environ.get('HTTPS_PROXY'); b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'], **(dict(proxy=dict(server=x, bypass='localhost')) if x else {}))
        for w in (375, 390, 430):
            c = b.new_context(viewport=dict(width=w, height=844), timezone_id='Asia/Tokyo', has_touch=True, is_mobile=True, service_workers='block'); g = c.new_page(); n = 0
            g.on('pageerror', lambda e: bad.append(f'{w} エラー {str(e)[:200]}')); g.goto(U, timeout=60000); g.wait_for_timeout(6000)

            def see(name):
                nonlocal n
                n += 1; bad.extend(f'{w} {name}：{m}' for m in g.evaluate(JS))
                if a.shot:
                    g.screenshot(path=f'{a.shot}/{w}-{n:02d}.png')
            see('はじめ')
            tap = lambda sel, t: g.evaluate('([s,t])=>{const b=[...document.querySelectorAll(s)].find(b=>b.firstChild&&b.firstChild.textContent==t);if(!b)throw Error("ボタンがない "+t);b.click()}', [sel, t])
            for q in ('#vwm', '#mdm'):
                g.tap(q); see('もっと ' + q); g.tap(q)
            for t in g.evaluate("[...document.querySelectorAll('#md button:not(#mdm)')].map(b=>b.textContent)"):
                tap('#md button', t); g.wait_for_timeout(250); see('地図 ' + t)
            for t in g.evaluate("[...document.querySelectorAll('#nv button')].map(b=>b.firstChild.textContent).slice(0,-1)"):
                tap('#nv button', t); g.wait_for_timeout(400); see('下段 ' + t)
            if w == 375:   # 「もっと」の中身は1つの幅で全部開く（地図全体を切り替えるものは除く）
                more = "document.querySelector('#nv button:last-child').click()"; g.evaluate(more)
                for t in g.evaluate("[...document.querySelectorAll('#mo .mg button')].map(b=>b.firstChild.textContent)"):
                    if t in ('3D都市', '演習モード', '発信源さがし', '調査モード', 'まとめて再生'):
                        continue
                    g.evaluate(more); tap('#mo .mg button', t); g.wait_for_timeout(400); see('もっと ' + t)
                    if g.evaluate("document.body.classList.contains('rton')"):
                        g.evaluate("document.querySelector('button#rt').click()")
            print(f'幅{w}：{n}画面を確認', flush=True); c.close()
        b.close()
    print('\n'.join(dict.fromkeys(bad)) or '問題なし')
    raise SystemExit(1 if bad else 0)


if __name__ == '__main__':
    main()
