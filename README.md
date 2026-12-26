# 鏡岳自然技術公園　KAGAMI 8849

標高 2,449 m の鏡湖から 8,849 m の山頂まで、斜面に沿った 24 km を歩く VRChat 向けの制作プロジェクト。設計稿 01 のルートと 32 枚の歩行面を継承しました。Unity の Y 座標に 5,649 m を加えた値が標高です。PC 版を優先しています。

**検証中のソースとインポート用データです。** クラウドで Blender Cycles の撮影、メッシュ検査、簡易 API を使用した C# ロジック試験を実施しました。Unity Editor、Worlds SDK での Udon 変換・ビルド、ClientSim、VRChat 実機、複数人での同期、フレーム時間の確認は残っています。

## Worlds プロジェクトへの導入

1. 既存の Unity が起動中なら、その作業が終わるまで待ちます。VCC で新規の Worlds プロジェクトを一つ用意します。設計の参照版は Unity 2022.3.22f1、Worlds SDK 3.10.7 です。Unity 本体と SDK は同梱していません。
2. **インポート用 ZIP** は展開した `Assets/Kagami` を新規プロジェクトの `Assets` にコピーします。**Git からの取得** は下記の再生成を済ませ、`Unity/Assets/Kagami` を使います。どちらも `Assets/Kagami/Editor/Park.bytes`、同階層の `Views.bytes` と `Stations.csv`、`Assets/Kagami/Sound/Lake.wav` など 8 点の WAV が必要です。
3. UdonSharp の初回インポート後、Console でエラーを確認します。Tools → Kagami → Create new trail study を実行すると、新しいフォルダとシーンを生成します。既存のシーンを保存するかの確認が出た場合は作業を保護してください。
4. Tools → Kagami → Verify generated trail は 32 枚の MeshCollider に対する中心線付近の 96,000 本のレイ、31 境界、33 ゲート、スポーン、各装置の参照、展望歩廊の床とカプセルの空間を検査します。Unity のメインスレッドで処理するため、少し時間がかかります。新規プロジェクトのバッチ検査用入口は `-batchmode -projectPath <project> -executeMethod KagamiAudit.GenerateAndVerify -quit -logFile <path>` です。
5. VRChat SDK の Builder で指摘を確認し、ClientSim とローカルの Build & Test で試します。自動公開・アップロード処理はありません。既存のワールド ID は使いません。

## 歩き方と観測装置

全員が CP00 に到着します。左前の両面標識には CP 番号と標高があり、上り側には山頂まで、下り側には鏡湖までの残距離が出ます。主な観測地点の日本語表記は自作の線画です。主展示の間隔は 3 km。中間の休憩地点にも橙の旗とベンチがあります。必須のワープは設けず、順番に通過した最高地点を `kagami_route1_highest` に記録します。復元後、湖畔の RESUME から任意に再開します。6 m 超の空中落下は直近の通過地点、メニューのリスポーンは麓を想定しています。

| CP | 場所 | 操作 |
|---|---|---|
| 00 | 鏡湖 | 右前の受光器を開く。山頂からの光の到着後に押すと青い返信が届く。音量は ON・LOW・OFF。 |
| 04 | 裏見の滝 | 水門を 0〜3 L/s で切り替え、LOAD で 25 W の灯数を変える。落差 5 m、効率 60% で最大 88.3 W。 |
| 08 | 風の草原 | 矢印を回し、吹流しと逆の風上を探す。 |
| 12 | 白雲デッキ | 雲の模型を上げ、見えている峰を数える。 |
| 16 | 氷河の書庫 | スリットを動かし、気泡の帯を観察する。 |
| 20 | 星見峠 | 遮光板を閉じ、暗い星を浮かび上がらせる。 |
| 24 | 雷鳥無線局 | 直接と中継を切り替え、試験音と受信針を確認する。 |
| 28 | 八千の鞍部 | 照準を合わせ、CP32 までの空間直線距離を読む。 |
| 32 | 鏡岳山頂 | CP32 通過後、石標の奥から左手の木道をたどる。X・Y または ASSIST で合わせ、鏡を押す。9 灯が 0.8 秒間隔で点灯し各 2.4 秒で消灯する。再送間隔は 15 秒。 |

山頂の展望歩廊は 24 km の本線を歩き切った後に選べる寄り道です。遠方の信号を読み取れるよう、湖と山頂の視線上には発光点も置いています。各主展示にある SNOW で降雪、VISTA で雲と遠景の一部を個別に切り替えられます。地形は遠くなるにつれて 3 段階で簡略化し、植生は近・中景を過ぎると消します。歩行面は固定です。

CP04 の水力と CP32 の光・返信は所有者が処理し、残る 6 展示は各人の操作で変化します。自動受信表示は手動の返信がまだないことを示し、麓にいる人数は判定しません。照準は段階式です。Blender 版は地形・建物・装置の基本形を含み、表示盤の文字・操作部・同期・環境音・当たり判定は Unity で構築します。

## 再生成と試験

Python 3.10 以上と NumPy・SciPy を使用します。リポジトリのルートで実行してください。

```sh
python -m pip install -r requirements.txt
python Tools/build.py
python Tools/traverse.py
python Tests/visibility.py
python Tests/lookout.py
python Tests/sightlines.py
python Tools/package.py
blender -b --factory-startup --python-exit-code 1 -P Generator/photograph.py -- begin cp04 descent water falls ice radio access summit ledge
```

- `build.py` は提供キットの生成器で中心線を復元し、Route.csv・Stations.csv・原型 Park.bin を SHA-256 で照合してから景観とオリジナルの環境音 8 点を生成します。原型と拡張後の Park.bytes は異なるファイルです。
- `traverse.py` は拡張後のデータから全歩行面の頂点・三角形を比較し、中央・左右 0.95 m の 3 列で 288,000 点の路面と視覚上の干渉を検査します。床上 5.5 cm〜2.1 m の鉛直方向のサンプルです。垂直な壁面、狭い隙間、プレイヤーのカプセル、Unity 側で後から置く小物には別の検査が必要です。
- `visibility.py` は全 32 区間の左右両端と 3 段階の斜面の一致を検査します。`lookout.py` は展望歩廊の床・柵と景観の干渉を 3 列で検査します。`sightlines.py` は全 LOD を含む地形で湖畔と展望台の各 2 地点から目の高さ 1.10 m・1.65 m の直線を調べます。Unity 側での追加物、霧、視力や視野角の影響は含みません。
- 任意の `python Tests/sdk_surface.py worlds.zip base.zip` は `dnfile` と正規の 3.10.7 アーカイブを使用します。ファイルのハッシュ、公開名と一部の引数の個数を比較します。Unity での型検査や Udon 変換は別途必要です。
- `package.py` は `work/Kagami-Worlds-Import.zip` に必要なインポート用ファイルを収め、各ファイルを再読込してハッシュを確認します。
- Blender 4.3.2 で `work/field04` に .blend と画像を出力します。撮影用照明・空・材質は Unity の表示と異なります。`SHOOT` で work 内の出力先、`WIDTH` と `SAMPLES` で横幅とサンプル数を指定できます。
- Mono がある場合は `mcs -out:work/Offline.exe Tests/Offline.cs Unity/Assets/Kagami/*.cs` と `mono work/Offline.exe` でゲームロジックを試験します。Tests は Unity の Assets にコピーしないでください。

## 残る実機検査

- 再入場でも CP00 に出ること、初回は未訪問地点へ移れないこと、CP05 → CP04 → 落下で CP04 に戻り最高記録は CP05 のままのこと。
- 全 32 区間を通し歩きし、斜めの境界通過、最急部での停止と再発進、低い視点での道標、地形の裏面を確認。
- 同時送信、送信 6 秒後の途中参加、所有者退出、受光後の返信と再送を複数クライアントで確認。
- 湖畔・滝・氷河・山頂の CPU/GPU、描画数、メモリ、視距離、文字、会話時の音量を 1 人と 8 人で測定。遠景の密度と切替距離は調整中です。

提供された設計書の画像、外部 SDK・第三者素材、アカウント設定、キャッシュはリポジトリに含めていません。
