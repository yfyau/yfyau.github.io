# 2026-12-29-swordsman-final-loop
目標：Improve the accepted v8 rough and deliver the full-quality loop
怎樣算做對（動手前寫）：
1. Seven cuts read as different in the shot camera, strikes carry body force, cut 4 blade stays readable, F084 keeps the accepted shape, hits meet the bee parries, bee and camera unchanged
2. Joint limits unchanged; limit and intersection violations reduced to zero or each remaining one named with its reason
3. Full-quality loop rendered at the previous HD settings after cross-company review

錯誤（甚麼、誰發現、點修）：頸同腰分離、第六刀跳格（Opus 覆核，v9 r2 修正並加檢查）；第三刀似直刺（主理人睇圖，r3）；第三刀膊頭遮面（Opus 覆核，r4 修正，r4 只由主理人睇過）。節奏太慢（擁有者，兩次加快，只改時間）。
停下原因：擁有者收貨。

## 擁有者
收貨：「收貨，換上網站」（2026-12-29）　介入次數（更正引擎數字）：　　備註：
收貨後才發現的缺陷：

## 引擎紀錄（自動）
開始 2026-12-29 01:32:24 d0579cc5　結束 2026-12-29 12:21:22 28b4b9c8
修正輪 2｜啟動 3｜擁有者訊息 12｜指令失敗 5｜Codex token 0

| 時間 | 步驟 | 結果 | tree |
|---|---|---|---|
| 01:32:34 | 檢查 1,2,3 | skip | 68e2075b |
| 01:51:33 | 檢查 1,2,3 | skip | 9575e6df |
| 01:58:46 | 覆核（claude-opus-5-6） | findings | 9575e6df |
| 01:58:46 | 檢查 1 | fail | 9575e6df |
| 01:58:46 | 檢查 2 | pass | 9575e6df |
| 01:58:49 | 檢查 1,3 | skip | 9575e6df |
| 02:11:35 | 檢查 1,2,3 | skip | a192aebd |
| 02:21:01 | 覆核（claude-opus-5-6） | findings | a192aebd |
| 02:21:01 | 檢查 1 | skip | a192aebd |
| 02:21:01 | 檢查 2,3 | skip | a192aebd |
| 02:28:31 | 檢查 3 | skip | 57c63542 |
| 03:12:56 | 檢查 3 | pass | 224d3acd |
| 03:16:57 | 覆核（claude-opus-5-6） | findings | 224d3acd |
| 03:16:57 | 檢查 3 | fail | 224d3acd |
| 03:16:58 | 檢查 1 | fail | 224d3acd |
| 03:16:58 | 檢查 2 | pass | 224d3acd |
| 03:16:58 | 檢查 1,3 | skip | 224d3acd |
| 03:28:12 | 覆核（claude-sonnet-5-6） | findings | fd74acfd |
| 03:28:12 | 檢查 1,3 | pass | fd74acfd |
| 03:28:12 | 檢查 2 | pass | fd74acfd |
| 12:15:14 | 檢查 1 | skip | f134fbe0 |
| 12:15:14 | 檢查 3 | skip | f134fbe0 |
| 12:15:16 | 檢查 2 | pass | f134fbe0 |
| 12:19:25 | 檢查 2 | pass | 28b4b9c8 |
| 12:19:25 | 檢查 1 | skip | 28b4b9c8 |
| 12:19:25 | 檢查 3 | skip | 28b4b9c8 |
| 12:21:12 | 檢查 1 | pass | 28b4b9c8 |
| 12:21:12 | 檢查 3 | pass | 28b4b9c8 |
| 12:21:21 | 覆核 | skip | 28b4b9c8 |

覆核發現：
- [high] Head floats off neck F038-040, F059, F136-137, F139; neck length not checked
- [high] Torso separates from hips F136-138; waist length not checked
- [high] Cut 6 pops: attacker rises F134-135 then drops, blade tip jumps 3.54 at F136
- [medium] Cut 2 body lurches; cuts 3 and 5 hit softer than v8; blade dark thin in cuts 2-3; some contacts look alike; blade brightness switches
- [medium] Cut 3 reads as a thrust: visible blade rotation 8 deg vs v8 94; cut 5 milder
- [low] Contacts alike F042/F058, F026/F167; cut 6 stance higher than v8
- [high] F058-F059 near shoulder jumps to eye level and covers face at the cut 3 hit
- [medium] F113-F115 shoulders jump; far cap looks loose
- [low] F058-F059 sleeve cuff still sits close to the chin; eyes clear
- [low] F083 blade tip 5 px from right edge, not clipped; F042/F058 and F026/F167 contacts alike; blade thin at F042-046, F094-097
覆核後改動：docs/design/mascot-3d-opus/gaming/swordsman-v9-final/hd/fast.py, docs/design/mascot-3d-opus/gaming/swordsman-v9-final/hd/fast2.py, docs/design/mascot-3d-opus/gaming/swordsman-v9-final/hd/loop-616-fast.webp, docs/design/mascot-3d-opus/gaming/swordsman-v9-final/hd/loop-616-fast2.webp, docs/design/mascot-3d-opus/gaming/swordsman-v9-final/hd/loop-hd-fast.webp, docs/design/mascot-3d-opus/gaming/swordsman-v9-final/hd/loop-hd-fast2.webp

漏步：無

<!-- metrics: {"v": 1, "use": "3d", "size": "medium", "lean": "none", "rounds": 2, "launches": 3, "authors": {"gpt-6.3-astra": {"rounds": 2, "failed_checks": 3, "high": 4, "medium": 3, "low": 3}}} -->
