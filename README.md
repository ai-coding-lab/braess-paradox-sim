# 道路を1本増やすと、なぜ渋滞が悪化する？（ブラエスのパラドックス）

AIコーディングラボのYouTubeショート動画（`RULEBOOK.md v1.3` 準拠）のソースコード一式です。

## 構成ファイル
- `scene.html`: 1080×1920（9:16）セーフゾーン準拠のアニメーション描画エンジン
- `generate_tts.py`: Gemini TTS（`Aoede`・素音声・無音カットのみ）ナレーション生成スクリプト
- `render_v2.py`: Playwright + FFmpeg による 30fps MP4 レンダリング＆音声合成スクリプト
- `2026-11-26_braess_paradox.meta.json`: 制作メタデータ・出典・ルールブック版

## YouTube投稿用メタデータ
**タイトル**: `道路を1本増やすと、なぜ渋滞が悪化する？`

**概要欄**:
```text
「道路を増やせば渋滞は減る」とは限りません。
真ん中に0分で渡れる近道を追加すると、全員が自分の最短ルートを選んで殺到し、
この条件では全員の移動時間が45分から60分へ悪化する「ブラエスのパラドックス」を数理モデルで可視化しました。

参考論文：
Braess, D. (1968). Über ein Paradoxon aus der Verkehrsplanung.
Youn, H., Gastner, M. T., & Jeong, H. (2008). Price of Anarchy in Transportation Networks: Efficiency and Optimality Control. Physical Review Letters, 101(12).

#Shorts #物理 #数学 #科学 #渋滞 #雑学
```
