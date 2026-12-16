# 周回路の検査記録

loop-path.csv（制作一式の `loop-path.csv`） は、ブラウザの自動散策で通過した座標を、衝突判定ごとに記録したデータです。loop-report.json（制作一式の `loop-report.json`） の経路部分と合わせて ODbL 1.0 のもとで提供します。

© OpenStreetMap contributors  
https://www.openstreetmap.org/copyright  
[Open Data Commons Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/)

道路の元データ、取得日時、平面座標の定義、抽出・加工手順は [地理資料](../../geo/osm/README.md) にあります。[追加区間](../../geo/osm/extension.json) の `loop` から街の制作時に `art/city.json` の `junk` 経路を作り、[通常起動の操作試験](../verify-loop.py) で歩行ログを採取します。他の地理データベースとは別に管理しています。

CSV の列は順に、出発後の累積距離、区間の番号、東向きと北向きの座標、作中の足元の高さです。単位はメートル。最初の行は出発地点です。小数点以下の桁数はゲーム内計算の再検査用で、現地の測量精度を示しません。時刻や利用者情報は収録しません。
