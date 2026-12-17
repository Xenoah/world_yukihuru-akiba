# r6.1、r7、r8 の素材別の利用条件

この文書の対象は「雪降る秋葉原　電気街口から」r6.1、r7、r8 のディレクトリです。第三者の素材にはそれぞれの原典の条件が適用されます。[出典表記の例](ATTRIBUTION.md) も参照してください。

|対象|条件と収録範囲|
|---|---|
|OSM由来の地理データ|© OpenStreetMap contributors　https://www.openstreetmap.org/copyright 。[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) で提供。機械可読の[抽出データと派生データ](geo/osm/README.md)を含みます。経路の複製や周回ログに含まれるOSM由来の座標にも適用します。|
|建物の地理データ|東京都・国土交通省都市局「[3D都市モデル（Project PLATEAU）千代田区（2025年度）](https://www.geospatial.jp/ckan/dataset/plateau-13101-chiyoda-ku-2025)」の建築物から数値を抽出・加工。[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) で利用。提供者、原典、条件と変更内容の表示を引き継いでください。[配布元の許諾と処理履歴](geo/plateau/README.md)|
|日本語の図案|Noto Sans CJK JP と Noto Serif CJK JP を使用。SIL Open Font License 1.1 の[許諾文と著作権表示](docs/PRINT-FONT.txt)を収録。図案には文字の画像や語句を組んだ立体形状を使い、フォント本体は含みません。|
|ブラウザ描画|Three.js 0.180.0。ソフトウェアの複製または重要な部分を配布する際は著作権表示および同梱のMIT許諾文（`preview/vendor/LICENSE`）を保持してください。|
|外部ツールとSDK|Unity、Blender、VRChat SDKの実行ファイルやパッケージは各提供元から取得します。[VRChat SDK利用条件](https://hello.vrchat.com/legal/sdk)。制作に必要な依存情報は制作ソースに収録しています。|

地理データの各ライセンスの範囲は上記のとおりです。本書は、独自のコード、デザイン、音源、文章その他の制作物について新たな包括的な利用許諾や権利放棄を行うものではありません。既存の許諾、法令上の権利および各提供元の利用条件はそのまま適用されます。

## r7 の追加分

冬服の人物、陳列、季節の装飾、歩行と表示制御は AI と制作したオリジナルです。実写真は[街路の観察](docs/OBSERVATIONS.md)に限定し、写真や告知図を素材として取り込んでいません。新たな外部の音声、書体、広告、キャラクター、地理データの取得はありません。道路に由来する経路座標には従来の ODbL 条件を適用し、[機械可読の経路と生成手順](https://github.com/Xenoah/world_yukihuru-akiba/blob/vrchat-world-r7/vrchat/snow-r6/tools/flows.py)を公開しています。

## r8 の追加分

街の形状は引き続き OSM と東京都・国土交通省都市局のPLATEAU建築物モデルを別々に利用しています。地理データの取得時点と加工履歴は [道路](geo/osm/README.md) と [建物](geo/plateau/README.md) に記録しました。新しい街区図と加工後の外装でも上記の出典、利用条件、変更表示を維持してください。

[地図・業種](docs/SURVEY8.md)、[館内構成](docs/GATE8.md)、[公開写真と映像](docs/STREET8.md) は比較と調査に用いました。出典を辿るためのURL、書誌情報、独自集計と所見を載せています。第三者の写真や映像、地図の図案、店舗のロゴや広告は収録していません。写真や営業資料の利用権は各権利者にあります。

新しい看板は自作の図形と Noto Sans CJK JP・Noto Serif CJK JP の文字を画像にしたものです。フォント本体は同梱していません。[SIL Open Font License 1.1](docs/PRINT-FONT.txt)。新たな外部音源・市販モデル・人物素材は使用していません。
