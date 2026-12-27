# 2026-12-27-site-interest-loops
目標：Show the three new bee animations in the homepage off-duty section
怎樣算做對（動手前寫）：
1. Snowboard, Boss fights and Coffee each show the matching new loop, no character or blade cropped, at 390 and 1440 widths, with no horizontal overflow and tab switching working
2. With reduced motion each shows a still; only the selected interest's animation is downloaded; each loop file is under 3.5 MB
3. npm run verify passes

錯誤（甚麼、誰發現、點修）：兩個舊測試仍然要求原本嘅 alt 字眼，npm run verify 發現；改 alt 文字保留 snowboarding 同 pouring coffee。覆核無發現。
停下原因：完成標準已達到；未 commit、未部署，等擁有者睇。

## 擁有者
收貨：　　介入次數（更正引擎數字）：　　備註：
收貨後才發現的缺陷：

## 引擎紀錄（自動）
開始 2026-12-27 16:29:25 88043017　結束 2026-12-27 16:34:26 4b546aa3
修正輪 2｜啟動 1｜擁有者訊息 0｜指令失敗 1｜Codex token 133994

| 時間 | 步驟 | 結果 | tree |
|---|---|---|---|
| 16:31:47 | 檢查 3 | fail | 4f8a40ac |
| 16:32:08 | 檢查 3 | fail | c7157291 |
| 16:32:30 | 檢查 3 | pass | 4b546aa3 |
| 16:33:56 | 檢查 1 | pass | 4b546aa3 |
| 16:33:56 | 檢查 2 | pass | 4b546aa3 |
| 16:34:21 | 覆核 | clean | 4b546aa3 |

覆核發現：
（冇）

漏步：無

<!-- metrics: {"v": 1, "use": "frontend", "size": "small", "lean": "none", "rounds": 2, "launches": 1, "authors": {"claude-sonnet-5-6 medium": {"rounds": 2, "failed_checks": 2, "high": 0, "medium": 0, "low": 0}}} -->
