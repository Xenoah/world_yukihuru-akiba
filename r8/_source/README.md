# 雪降る秋葉原　電気街口から ｜ GitHub Pages 版 r8

AIとつくった冬の夜を、八つの街角から散策できます。街には創作を含みます。

## 開き方

ZIPを展開し、`r8` フォルダが見える場所で次のコマンドを実行します。Windows で Python ランチャーを使う場合は先頭の `python3` を `py` に置き換えます。

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

[入口を開く](http://127.0.0.1:8000/r8/)。サムネイルを選び「3Dで散策する」を押します。音は右上のボタンから。PC は WASD、ドラッグ、Space、スマホは左のスティックと景色のドラッグです。ブラウザでの3D表示には WebGL 2 と DecompressionStream が必要です。ファイルの直接起動ではモジュールとデータを取得できません。

## 配信する場合

- 配置候補はプロジェクトサイト配下の `/world_yukihuru-akiba/r8/`。静的ファイルのみで動きます。入口、街区図、散策画面のリンクはすべて相対パスです。例として `?view=5` は東のビル街、`walk/?corner=8` は路地の食堂から散策を始めます。
- 作成時の既存配信元は main のルートです。この候補のブランチ名は `pages-preview-r8`。専用ブランチへの保存だけでは公開されません。配信元を切り替えず、公開の許可があるときに **r8/ だけ** を既存の配信元に追加すると、旧版のルートを残せます。公開前に同名のサブパスが未使用か再確認してください。
- `_source/` は保守用で実行時には不要です。Jekyll が除外しても動作します。JS は通常の JavaScript、`.dat` はそのまま取得できるバイナリとして配信してください。データ内部の gzip は JS が展開するため、その gzip に対する HTTP Content-Encoding ヘッダーは不要です。公開後はサブパスの末尾に / を付け、ページ再読込、動画、地図、3D、消音を確認します。
- 別の静的サーバーでも動作します。撤去時は今回追加した r8/ のみを対象にします。Unity、VRChat、既存ページの設定変更は不要です。

## 素材・権利表記

[制作元 r8](https://github.com/Xenoah/world_yukihuru-akiba/tree/c427ba21f28d46b77abde3bc6479f0bc75e7c32e/vrchat/snow-r6) のブラウザ版を再構成。r7、r8 の静止画と散策映像は同プロジェクトの実描画です。外装、架空の広告、人物、音声合成、プログラム、サイト制作に AI を使用。実店舗の写真や現地動画は配布していません。

- 2026年12月16日に取得した道路・歩道・線路を抽出し、形状・経路・街区図に加工。© OpenStreetMap contributors　https://www.openstreetmap.org/copyright　[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 。[派生データと手順](../sources/osm.zip)。
- 同日に取得した東京都・国土交通省都市局「[3D都市モデル（Project PLATEAU）千代田区（2025年度）](https://www.geospatial.jp/ckan/dataset/plateau-13101-chiyoda-ku-2025)」の建築物から外形、高さ、屋根を抽出・座標変換・簡略化し、外装と内装を追加。[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 。[建物データと手順](../sources/plateau.zip)。
- 画像や映像を使用する場合も上記の帰属・変更表示とデータ案内を残してください。[Three.js 0.180.0](../sources/three.txt) と[図案に使用した書体の許諾](../sources/font.txt)を同梱。フォント本体は含みません。[素材別の利用条件](https://github.com/Xenoah/world_yukihuru-akiba/blob/c427ba21f28d46b77abde3bc6479f0bc75e7c32e/vrchat/snow-r6/LICENSE.md)を参照してください。

## 再生成

動作する配信物はこのディレクトリの一つ上に全て含まれています。再生成には、[元の手順](https://github.com/Xenoah/world_yukihuru-akiba/blob/c427ba21f28d46b77abde3bc6479f0bc75e7c32e/vrchat/snow-r6/docs/R8.md)で作った r8 作業コピーが必要です。以下は `r8/_source` からの実行例です。

```sh
python3 pack.py --src /path/to/snow-r6 --out /path/to/build/walk --report /path/to/build/packed-report.json
python3 checkpack.py /path/to/build/walk /path/to/build/packed-report.json
python3 media.py --world /path/to/snow-r6 --delivery /path/to/rendered --out /path/to/build/media
```

- pack は Python 3.10 以上、NumPy、Pillow（WebP対応）、FFmpeg を使用。art/ の出力、Unity 用テクスチャと WAV を読み込みます。チェック用の復号前後のハッシュは packed-report.json にあります。唯一の縮小テクスチャはタッチ端末用の -s.webp です。PC 版の画素、音声PCM、地形の頂点列は可逆です。
- media は ImageMagick と FFmpeg、ffprobe が必要です。元の街区図 Akihabara-r8-Map.png と動画 Akihabara-r8-Walk.mp4 を rendered/ に配置します。photos/full/ の comparison.json と撮影結果がない地点は元の compare8.py で撮影します。元の図と動画の中間制作物は配信用ZIPには含めていません。
- 3Dの通常起動はPC約25MB、タッチ端末約13.4MBのデータに加えて描画コードが必要です。音を入れると約14MBを追加で取得します。再生時のメモリやGPU負荷とは異なります。

## 検証

Chromium 156、Linux、Mesa のソフトウェア描画を使用。公開予定と同じプロジェクトサブパスに置き、PC とタッチの両方で確認しました。実端末、Safari、GitHub Pages 本番での速度は未測定です。

- 入口のファイル合計は PC 1440×945 で741,232バイト、タッチ390×844（DPR 2）で409,522バイト。重複リクエストとHTTPヘッダーは除外。動画・3D・音声の先読みなし。
- 8地点の選択と再読込、r7/r8比較、街区図の全体・拡大・原寸、無音動画10.5秒、3Dへの移動と戻りを確認。街区ファイル失敗からの再試行、音声失敗からの復帰、WebGL非対応、動画再生失敗時の案内も確認。
- 街路306.37m、ジャンク通りの周回566.12m、駅構内82.35m（52段、ホーム高8.28m）と17店の往復を配布データと衝突関数で検査。ゲーム内の数値です。実操作ではキーと2点タッチ、ジャンプ、列車の進入・停止・発車、店別の音と消音を確認。
- Playwright、Pillow と /usr/bin/chromium を使用。ローカルサーバーをポート8581で起動し、配信ルート直下の world_yukihuru-akiba/r8/ に配置して次を実行します。別の配信先は testsite.py に URL、testwalk 系に SITE（walk/まで）を環境変数で渡せます。

```sh
python3 testsite.py
python3 testwalk.py fast desktop mobile
python3 testwalkextra.py
python3 checkpack.py ../walk packed-report.json
```
