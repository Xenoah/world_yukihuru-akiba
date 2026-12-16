# 雪降る秋葉原　電気街口から ｜ AIとつくった冬の夜　r6

三両の電車がホームに滑り込み、車輪の音が止まります。発車までの八秒間は、空調とホームの風だけ。階段を下りたら、駅前の中古パソコン店へ。大通りの向こうのメイドカフェでは、小さなワルツが流れています。

AIを使って造形、作曲、音の合成、シェーダー、移動処理を制作しました。公開地理データに創作の店舗と駅を重ねた Windows PC 向けの街です。[作品紹介とAI使用記録](docs/WORLD.md) ／ [17店の散歩帖](STORES.html)

## このディレクトリの使い方

`vrchat-world` の `c4f580d8e26f7d183325d581335eae7823245292` に、独立した `vrchat/snow-r6/` を追加した版です。旧ブラウザ作品と旧ネオン追加パックはそれぞれの起動方法を維持しています。街の製作上のベースは r5（ジャンク通り拡張版）です。r5 はこのGitコミットに含まれていません。

- **GitHub と更新用 ZIP**　実装、地理資料、意匠と音の生成コード、Unity の C# とシェーダーを収録。r5本体の取得は不要です。次のコマンドで街とUnityシーンを生成します。更新用ZIPは上記Gitベースに重ねるファイル一式です。展開後、ルートの README を参照し、該当サブディレクトリで実行します。既存のUnityプロジェクトへ直接解凍しないでください。
- **制作一式**　生成済みの Unity、編集用 Blender、共通メッシュ、音声、画像、検査資料を追加。`START.md` が入口です。
- **Unity版**　Unityプロジェクトと導入資料を収録。生成作業は不要です。旧版からの移行は [起動ガイド](docs/UNITY.md) を参照してください。

## ソースから起動

検証環境は Python 3.12 と Debian の fonts-noto-cjk 1:20240730+repack1-1 です。別の環境では [TTC 3種とハッシュ](docs/PRINT-tiles.json) を参照し、親フォルダを環境変数 CITY_FONTS に指定します。入力した書体や描画ライブラリの版により看板照合に差が出ます。実行対象はこのフォルダ内の生成物で、編集済みのデータはコピーを取ってください。

```sh
python -m pip install -r requirements.txt
python -X utf8 tools/rebuild.py --media --no-map
python -X utf8 preview/serve.py --port 0 --open
```

- Blender 4.3.2 を使う場合は再生成時に `--blender blender` を付けると、`art/Akihabara.blend` を作成し再読込します。検査地図を作る場合は `--no-map` を省きます。制作一式だけに含まれる画面記録は再生成コマンドの対象外です。[再生成の詳細](docs/BUILD.md)
- ブラウザは「音を入れる」「お店巡り」で3種の売場へ移動。WASDで移動、ドラッグで見回し、Spaceでジャンプ。「ジャンク通り」→「入口から一周」で約566mを歩けます。音と絵は端末内で再生します。
- Unity は Windows PC、Built-in、Linear、2022.3.22f1。Creator Companion で `Unity` フォルダを追加し Worlds・Base 3.10.7 を復元。UdonSharpのコンパイル後に `Assets/City/Scenes/City.unity` を開きます。r6のEditor、ClientSim、Build & Test、VRと複数人の実測はこのソース検査の範囲外です。

## r6 の変更

|場所|見どころと実装|
|---|---|
|17売場|[9店の改装](tools/shopfront.py)。メイドカフェにカーテンと客席、中古PC店に再生品棚と動作確認台、ディスカウント店に日用品とワゴン。各3店。既存の部品売場や駅売店への通路を維持。|
|大通りと路地|[壁面広告30面](tools/marquees.py)。電球の縁を暖色の光が追いかける看板10面、外照灯のある8面、内照風の12面。|
|音|[4曲のスコアと走行音](docs/SOUND6.md)。室内を判定して12店のスピーカーから該当店だけを鳴らします。列車のモーター、制動、圧縮機、継ぎ目、反響を合成。|
|高架|[60秒の運行](tools/mobility.py)。20秒から制動、36〜44秒に停車、残り16秒で加速。3両の車輪とレールの継ぎ目を照合。乗車とドア開閉はありません。|
|街・構内|[歩行者11人](docs/WALKERS.md)。服やかばんの色、歩幅、折り返す間隔を変え、接触で進路を塞がないようにしました。|
|操作|[UdonSharp](Unity/Assets/City/Runtime/WinterJump.cs) で入室時と再出現時にローカルのジャンプ力を3に設定。VRChat側の割り当てを使用。ブラウザ版は独自に床面と頭上を確認します。|

## 地理と利用条件

道路・線路を抽出、加工。© OpenStreetMap contributors　https://www.openstreetmap.org/copyright　[ODbL 1.0の派生データと加工手順](geo/osm/README.md)  
建物形状を抽出、加工。東京都・国土交通省都市局「3D都市モデル（Project PLATEAU）千代田区（2025年度）」　[CC BY 4.0の原典と加工手順](geo/plateau/README.md)

[出典](ATTRIBUTION.md) ／ [素材別の条件](LICENSE.md) ／ [素材台帳](docs/SOURCES.md)　地図は現地案内用ではありません。店舗、表示、人物、電車、駅構内の造形は創作です。
