# 2026-12-25-carve-headlead
目標：Head and upper body rotate through each turn, the gaze leading into the direction of the turn
怎樣算做對（動手前寫）：
1. Head visibly turns and tilts through the cycle: at each edge change it turns first toward the new turn, shoulders follow, hips last; through the turn it keeps looking where the path is going; clearly different between toe side and heel side, not fixed on the camera
2. Seamless loop, other motion unchanged; webp and MP4; earlier files unchanged

錯誤（甚麼、誰發現、點修）：medium, not fixed（Astra）：髖跟住轉令膝頭郁最多 5 px（完成標準寫「其他郁法不變」寫得太死，同髖要轉有衝突），留畀擁有者判斷。
停下原因：擁有者：「睇落愈來愈好！再修一修就可以做正式版」；等佢確認要修咩。

## 擁有者
收貨：　　介入次數（更正引擎數字）：　　備註：
收貨後才發現的缺陷：

## 引擎紀錄（自動）
開始 2026-12-25 02:10:53 6e2feaa2　結束 2026-12-25 02:25:17 24ead77b
修正輪 0｜啟動 1｜擁有者訊息 1｜指令失敗 0｜Codex token 0

| 時間 | 步驟 | 結果 | tree |
|---|---|---|---|
| 02:10:56 | 檢查 1,2 | skip | 6e2feaa2 |
| 02:23:06 | 檢查 1,2 | skip | 24ead77b |
| 02:25:16 | 檢查 1 | pass | 24ead77b |
| 02:25:16 | 檢查 2 | fail | 24ead77b |
| 02:25:16 | 覆核（gpt-6.3-astra medium (T3 delegate, read-only)） | findings | 24ead77b |

覆核發現：
- [medium] Hip rotation changes leg IK: left knee moves up to 5.14 screen px at frame 55 versus rough3; feet fixed.

漏步：無

<!-- metrics: {"v": 1, "use": "3d", "size": "small", "lean": "codex", "rounds": 0, "launches": 1, "authors": {"Claude Opus 5.6": {"rounds": 0, "failed_checks": 1, "high": 0, "medium": 1, "low": 0}}} -->
