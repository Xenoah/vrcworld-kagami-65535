# 鏡岳自然技術公園　KAGAMI 8849

湖畔から山頂へ、斜面に沿って 24 km を歩く VRChat 向けの制作プロジェクト。標高は Unity の Y 座標に 5,649 m を加えた値です。CP00 は 2,449 m、CP32 は 8,849 m。途中 750 m ごとに休憩地点があります。

## 再現手順

1. Python 3.10 以上と NumPy・SciPy で `python Tools/build.py` を実行します。設計稿 01 の中心線と Unity 用メッシュを生成し、元の座標・継ぎ目・斜度・歩行幅を検査します。
2. 新規の Worlds プロジェクトに `Unity/Assets/Kagami` をコピーします。設計時の参照環境は Unity 2022.3.22f1、Worlds SDK 3.10.7 です。Unity と SDK は含みません。
3. コンパイル後、Unity の Tools → Kagami → Create new trail study で新しいシーンを生成します。スポーンは湖畔の一か所です。公開アップロードは行いません。

## 検証の境界

自動検査は幾何と入力データを対象にします。Editor、Udon VM、VRChat 上の通し歩行、保存・再参加、複数人での通信、フレーム時間は別途実測が必要です。

原案と生成器は提供された Kagami 8849 Kit のものです。設計書、参照イメージ、外部パッケージ、個人の設定、ビルドキャッシュは含めません。

## Blender

`blender -b --factory-startup --python-exit-code 1 -P Generator/photograph.py -- base falls summit optics` で同じ地形と造形を読み、`work` に編集用 .blend と Cycles の各視点を保存します。クラウドの Blender 4.3.2 に合わせた撮影用照明・空・材質です。Unity による表示とは異なります。環境変数 `WIDTH` と `SAMPLES` で解像度・サンプル数を設定できます。
