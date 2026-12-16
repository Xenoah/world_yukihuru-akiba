# 音の制作記録

冬の夜の街で会話できる音量を念頭に、24小節の鍵盤曲、店内用の4曲と六つの環境音・効果音を作りました。音源の保存先は `Unity/Assets/City/Audio/` です。

|ファイル|長さ|使い方と音の内容|
|---|---:|---|
|Night.wav|80秒|ステレオのBGM。四分音符毎分72拍。柔らかい打鍵音に短い金属倍音を重ね、8小節ごとに伴奏の密度を変えています。最初の旋律が最後の8小節で別の和音に重なります。|
|Street.wav|37秒|街の遠音。高さの違う風の帯に、濡れた路面を行き過ぎる音と、軒下に落ちる水滴を重ねました。|
|Rail.wav|60秒|列車の速度に合わせた打音、モーター、制動、停車と発車。|
|Hum.wav|11秒|自販機のそばの機械音。50 Hzの低い振動とファンの音。|
|Hall.wav|31秒|改札の残響と構内の遠音。|
|Platform.wav|60秒|ホームの風と、列車の動きに合わせた屋根の反射音。|
|Maid.wav|43.2秒|メイドカフェのワルツ。|
|PC.wav|32秒|中古PC店のシンセ。|
|Discount.wav|30秒|ディスカウント店の金管とマリンバ。|
|Parts.wav|40秒|部品店のスウィング。|
|Chime.wav|1.7秒|操作用に用意した単発の短い3音と受け取り口の軽い打音。|

[店内曲と電車の合成](SOUND6.md) ／ [駅の環境音](TERMINAL-AUDIO.md)。Night以外はモノラルです。Chimeのみ単発で、残りはループ用に作りました。電車の動きと走行音は共通の周期を想定しています。映像と音声が別々の時計を使う場合、再生開始のずれが残ります。Chimeは予備で、今回のシーンでは再生しません。

## 素材と制作方法

この版のためにAI支援で作曲と音響合成のコードを書きました。旋律・音の高さと長さ、打鍵の強さ、音色と残響は `tools/soundscape.py`、`tools/terminal_sound.py`、`tools/six_sound.py` にあります。倍音、周波数変調、数値計算によるノイズとフィルターから合成しました。楽曲、録音、楽器サンプル、外部の残響データ、実在の駅メロディーや案内音声を取り込んでいません。利用する音声に第三者のサンプル素材の帰属表示はありません。

## 再生成と検査

配布したファイルの生成環境は Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0 です。ルートから下の順で実行できます。出力先を別にしておくと元の音源を残せます。

```sh
python tools/soundscape.py --verify
python tools/soundscape.py --output rebuilt-audio
python tools/soundscape.py --output rebuilt-audio --verify
python tools/terminal_sound.py --output rebuilt-audio
python tools/terminal_sound.py --output rebuilt-audio --verify
python tools/six_sound.py --output rebuilt-audio
python tools/six_sound.py --output rebuilt-audio --verify
```

出力先を省略すると制作データ内の音源を更新します。再生成時に別環境や別バージョンを使うと数値演算の微差でハッシュが変わることがあります。

全11点を32 kHz、16ビットPCMで書き出し、別フォルダで再生成した11点のハッシュが一致しました。長さ・音量・直流成分・ピーク、Nightのモノラル合成時の音量、ループの終端と冒頭の差を検査しました。素材単体の検査です。機器による再生の差は含みません。[街の4音源の照合値](AUDIO-qa.json) ／ [改札](TERMINAL-AUDIO.md) ／ [店内と電車の6音源の照合値](SOUND6.json)
