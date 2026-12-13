# 雪降る秋葉原 | ネオン・水たまり・BGM更新

既に動作する Windows PC 向け「雪降る秋葉原」Unity プロジェクトへの**更新キット**です。元の Three.js 版はこのブランチでもそのままです。Unity プロジェクト全体・ワールド ID・認証情報・SDK 本体は入っていません。

- 看板の発光とブルーム、305個の既存光源の色を使った水たまりの映り込み。
- オリジナル BGM「終電の残光 / After the Last Train」。約65.45秒のステレオループ。
- Unity 2022.3.22f1 / VRChat Worlds SDK 3.10.7 / Built-in Render Pipeline / Windows。

## 既存のUnityプロジェクトへ適用

1. 対象プロジェクトを保存し、Unityを閉じます。インストールには Python が必要です。路面マップ・BGMを再生成する場合のみ、NumPy、Pillow、FFmpeg（Vorbis対応）も使います。
2. リポジトリのルートから次を実行します。シーンそのものはインストーラで上書きしません。

```text
python vrchat/neon-upgrade/tools/install.py "<既存Unityプロジェクトのフォルダ>"
```

3. Unityで `Assets/Akihabara/Scenes/AkihabaraSnow.unity` を開き、**Akihabara → 4. Apply Neon, Puddles and BGM**。レンダー確認は **5. Render Neon Previews (Local)**。
4. VRChatへ送る前に Windows の **Build & Test** で確認してください。本キットにアップロード処理はありません。

適用時、既存の看板テクスチャと商品棚のUVは維持され、ブルームと路面反射の設定・新しい音源が追加されます。生成済みの路面マップと音源を同梱し、生成ソースも付属します。BGMに既存曲や録音素材は使っていません。本更新はAI支援のコード・手続きアセット・検査を含みます。

WindowsのUnity実レンダー2視点と音源インポートを確認済み。更新版の実VRChatクライアント内テストと再アップロードはしていません。

![Unity実レンダー：水たまりに映るネオン](neon-puddles.png)
