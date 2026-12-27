#!/usr/bin/env python3
"""表示と操作の自動確認。依存: playwright。任意で axe-core。

使い方: python3 -I tests/verify.py [--axe <axe.min.js>] [--shots <出力先>]
"""
import argparse
import functools
import http.server
import socketserver
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--axe")
ap.add_argument("--shots")
args = ap.parse_args()


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{server.server_address[1]}/"
failures = []


def check(ok, label):
    print(("OK  " if ok else "NG  ") + label)
    if not ok:
        failures.append(label)


def shot(page, name):
    if args.shots:
        Path(args.shots).mkdir(parents=True, exist_ok=True)
        page.screenshot(path=f"{args.shots}/{name}.png")


def jump(page, i):
    page.evaluate("i => document.getElementById('ch-' + i).scrollIntoView({block:'start'})", i)
    page.wait_for_timeout(600)


VIEWS = [("320x640", 320, 640, True), ("390x844", 390, 844, True), ("768x1024", 768, 1024, True),
         ("1024x768", 1024, 768, False), ("1440x900", 1440, 900, False), ("844x390", 844, 390, True)]

with sync_playwright() as p:
    browser = p.chromium.launch()
    for scheme in ("light", "dark"):
        for name, w, h, touch in VIEWS:
            ctx = browser.new_context(viewport={"width": w, "height": h}, color_scheme=scheme,
                                      has_touch=touch, is_mobile=touch)
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.goto(URL)
            page.wait_for_selector("#map path")
            tag = f"{name} {scheme}"
            shot(page, f"{name}-{scheme}-top")
            for i in (1, 9, 18, 24):
                jump(page, i)
                pos = page.inner_text("#pos")
                check(pos == f"{i} / 24", f"{tag}: 章{i}で表示が追従する（{pos}）")
                shot(page, f"{name}-{scheme}-ch{i}")
            over = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check(over <= 0, f"{tag}: 横スクロールなし（はみ出し {over}px）")
            if touch:
                small = page.evaluate("""[...document.querySelectorAll('button, .nav a, .basis a, input[type=range]')]
                  .filter(e => e.offsetParent || e.closest('.nav'))
                  .map(e => [e.textContent.trim().slice(0,12) || e.type, e.getBoundingClientRect()])
                  .filter(([, r]) => r.width && (r.width < 47.5 || r.height < 47.5))
                  .map(([t, r]) => `${t} ${Math.round(r.width)}x${Math.round(r.height)}`)""")
                check(not small, f"{tag}: タッチ対象48px以上 {small[:5]}")
            page.evaluate("document.querySelector('#effects').scrollIntoView()")
            page.wait_for_timeout(300)
            shot(page, f"{name}-{scheme}-effects")
            if args.axe:
                page.add_script_tag(path=args.axe)
                result = page.evaluate("axe.run(document, {runOnly: ['wcag2a','wcag2aa','wcag21aa','wcag22aa','best-practice']})")
                bad = [f"{v['id']}({len(v['nodes'])}) {v['nodes'][0]['target']}" for v in result["violations"]]
                check(not bad, f"{tag}: axe 違反なし {bad}")
            check(not errors, f"{tag}: コンソールエラーなし {errors[:3]}")
            ctx.close()

    # 動きを減らす設定：完成形が静止表示される
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
    page = ctx.new_page()
    page.goto(URL)
    page.wait_for_selector("#map path")
    names = page.evaluate("['.countup','.route-line','.redact','.frames'].map(s => getComputedStyle(document.querySelector(s)).animationName)")
    check(set(names) == {"none"}, f"動きを減らす: アニメーションなし {names}")
    page.evaluate("document.querySelector('#effects').scrollIntoView()")
    shot(page, "reduced-effects")
    ctx.close()

    # キーボード
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.goto(URL)
    page.wait_for_selector("#map path")
    page.keyboard.press("Tab")
    check(page.evaluate("document.activeElement.className") == "skip", "最初のTabでスキップリンク")
    page.focus("#next")
    page.wait_for_timeout(500)
    start = int(page.inner_text("#pos").split()[0])
    for _ in range(3):
        page.keyboard.press("Enter")
        page.wait_for_timeout(500)
    check(page.inner_text("#pos") == f"{start + 3} / 24", f"キーボードで章送り（{start} → {page.inner_text('#pos')}）")
    check(f"章 {start + 3}" in page.inner_text("#live"), "章送りを読み上げに通知")
    page.click("#theme")
    page.click("#theme")
    check(page.evaluate("document.documentElement.dataset.theme") == "dark", "テーマを手動で切り替え")
    page.reload()
    check(page.evaluate("document.documentElement.dataset.theme") == "dark", "テーマが再読み込み後も残る")
    ctx.close()

    # 地図データの読み込み失敗と再試行
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    page = ctx.new_page()
    page.route("**/data/map.js", lambda r: r.abort())
    page.goto(URL)
    page.wait_for_selector("#map-error", state="visible")
    jump(page, 5)
    check(page.inner_text("#pos") == "5 / 24", "地図が失敗しても章は追える")
    shot(page, "map-error")
    page.unroute("**/data/map.js")
    page.click("#map-retry")
    page.wait_for_selector("#map path")
    check(page.is_hidden("#map-error"), "再試行で地図が出る")
    ctx.close()

    # 文字200%、JavaScript無効
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.goto(URL)
    page.add_style_tag(content="html{font-size:200%}")
    page.wait_for_timeout(500)
    over = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check(over <= 0, f"文字200%: 横スクロールなし（{over}px）")
    jump(page, 9)
    shot(page, "text200")
    ctx.close()
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, java_script_enabled=False)
    page = ctx.new_page()
    page.goto(URL)
    check(page.locator(".step h3").count() == 24 and page.locator(".step h3").first.is_visible(), "JavaScriptなしで本文が読める")
    shot(page, "nojs")
    ctx.close()
    browser.close()

server.shutdown()
print(f"\n{len(failures)} 件の失敗")
sys.exit(1 if failures else 0)
