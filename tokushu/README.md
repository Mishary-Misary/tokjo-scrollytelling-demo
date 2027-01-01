# 特集演出の見本：制憲権を巡る時間

報道サイトの長編特集のような日付・時刻の見せ方を、CSS だけで Wikidot に載せるための見本。本文は設定検討中の資料をもとにした仮の文章で、台詞、文書、時刻の一部、媒体名は確定した設定ではない。

**参考にした記事の画面は確認していない。** 演出は、長編特集によくある型から組んだもの。年表見出しと会談録の形は、[日経の特集](https://vdata.nikkei.com/newsgraphics/nixon-visited-china-50-years/)の本文テキストから分かる構成を参考にした（見た目と動きは未確認）。「発災から○時間経過」の出し方は、同じく[関東大震災の特集](https://vdata.nikkei.com/newsgraphics/kanto-earthquake-46hour/)の本文テキストを参考にした。

## ファイル

| ファイル | 内容 |
| --- | --- |
| `wikidot.txt` | 本体。全文をコピーして練習ページに貼る |
| `index.html` | 手元や GitHub Pages で見るための簡易プレビュー |
| `boards.py` | 固定の日付板の時刻と年月日の表。`wikidot.txt` の CSS を書き換える |
| `preview.py` | `wikidot.txt` から `index.html` を作る（`python3 -I preview.py`） |

## 入っている演出

| 演出 | しくみ |
| --- | --- |
| 日付の扉。数字が回って日付になる | `sticky`＋縦に並べた 0〜9 を `translate` |
| 章の中で日付・時刻・経過時間を同じ場所に固定し、変わる桁だけ回す | `sticky`＋`timeline-scope`＋`transition` |
| 年表の年と月も、同じ場所で桁が回る | 同上 |
| 表紙の縦書き題字が上から現れる | `writing-mode`＋`clip-path` |
| 音声記録の波形が伸び、発言が順に浮かぶ | `animation-timeline: view()` |
| 開示の押印、黒塗りが外れる | 同上 |
| 顔（仮の丸）と名前を添えた会談録 | `grid` |
| 方面別の撤退を示す横棒が時刻順に伸びる | `view-timeline` |
| 題字の伏せ字「■■時間」が末尾で「62時間」になる | 文章の仕掛け |
| 上端の進行バー | `animation-timeline: scroll()` |

## 書き換え方

- **時刻・年月日を直す**：`boards.py` の表を直して `python3 -I boards.py`、続けて `python3 -I preview.py`。本文側の `sk-time`・`sk-el`・`sk-ymh`（動かない環境用の表示）も合わせる。
- **区画を足す**：本文に `sk-ev sk-kN sk-skN`（年表は `sk-era sk-yaN`）の区画を足し、`boards.py` の表に同じ印の行を足す。
- **回る向き**：数字は時間の向きに回る（先へは 0→9 の順、戻ると逆）。
- **日付の扉の数字**：`[[span class="sk-r sk-n17"]]7[[/span]]`。`sk-n` の後は「10＋表示する数字」。新しい数字には CSS に `.sk-nN{--sk-n:N}` を足す。
- **幅いっぱいをやめる**：先頭の `[[module CSS]]` を消す。この指定はサイドバーを左端に引っ込める（左端に触れると出る）。

## 動かない環境

スクロール連動（`timeline-scope` を含む）に対応しないブラウザでは、固定の板は出ず、区画ごとの日付と時刻が順に並ぶ。「動きを減らす」設定では、桁が回らずに切り替わる。

## 確認したこと・していないこと

- 確認：Chromium の模擬表示（幅 390／1366px、320px は横はみ出しのみ）。Sigma-9 の CSS を当てた状態も含む。
- 未確認：本物の Wikidot（`timeline-scope` や CSS 内の `\A` が通るか）、Safari、Firefox、実機。
