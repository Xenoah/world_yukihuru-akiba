# 雪降る秋葉原

**[VRChat PC 向け r8 ｜ AIとつくった冬の電気街](vrchat/snow-r6/README.md)**　改札から中央通りへ。西の赤いゲーム街、東の電気店、路地に並ぶ麺の屋台や模型の棚を、51棟の間口に合わせて作りました。[Unityへの追加と撤去](vrchat/snow-r6/docs/R8.md) ／ [資料と売場の比較](vrchat/snow-r6/docs/MIX8.md) ／ [写真と動画の観察](vrchat/snow-r6/docs/STREET8.md)

## ブラウザ公開版 v1.0.0

日没後の秋葉原電気街をイメージした一人称の散策作品です。交差点から青い案内標識の方向へ進むと、黄色い帯の電車が通る高架へ出ます。ゲームセンターの角から歩道に入ると自動販売機があります。

![雪の交差点から見た秋葉原の電気街と高架](verification/photos/01-Akihabara.jpg)

[**v1.0.0 をダウンロード**](https://github.com/Xenoah/world_yukihuru-akiba/releases/tag/v1.0.0) · [レンダリング9枚](https://github.com/Xenoah/world_yukihuru-akiba/releases/download/v1.0.0/Akihabara-9-Photos.zip) · [検証記録](VERIFICATION.md)

## 起動する

すぐに散策するには、[Akihabara-Snow.html](https://github.com/Xenoah/world_yukihuru-akiba/releases/download/v1.0.0/Akihabara-Snow.html) を保存し、ブラウザで開いてください。

[完成版ZIP](https://github.com/Xenoah/world_yukihuru-akiba/releases/download/v1.0.0/Akihabara-Snow.zip) を使う場合は、展開してから`index.html` を WebGL 2 対応ブラウザで開いてください。Three.js、日本語フォント、シェーダー、音声合成、テクスチャ生成処理はすべて HTML に含まれます。実行に npm、CDN、外部 API、ネット接続は不要です。ブラウザのハードウェアアクセラレーションを有効にしてください。

端末のファイル閲覧アプリが JavaScript を許可しない場合は、展開先で `python -m http.server 3000 --bind 127.0.0.1` を実行し、同じ PC のブラウザで `http://127.0.0.1:3000/` を開けます。静的 Web サーバーでは HTML 1 ファイルのみで動作します。

## 操作

|操作|PC|
|---|---|
|歩行・走行|W A S D・Shift|
|見回す|クリック後にマウス移動。ロック非対応時はドラッグ|
|しゃがむ・ジャンプ|Ctrl・Space|
|表示中の動作を実行|E|
|懐中電灯|F|
|交差点に戻る|R|
|画面の表示を隠す・戻す|H|
|マウスを解放|Esc|

スマートフォンでは左下の仮想スティックで移動し、外側まで倒すと走ります。空いているところをドラッグすると視線が変わります。右下にライト、しゃがみ、ジャンプのボタンがあります。端末を横にすると周囲を見渡しやすくなります。

画面右上のスピーカーで環境音を有効にできます。起動時は消音です。画質ボタンは「最高画質」と「軽量」の切り替え、右端の「？」は操作ガイドです。マウスロック中は Esc でメニューに戻れます。

* 自販機に近づいて正面を見ると、お茶を購入できます。もう一度操作すると取出口から受け取れます。料金の発生や外部への通信はありません。
* 交差点の支柱にある黄色い押しボタンに視線を向けて操作すると、歩行者信号が約18秒間青になります。
* 画質はタッチ対応端末で軽量を初期設定とし、負荷に応じて描画解像度を調節します。

## 世界の範囲

1単位を1mとして、南北に約130m、東西に約110mの十字形の屋外空間を構成しています。駅、道路、商店、住所表示は創作を含み、位置や店名は実際の地図と一致しません。通行止めまでの路面と歩道を歩けます。建物は外観と窓越しの展示部分を作り、店舗や駅の内部、線路、遠景ビルは探索範囲外としています。傘を差した歩行者と駐車車両は静止し、電車が高架を通過します。

## 画質と描画負荷

最高画質では車窓と金属の映り込み、壁面の間接光、4サンプルのアンチエイリアス、近距離の傘の骨や車輪まで描きます。軽量モードでは描画解像度、鏡像、雪片、壁面の質感計算と細部の表示距離を抑えます。画面サイズも負荷に影響します。

道路の水面は上下を反転したカメラで再描画します。店舗のガラスと車体には、街の4方向の看板と窓の配置を記録した画像を使います。動く電車や歩行者がすべてのガラスに映るわけではありません。遠景と近景では部材の数が異なり、移動時に切り替えが見えることがあります。

## ソース

|ファイル|担当|
|---|---|
|src/main.js、src/page.html|初期化、進行、操作表示、撮影位置|
|src/mesh.js、src/art.js|ローカル座標、メッシュ結合、4096角の看板・窓用アトラスと2048×1024の展示用アトラス|
|src/visibility.js|建物による遮蔽、面の除去、頂点データの圧縮|
|src/probes.js、src/aggregate.js|街路沿いの看板と窓の反射、アスファルトとひび割れ|
|src/commuters.js|傘とコートを着た人々の立体モデル|
|src/city.js、src/horizon.js|ビル、店舗、遠景、簡略モデル|
|src/road.js、src/winter.js|信号、柵、照明、歩道の高さ、雪だまり、街路樹|
|src/rail.js、src/vehicles.js|高架、3両編成の列車、駐車車両、自転車|
|src/equipment.js、src/utilities.js|自販機、立て看板、電柱、引き込み線、室外機|
|src/render.js、src/lens.js、src/weather.js|GLSL、反射、局所照明、陰影、降雪、画質制御|
|src/player.js、src/sound.js|キーボード・マウス・タッチ、衝突、接地、環境音|
|verification/、verify.py、checks.py|実際の画面、計測、ブラウザテスト|
|VERIFICATION.md|改善履歴、撮影条件と制約|

再ビルドには Node.js と npm が必要です。展開先で `npm ci`、`npm run build` の順に実行すると `index.html` を再生成できます。Node.js 24、Three.js 0.180.0、esbuild 0.25.10 で作成しました。開発用パッケージの初回取得には通信が必要です。日本語の字種を変更するときのみ、必要に応じて Noto Sans CJK Bold と FontTools のある Linux で `sh makefont.sh` を実行し、フォントを再作成してください。

Three.js の著作権と MIT ライセンスは THREE-LICENSE.txt、日本語フォントのサブセットの出典と SIL Open Font License は FONT-LICENSE.txt に記載しています。看板イラストは Canvas でパスから生成します。参考写真はレンダリングに使用していません。
