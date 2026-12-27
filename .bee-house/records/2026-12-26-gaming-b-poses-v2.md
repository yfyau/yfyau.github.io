# 2026-12-26-gaming-b-poses-v2
目標：Stills of the other four gaming B poses (F00, F32, F40, F56) matching the accepted F18
怎樣算做對（動手前寫）：
1. Four stills on the base model in the accepted F18 style: arms pass the same shape checks, grips wrap the hilt, the same hand stays at the guard, base proportions and wings unchanged, blade off the face; measured
2. Five poses read as clearly different silhouettes (hip height, torso turn, stance, weight) following storyboard-v2 as far as the real model allows; differences stated
3. Owner sees the five stills side by side inline

錯誤（甚麼、誰發現、點修）：F32 剪影太似 F18（Claude 覆核發現），Astra 重做第 3 格修正；寫手中途由 Opus 轉 Astra（擁有者指示）。其餘低、中項未修。
停下原因：五格靜圖齊，等擁有者睇；未做動畫。

## 擁有者
收貨：「得，做個粗版loop睇下」（2026-12-26）　　介入次數（更正引擎數字）：　　備註：
收貨後才發現的缺陷：

## 引擎紀錄（自動）
開始 2026-12-26 00:57:18 3f88d3dc　結束 2026-12-26 01:58:37 3302e7ba
修正輪 1｜啟動 3｜擁有者訊息 2｜指令失敗 0｜Codex token 0

| 時間 | 步驟 | 結果 | tree |
|---|---|---|---|
| 01:11:41 | 檢查 1,2,3 | skip | 30f2502d |
| 01:35:15 | 檢查 1,2,3 | skip | e59b53ae |
| 01:47:03 | 檢查 1 | pass | a93073c7 |
| 01:47:29 | 覆核（claude-opus-5-6） | findings | a93073c7 |
| 01:47:29 | 檢查 2 | fail | a93073c7 |
| 01:58:11 | 檢查 1 | pass | 3302e7ba |
| 01:58:37 | 覆核（claude-opus-5-6） | findings | 3302e7ba |
| 01:58:37 | 檢查 2 | pass | 3302e7ba |
| 01:58:37 | 檢查 3 | pass | 3302e7ba |

覆核發現：
- [medium] F32 and F18 silhouettes are close; F32 lacks a deep lunge and reads as a slightly lower guard (weakest part of criterion 2).
- [medium] README understates storyboard differences: F00/F56 torso turned the other way, F56 lost crouch and forward low hand, F32 head stays high.
- [low] F00 foreshortened left forearm looks stubby.
- [low] F32 chin hides most of left forearm.
- [low] F40 hilt and fists overlap lower face; pose crowded.
- [low] F56 blade, sash tails and open hand stack at left.
- [medium] F32 right hand shows only the back of a smooth mitten; grip reads weaker than left.
- [low] F32 blade/guard clear chin and glasses by a sliver; risky once animated.
- [low] F32 pommel, right hand, sash and shoe crowd in lower silhouette.
- [low] F40 rear fist overlaps chin.
- [low] F56 open hand, blade and sash tails bunch at left.

漏步：無

<!-- metrics: {"v": 1, "use": "3d", "size": "medium", "lean": "none", "rounds": 1, "launches": 3, "authors": {"gpt-6.3-astra xhigh": {"rounds": 1, "failed_checks": 1, "high": 0, "medium": 3, "low": 8}}} -->
