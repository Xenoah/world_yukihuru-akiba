# 街区の再生成と編集

制作一式とUnity版には生成済みのアセットがあります。GitHubのソース版では最初に `python -X utf8 tools/rebuild.py --media --no-map` を実行して画像・音源・モデルを作ります。遊ぶだけなら以下の再生成は不要です。手編集を残すときは展開先を複製し、そのコピーで実行してください。プログラムはモデル、ステージファイル、メタデータ、検査結果を出力します。

## オフライン再生成

印刷面を再生成する場合は Inkscape 1.4 が必要です。Python 3.12 の環境に `requirements.txt` を用意し、展開したルートで実行します。標準では同梱の公開地理スナップショットと原画、音を使い、外部サイトやAPIを呼びません。下の例はパッケージのインストール後がオフラインです。

```sh
python -m pip install -r requirements.txt
python -X utf8 tools/rebuild.py --verify-only --no-map
python -X utf8 tools/rebuild.py --no-map --blender blender
```

- Blender 4.3.2 がパス上にない場合は `--blender "実行ファイルのフルパス"` を指定。省略すると Unity 用ファイルと共通モデルまでを処理します。
- `--no-map` で省略されるのは検査用の経路図だけです。街区案内板と地図データは変わりません。
- `--media` を付けると看板・地図板・路面画像・音声を描き直します。[文字環境](PRINT.md) と同じファイルを用意し、必要なら環境変数 `CITY_FONTS` を指定します。画像の照合値はフォントと描画ライブラリの違いに敏感です。新しい意匠を採用する場合は、実際に目視してから検査対象を変更してください。
- 参照先のDLLのメタデータを突き合わせる場合は、SDKを復元した状態で `--sdk Unity/Packages` を付けます。省略時もシーン内GUIDは検査しますが、`sdkReferencesVerifiedWithOfficialAssemblies` は false です。
- 元の地理APIに再度アクセスする必要はありません。[OSM](../geo/osm/README.md) と [PLATEAU](../geo/plateau/README.md) の抽出手順は別々です。取得時点を変える場合は入力ID・屋根・入口や案内板の日付を見直してください。

## 形状とアート

共通モデルは `art/city.json` と `art/city.bin` です。各メッシュの offset は先頭からのバイト数、count は頂点の出現回数。三角形の各頂点はリトルエンディアン32ビット浮動小数点数12個で、XYZ、法線XYZ、左下原点UV、sRGBのRGB、発光係数を格納します。東・北・上の順にメートルで表現し、Blenderの右手系に合わせています。Unityは東X、北Z、上Yにして三角形を反転。印刷・路面テクスチャはsRGB、濡れ具合は路面の独立したアルファ値です。

|場所|編集するファイル|
|---|---|
|構成・路面・高架の基準、視点、出現位置|tools/district.py|
|ジャンク通りと側道・陳列・緑の道標|tools/north_street.py、junk_detail.py、waymark.py|
|地理からの建物立面、開口、陳列|tools/blocks.py、north_facades.py|
|改札・駅構内、売店と喫茶席|tools/concourse.py、paid_hall.py|
|階段・踊り場、ホームと待合、列車|tools/terminal.py、platform_hall.py、rolling.py|
|店内と作業台、高架下の小間と冬木|tools/retail.py、workshop.py、underdeck.py|
|自販機、自転車、街灯、冬服の人物、車、列車|tools/furniture.py、winter.py、motors.py、rolling.py、finish.py|
|印刷物、路面、音楽と音|tools/paint_print.py、paint_guide.py、pavement.py、soundscape.py、terminal_sound.py|
|共通メッシュ、Blender用構成、Unityへの変換|tools/mesh.py、studio.py、unity_build.py と tools/unity/|

## Blender の使い方

`art/Akihabara.blend` にはテクスチャ3点をパックしました。13コレクション、401個の移動用親オブジェクト、41台のカメラ、光源362個、経路スプライン5本を収録。フレーム433で列車が交差点を、865で停車し、1057で発車します。カメラ一覧は `checks/blender.json` にあります。00～14はブラウザの街歩きと駅の各視点、15～19は北側の散策路、20～22はメイドカフェ・中古パソコン・ディスカウント、23～40は別方向から見る進入列車、作業台、案内板正面1m、街の全景、喫茶席、駅務窓口、音響・カメラ・書籍の売場などです。

- ホームと階段はコレクション13です。床の高さは地上8.28m。座標は `tools/terminal.py` の高架基準で、東方向から時計回りに約5.88度、原点は東4m、北24.02mです。17段、18段、17段の階段と1mの踊り場2つを連結しました。設計寸法であり、実在駅の測量値ではありません。
- 踏み面や売場の寸法を変更するときは、歩行経路と柵の範囲も合わせて変更し、`tools/rebuild.py` で地上と上階を再検査してください。駅の経路は `station_walk`、売店から喫茶店への周回は `cafe_walk`、16店の売場では `retail_walks` を使います。
- まとめて移動するには親の「Move」、面・色は子メッシュの UVMap、Pigment、Light を使います。看板と商品棚は1枚のアトラスの異なる領域です。形の変更は編集モードで行えます。領域別に選択する場合はコレクションの表示を切り替えます。
- 1～1440フレームを毎秒24コマで再生すると列車は60秒周期、降雪は36秒周期です。歩行者は個別周期で、Patrol が移動・向き、Pivot が関節です。列車の親の位置キーと、11番コレクションにある降雪のジオメトリノードをそれぞれ編集できます。フレーム生成が重い場合は編集時に11番を非表示にしてください。
- コレクション10の経路と点は補助用、光のにじみはコンポジターにあります。ブラウザとUnityは専用の描画処理を使います。
- BlenderとUnityは同じ元データから別々に書き出します。Blenderでの手編集はUnity用の生成ファイルには自動反映されません。双方に反映したいときは生成スクリプトの該当箇所を編集してください。

## 個別の再読込と実景レンダー

```sh
blender -b art/Akihabara.blend --python-exit-code 1 --python tools/studio_verify.py
blender -b art/Akihabara.blend --python-exit-code 1 --python tools/weather_verify.py
blender -b art/Akihabara.blend --python-exit-code 1 --python tools/render.py -- 1920 48 portfolio 13 11 27 12 10 14 9 1
```

最後の引数は横幅・サンプル数・保存先のサブフォルダ名・カメラ番号の順です。静止画は `checks/portfolio` にPNG出力します。制作時は別の Python 3.11 環境で bpy 4.3.0 と NumPy 1.26 系を使用し、`python tools/render.py -- 1920 48 portfolio 0` の形式でOpenImageDenoiseを有効にしています。保存と読み戻し検査にはBlender 4.3.2を使用。4.3.0で開くと新しいビルドで保存した旨の警告が出るため、レンダー専用として元のファイルを保存し直していません。

ブラウザの動作試験は [preview/README.md](../preview/README.md)、Unityへの引き継ぎは [UNITY.md](UNITY.md) を参照してください。


## 店舗の散歩帖

地上と上階の歩行検査後に `python -B tools/stores.py` でルートのHTMLを作成できます。再生成時にブラウザ検査も記録するには Playwright を用意し、`python -B tools/stores.py --browser /usr/bin/chromium` の実行ファイルを使用環境に合わせて指定します。通常の再生成からは分離しています。 検査結果は checks/stores.json に出力します。

## 北の街区の再検査

r6は駅・店内・北部周回を収めたr5を別の作業場所へ展開して制作しました。標準の再生成では既存の地理スナップショットと、出荷版に同梱した文字列の面データを使用します。OSMの道路名は路線の同定にだけ用いています。下記は個別にやり直す手順です。

```sh
python -B geo/osm/extension.py --sections
python -B tools/verify_street.py
python -B tools/verify_north.py
python -B tools/junk_map.py
node tools/walk_boundary.mjs
python -B preview/verify-loop.py --step-frames --chromium /usr/bin/chromium
python -B tools/verify_r6.py
python -B tools/verify_strollers.py
```

- `extension.py` は北側歩行線と接続する元の地物を検査します。展開後の入力を使って再作成するときは `python -B geo/osm/extension.py --out geo/osm` を使用。緯度経度は固定の原点を使い、東と北をメートルに換算。座標系や処理条件は [OSM](../geo/osm/README.md) と [建物](../geo/plateau/README.md) に記録しています。
- `verify_street.py` は道路メッシュの左右の縁を平均して中心線を取り出します。地物番号、元頂点、交点、設計幅、横断歩道の白線と歩行判定を照合します。`verify_north.py` は北街区の建物の高さ、外周と実際の出力面を照合します。どちらも地図入力からの変換誤差を検査します。
- `junk_map.py` は出力したモデルと歩行検査の記録を読みます。地図生成には日本語フォントを使用します。緑の道標3種類の文字は、同梱の `docs/Wayfinding.json` から三角形を復元します。文字の版を作り直す場合は、[書体](PRINT.md) を用意して `python -B tools/waymark.py` から実行してください。フォント本体の同梱は不要です。
- ブラウザと同じ衝突判定の単体検査は Node.js 24 で実行しました。ブラウザの操作検査には Playwright と Chromium が必要です。`verify-loop.py` は実際の周回ボタンを押し、歩いた座標を記録します。検査時間を短縮するためブラウザの時計を進めるオプションを付けています。実時間で試すには `--step-frames` を外します。ブラウザ画面の再生成は [ブラウザの説明](../preview/README.md) を参照してください。
- `python -B tools/verify_r6.py` は車軸・レールの継ぎ目の頂点をPCMのサンプル時刻で照合します。手元の出荷済みr5を別に展開して `--r5 ../Akihabara-JunkStreet-PC-r5` を付けると地理、経路、メッシュも比較できます。
- 制作一式で `python -B tools/verify_album.py --chromium /usr/bin/chromium` を使うと、実画像を読み込みながらアルバムの導線を検査できます。画面の生成には各環境が必要です。ブラウザの画像は `preview/verify.py`、Unity保存データの外部描画は `tools/unity_render.py` です。操作検査では時刻を指定するため、速度測定には使えません。

## r6 の売場・音・移動

- 業種と売場位置は `tools/retail_venues.py` と `tools/venues.json`、売場の形状は `tools/shopfront.py`。部屋形状を変更したときは街を生成してから `python -B tools/retail_venues.py` で基準点を更新し、もう一度街を作ります。文字の三角形は `docs/StoreType.json` に収録しています。
- 壁面広告は `tools/marquees.py` の `PANELS` で壁、看板の中心、高さ、幅、印刷面、光源の種類を指定。中央通りや駅前、ジャンク通りの計30面に、内照風の縁取り12面、外照灯の器具8面、丸電球の額縁10面を配置しました。電球658個の位相を専用のUV帯に持たせ、5秒周期で順番に発光を調整します。看板本体は常時点灯です。Unityは共有シェーダーと既存の路面投影を使い、広告用のリアルタイムライトは増やしていません。
- [歩行者](WALKERS.md) の形状は `tools/strollers.py`、経路と列車の位置式は `tools/mobility.py`、Blenderキーフレームは `tools/city_actions.py` にあります。UnityはUdonSharpと頂点シェーダー、ブラウザはWebGL 2とWeb Audioで再生します。
- [音の設計](SOUND6.md) と `tools/six_sound.py`、試聴用に `python -B tools/listen.py Listen.wav`。4曲と停車・発車の合成を50秒で確認できます。現地録音や実機の出力録音は使っていません。
- 旧版の地図原点、街路・売場の経路、駅の階段を維持しました。新規造形は創作で、店舗の営業状況や実際の列車ダイヤとは関係ありません。
