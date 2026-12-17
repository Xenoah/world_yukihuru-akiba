# 雪降る秋葉原　電気街口から　r6.1、r7、r8 のクレジット

この作品は、2026年12月16日に取得した地理データに、AIと制作した駅・架空の売場・街路の演出・音楽を加えたものです。店舗の業態や位置、交通案内、列車の運行は創作です。

## 作品や紹介ページに添える表記

道路・歩道・線路を抽出し、道路形状、経路、案内図に加工。  
© OpenStreetMap contributors　https://www.openstreetmap.org/copyright  
[Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/)（ODbL）　[派生データと加工手順](geo/osm/README.md)

建物の外形・高さ・屋根を抽出し、座標変換、簡略化、立面・店内の造形を追加。  
出典　[3D都市モデル（Project PLATEAU）千代田区（2025年度）](https://www.geospatial.jp/ckan/dataset/plateau-13101-chiyoda-ku-2025)（東京都・国土交通省都市局）  
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)　[建物データと加工手順](geo/plateau/README.md)

## 配布するとき

- OSMの派生データと作成手順は `geo/osm/` にまとめています。作品を一般公開するときは、受け手がこの一式を無償で機械可読の形で取得できる場所を、上の出典と一緒に案内してください。再加工した場合は対応するデータまたは全変更を再現できる手順も提供します。
- 街区案内板と起動時の出典表示を残してください。ワールド単体の配布では、説明ページにも権利表記、加工内容、データ入手先を載せてください。画像や動画を単独で配布する場合も、見つけやすい場所に出典を添えます。
- 書体の記録と利用条件は [PRINT-FONT.txt](docs/PRINT-FONT.txt) にあります。ブラウザ版には Three.js（Copyright © 2010-2025 three.js authors）を使用しています。配布時は `preview/vendor/LICENSE` のMIT許諾文を保持してください。

[素材別の利用条件](LICENSE.md)　／　[素材台帳と検査範囲](docs/SOURCES.md)

## r7 の追加分

冬服の人物、陳列、季節の装飾、歩行と表示制御は AI と制作したオリジナルです。実写真は[街路の観察](docs/OBSERVATIONS.md)に限定し、写真や告知図を素材として取り込んでいません。新たな外部の音声、書体、広告、キャラクター、地理データの取得はありません。道路に由来する経路座標には従来の ODbL 条件を適用し、[機械可読の経路と生成手順](https://github.com/Xenoah/world_yukihuru-akiba/blob/vrchat-world-r7/vrchat/snow-r6/tools/flows.py)を公開しています。

## r8 の追加分

街の形状は引き続き OSM と東京都・国土交通省都市局のPLATEAU建築物モデルを別々に利用しています。地理データの取得時点と加工履歴は [道路](geo/osm/README.md) と [建物](geo/plateau/README.md) に記録しました。新しい街区図と加工後の外装でも上記の出典、利用条件、変更表示を維持してください。

[地図・業種](docs/SURVEY8.md)、[館内構成](docs/GATE8.md)、[公開写真と映像](docs/STREET8.md) は比較と調査に用いました。出典を辿るためのURL、書誌情報、独自集計と所見を載せています。第三者の写真や映像、地図の図案、店舗のロゴや広告は収録していません。写真や営業資料の利用権は各権利者にあります。

新しい看板は自作の図形と Noto Sans CJK JP・Noto Serif CJK JP の文字を画像にしたものです。フォント本体は同梱していません。[SIL Open Font License 1.1](docs/PRINT-FONT.txt)。新たな外部音源・市販モデル・人物素材は使用していません。
