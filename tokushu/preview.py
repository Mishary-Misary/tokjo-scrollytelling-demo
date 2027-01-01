#!/usr/bin/env python3
"""wikidot.txt から index.html（簡易プレビュー）を作る。本物の Wikidot の変換ではない。

使い方: python3 -I preview.py [--sigma9 sigma9.css]
対応する記法は module CSS、div、span、@@ @@、段落と改行だけ。
"""
import argparse, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent
TAG = re.compile(r'\[\[(/?)(div|span)([^\]]*)\]\]')


def inline(s):
    s = s.replace('@@ @@', '&nbsp;')
    return TAG.sub(lambda m: f'<{m[1]}{m[2]}{m[3]}>', s)


def convert(text):
    css = re.findall(r'\[\[module CSS\]\](.*?)\[\[/module\]\]', text, re.S)
    body = re.sub(r'\[\[module CSS\]\].*?\[\[/module\]\]', '', text, flags=re.S)
    out, para = [], []

    def flush():
        if para:
            out.append('<p>' + '<br />\n'.join(para) + '</p>')
            para.clear()

    for line in body.splitlines():
        line = line.strip()
        block = re.fullmatch(r'\[\[(/?)div([^\]]*)\]\]', line)
        if block:
            flush()
            out.append(f'<{block[1]}div{block[2]}>')
        elif line:
            para.append(inline(line))
        else:
            flush()
    flush()
    return css, '\n'.join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sigma9', help='Sigma-9 の CSS（衝突の確認用）')
    ap.add_argument('--out', default=str(HERE / 'index.html'))
    a = ap.parse_args()
    css, body = convert((HERE / 'wikidot.txt').read_text(encoding='utf-8'))
    base = '<style>body{margin:0;background:#0d0d0f}</style>'
    if a.sigma9:
        base = '<style>' + pathlib.Path(a.sigma9).read_text(encoding='utf-8') + '</style>'
        body = ('<div id="container-wrap"><div id="container"><div id="content-wrap">'
                '<div id="side-bar"><div class="side-block">サイドバー（模擬）</div></div>'
                f'<div id="main-content"><div id="page-title">制憲権を巡る時間（見本）</div><div id="page-content">{body}</div></div>'
                '</div></div></div>')
    else:
        body = f'<div id="page-content">{body}</div>'
    styles = ''.join(f'<style>{c}</style>\n' for c in css)
    pathlib.Path(a.out).write_text(
        '<!doctype html><html lang="ja"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="robots" content="noindex">'
        f'<title>特集演出の見本：制憲権を巡る時間</title>\n{base}\n{styles}</head><body>\n{body}\n</body></html>\n',
        encoding='utf-8')


if __name__ == '__main__':
    main()
