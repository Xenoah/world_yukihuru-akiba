# 建物の出典と加工履歴

出典　[3D都市モデル（Project PLATEAU）千代田区（2025年度）](https://www.geospatial.jp/ckan/dataset/plateau-13101-chiyoda-ku-2025)（東京都、国土交通省都市局）。建築物モデルから対象範囲の形状と高さを抽出し、座標を変換して作成。制作版の看板・外装・店舗・駅前の演出はこのデータを加工した創作であり、公的機関の制作物ではありません。

**このフォルダの地理データは [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) で利用**。再配布・変更・商用利用の際も、出典、ライセンスへのリンク、加工した旨を引き継いでください。原典の著作権は自治体に帰属します。地理データは他の地図入力と分けて保存しています。現地の案内・測量用途は想定していません。

## 根拠

- [国土交通省 PLATEAU サイトポリシー 第3項](https://www.mlit.go.jp/plateau/site-policy/) は公共データ利用規約第1.0版に準拠し、出典と加工表示を求め、CC BY 4.0 での利用を認めています。[公式FAQ](https://www.mlit.go.jp/plateau/faq/) のデータ利用の項で併せて確認しました。
- [公式カタログ](https://api.plateauview.mlit.go.jp/datacatalog/plateau-datasets) で自治体コード13101、年度2025、仕様5.0を選択。データセットページの直接閲覧は当環境で制限があったため、[データセットのカタログ登録](https://search.ckan.jp/datasets/www.geospatial.jp__ckan__dataset%3Aplateau-13101-chiyoda-ku-2025) で個別指定が PLATEAU Site Policy であることを確認し、さらに**配布元の実ファイル内の利用条件を直接確認**しました。
- [公式配信元 ZIP](https://assets.cms.plateau.reearth.io/assets/5d/dc07c5-ace7-465a-9c99-53f6d78f6164/13101_chiyoda-ku_pref_2025_citygml_1_op.zip) 内の metadata/udx_13101_pref_2025_op.xml の useLimitation は「Licensed under CC BY 4.0」。東京都都市整備局の整備データです。2026-12-16 03:37:44 UTC に該当メタデータを取得して ZIP の CRC を照合しました。解凍 XML の SHA-256 は e4df40175a0fae02df1beb8ef12cd9388a0d85aa601ffc057f7f58b4c6e75730。
- 同梱の原典一覧 metadata/udx_13101_2025_resource_op.csv によれば、LOD1 には東京都等の都市計画基本図を、LOD2 には都の航空レーザー測量成果を利用。ここで使うのは上記の公開許諾が付いた3D都市モデルの建物数値です。原図、写真、航空画像、地図タイル、外観テクスチャ、店舗・施設名、住所、運営者、標章は取り込みません。原典素材を単独で再配布する許諾を主張しません。

## 生成と検証

[配信 API](https://docs.plateauview.mlit.go.jp/datasets/citygml/) の矩形検索で得た千代田区の 53394631、53394641 の CityGML を使用。取得 URL、取得完了時刻、解凍後の SHA-256、範囲は source.json にあります。各棟の creationDate は2024年3月15日です。2025年度版への収録年や取得日時は現地測量日を意味しません。

- buildings.json は446棟分の通し番号、底面の外周、代表高さです。EPSG:6697 の緯度・経度を原点（経度139.7712度、緯度35.6983度）との差に換算し、東に90490 m/度、北に110950 m/度の局所近似を使用。ミリ単位の丸めは測量精度を表しません。東 −230～275 m、北 −160～350 m と交わる LOD1 底面を丸ごと採用。外周は上から見て反時計回り、閉じ点は省略。中庭のある12棟の穴は courtyards.json にリング配列で別記しています。
- 430棟で measuredHeight を採用し、16棟は有効な同属性がないため LOD1 頂点の標高差を採用。いずれも高さの単位はメートル。LOD1 の代表高さと実際の屋根の段差・塔屋は異なる場合があります。provenance.json の値は順にメッシュ番号、原典地物ID、作成日、LOD1最低・最高標高、採用した高さの根拠。
- lod2.json は同じ棟番号で参照できる造形用の補助データで、屋根 4,482 面、壁 7,557 面、底面 483 面。base は棟ごとの LOD2 基底標高、roof / wall / ground は面ごとに XYZ の点列、Z はその基底を0とした高さ。実際のワールドで採用する範囲や面は生成側の設定に従います。各建物の底面は歩行空間やピロティを表すとは限りません。

このフォルダで Python 3.12、lxml、Shapely 2.x を使用。作業用ディレクトリを製品外に確保して実行します。

```sh
python -m pip install lxml 'shapely>=2,<3'
python extract_buildings.py --cache ../../../../citygml-cache --out ../../../../plateau-check
python extract_lod2.py --cache ../../../../citygml-cache --out ../../../../plateau-check
```

再配布元が改訂された場合は source.json の SHA-256 を確認してください。原典 CityGML は施設属性も含むため同梱していません。
