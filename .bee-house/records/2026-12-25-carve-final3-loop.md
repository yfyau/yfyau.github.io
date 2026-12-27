# 2026-12-25-carve-final3-loop
目標：Render the 4 s carve loop with the plaid jacket and the four fixes from the approved final3 stills
怎樣算做對（動手前寫）：
1. 80-frame 20 fps 4 s webp and MP4 with no jump, pop, visible clipping or cropping
2. Frames match the approved final3 stills; plaid does not swim and the sleeve seam is clean
3. carve_ride_check.py passes on the delivered scene without loosening limits to hide a visible defect
4. final/ and final2/ unchanged

錯誤（甚麼、誰發現、點修）：無中或高等問題。low（Astra／Opus）：f10 一個格角略粗、f24 近翼比靜圖高、f24-32 板身偏向鏡頭、板面少量雪粒、撐地手掌根離雪 0.04-0.05。過程中一次 task.py check 同背景 check 同時跑撞到 snapshot index lock，重跑即可。
停下原因：四項完成條件通過，交付等擁有者收貨。

## 擁有者
收貨：　　介入次數（更正引擎數字）：　　備註：
收貨後才發現的缺陷：

## 引擎紀錄（自動）
開始 2026-12-25 14:47:08 b142d497　結束 2026-12-25 16:17:50 2f8bbcd3
修正輪 0｜啟動 1｜擁有者訊息 0｜指令失敗 1｜Codex token 0

| 時間 | 步驟 | 結果 | tree |
|---|---|---|---|
| 14:47:09 | 檢查 1,2,3,4 | skip | b142d497 |
| 16:09:55 | 檢查 4 | pass | 2f8bbcd3 |
| 16:09:56 | 檢查 1,2 | skip | 2f8bbcd3 |
| 16:11:58 | 覆核（gpt-6.3-astra low） | findings | 2f8bbcd3 |
| 16:11:58 | 檢查 1,2 | pass | 2f8bbcd3 |
| 16:12:02 | 檢查 3 | skip | 2f8bbcd3 |
| 16:17:43 | 檢查 3 | pass | 2f8bbcd3 |
| 16:17:50 | 檢查 3 | pass | 2f8bbcd3 |

覆核發現：
- [low] Slightly rough check corner near f10; near wing sits higher at f24 than the approved still
- [low] Board nearly end-on at f24-32 (approved pose)
- [low] Deck snow grains and planted-hand heel gap, visually unobtrusive, disclosed in README

漏步：無

<!-- metrics: {"v": 1, "use": "3d", "size": "medium", "lean": "none", "rounds": 0, "launches": 1, "authors": {"Claude Opus 5.6": {"rounds": 0, "failed_checks": 0, "high": 0, "medium": 0, "low": 3}}} -->
