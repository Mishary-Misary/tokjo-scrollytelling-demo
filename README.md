# tokjo-scrollytelling-demo

SCP「1998年」カノンの二次創作「東京事変」を題材にした、スクローリーテリングのデモ。外部ライブラリを使わない HTML・CSS・JavaScript だけで作っている。

公開ページ：<https://mishary-misary.github.io/tokjo-scrollytelling-demo/>

## 見られるもの

| 場所 | しくみ |
| --- | --- |
| 地図で追う | 地図を固定し、24章の本文の位置に合わせて範囲・点・融解域・件数を切り替える（JavaScript）。「前の章」「次の章」でも移動できる |
| 件数が増える | `@property` と `animation-timeline: view()` |
| 線が伸びる | `scale` をスクロールに連動 |
| コマ送り | `view-timeline` と `steps()` |
| 前後の比較 | `clip-path`。ボタンとスライダーで操作 |
| 黒塗りが外れる | スクロールで開示 |
| [tokushu/](tokushu/) | 報道特集風の日付・時刻演出。CSS だけで、Wikidot に貼る形（`tokushu/wikidot.txt`） |

スクロール連動の CSS に対応しないブラウザと「動きを減らす」設定では、完成した状態を表示する。

## 手元で開く

`index.html` をブラウザで開く。サーバーで確かめる場合は `python3 -m http.server`。

## 構成

| パス | 内容 |
| --- | --- |
| `index.html` | 生成物。直すときは `tools/template.html` |
| `assets/tokens.css` | 色・余白・文字などのトークン |
| `assets/style.css`、`assets/app.js` | 見た目と動き |
| `data/map.js` | 地図と章の状態（生成物） |
| `tools/build.py` | [AD1998-Tokjo](https://github.com/Mishary-Misary/AD1998-Tokjo) の公開データから上の生成物を作る |
| `tests/verify.py` | 表示と操作の自動確認 |
| `docs/design-compliance.md` | 統合UIデザイン仕様との対応と、未確認の点 |

```
python3 -I tools/build.py ../AD1998-Tokjo
python3 -I tests/verify.py --axe path/to/axe.min.js
```

## 注意

- 点の数と位置、一部の時刻は**模式値・仮案**。設定の確定値として引用しない。
- 公開するには、Settings → Pages で `main` / `/ (root)` を選ぶ。止めるときは同じ画面で公開を解除する。

## ライセンス・出典

本文は [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/deed.ja)。原典と地図データの出典はページ末尾と `LICENSE` を参照。
