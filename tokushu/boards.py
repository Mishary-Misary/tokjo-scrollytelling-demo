#!/usr/bin/env python3
"""固定の日付板の CSS を作り、wikidot.txt の BOARDS:BEGIN〜END を書き換える。

使い方: 下の表を直して python3 -I boards.py（そのあと python3 -I preview.py）
数字は常に時間の向きに回る。先へ進むときは 0→9 の順、戻るときはその逆。
そのため CSS の値は表示する数字ではなく、帯の上の通算の位置になる。
"""
import pathlib, re

# 章ごとの時刻：板の名前: (出発の時刻, 出発の経過時間, [(区画の印, 時刻, 経過時間), ...])
TIMES = {
    'b17': ('09:00', 0, [('sk1', '09:17', 0), ('sk2', '09:36', 0), ('sk3', '13:10', 3), ('sk4', '20:00', 10), ('sk5', '23:05', 13)]),
    'b18': ('00:00', 14, [('sk6', '10:00', 24)]),
    'b19': ('00:00', 38, [('sk7', '11:00', 49), ('sk8', '23:30', 62)]),
}
# 年表：板の名前: [(区画の印, 年, 月, 日), ...]。月日がないところは None
YEARS = {
    'bya': [('ya1', 1868, 11, 23), ('ya2', 1945, None, None), ('ya3', 1998, None, None), ('ya4', 2001, 11, None), ('ya5', 2017, 12, None)],
    'byb': [('yb1', 2017, 12, None), ('yb2', 2018, 1, None), ('yb3', 2019, None, None)],
}


def time_digits(hm, elapsed):
    h, m = hm.split(':')
    return dict(ht=int(h[0]), ho=int(h[1]), mh=int(m[0]), ml=int(m[1]), et=elapsed // 10, eo=elapsed % 10), \
        dict(etv=int(elapsed >= 10))


def year_digits(y, m, d):
    digits = {f'y{i + 1}': int(c) for i, c in enumerate(str(y))}
    digits.update(m1=m // 10 if m else None, m2=m % 10 if m else None,
                  da=d // 10 if d else None, db=d % 10 if d else None)
    flags = dict(mv=int(bool(m)), dv=int(bool(d)), m1v=int(bool(m and m >= 10)), dav=int(bool(d and d >= 10)))
    return digits, flags


def positions(base, steps):
    """表示する数字の列を、戻らない通算の位置に直す。"""
    digits, flags = base
    cur = {k: v or 0 for k, v in digits.items()}
    pos = dict(cur)
    start = {**pos, **flags}
    out = []
    for name, (digits, flags) in steps:
        for k, v in digits.items():
            if v is not None:
                pos[k] += (v - cur[k]) % 10
                cur[k] = v
        out.append((name, {**pos, **flags}))
    return start, out


def decl(d):
    return '; '.join(f'--sk-{k}:{v}' for k, v in d.items())


def build():
    boards = {b: positions(time_digits(hm, e), [(n, time_digits(t, x)) for n, t, x in steps])
              for b, (hm, e, steps) in TIMES.items()}
    boards.update({b: positions(year_digits(*rows[0][1:]), [(n, year_digits(*r)) for n, *r in rows])
                   for b, rows in YEARS.items()})
    names = [n for _, steps in boards.values() for n, _ in steps]
    top = max(v for _, steps in boards.values() for _, d in steps for v in d.values())
    strip = '\\A '.join(str(i % 10) for i in range((top // 10 + 1) * 10))
    css = [f'.sk-d:after{{content:"{strip}"}}',
           '@supports (animation-timeline:view()) and (timeline-scope:--a){',
           '  .sk-chap, .sk-hist{timeline-scope:' + ', '.join('--' + n for n in names) + '}',
           '  ' + ' '.join(f'.sk-{n}{{view-timeline:--{n} block}}' for n in names)]
    for board, (start, steps) in boards.items():
        css.append(f'  .sk-{board}{{{decl(start)};\n    animation:'
                   + ', '.join(f'sk-to-{n} 1ms linear forwards' for n, _ in steps)
                   + ';\n    animation-timeline:' + ', '.join('--' + n for n, _ in steps)
                   + '; animation-range:cover 62vh cover 63vh}')
        css += [f'  @keyframes sk-to-{n}{{from,to{{{decl(d)}}}}}' for n, d in steps]
    css.append('}')
    return '\n'.join(css)


def main():
    path = pathlib.Path(__file__).resolve().parent / 'wikidot.txt'
    text = path.read_text(encoding='utf-8')
    block = '/* BOARDS:BEGIN（boards.py が書く。手で直さない） */\n' + build() + '\n/* BOARDS:END */'
    text, n = re.subn(r'/\* BOARDS:BEGIN.*?/\* BOARDS:END \*/', lambda m: block, text, flags=re.S)
    assert n == 1, 'BOARDS:BEGIN〜END が見つからない'
    path.write_text(text, encoding='utf-8')


if __name__ == '__main__':
    main()
