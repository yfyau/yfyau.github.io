# 2026-12-29-cache-cleanup
目標：Delete outdated render/check caches without losing sources or current outputs
怎樣算做對（動手前寫）：
1. Only regenerable, superseded files are deleted: no git-tracked file, script, json, md, record, .blend or current-version frame
2. site_loops.py still reproduces the published loops byte for byte after cleanup
3. Space freed and what was kept are reported

錯誤（甚麼、誰發現、點修）：清單 script 首次用了舊版 Python 沒有的 isjunction，Main 發現後改用檔案屬性判斷，當時未刪任何檔。
停下原因：清理完成。

## 擁有者
收貨：　　介入次數（更正引擎數字）：　　備註：
收貨後才發現的缺陷：

## 引擎紀錄（自動）
開始 2026-12-29 20:38:56 a6b54550　結束 2026-12-29 20:40:23 3ecddcbd
修正輪 0｜啟動 0｜擁有者訊息 0｜指令失敗 2｜Codex token 0

| 時間 | 步驟 | 結果 | tree |
|---|---|---|---|
| 20:40:22 | 檢查 1 | pass | 3ecddcbd |
| 20:40:22 | 檢查 2 | pass | 3ecddcbd |
| 20:40:22 | 檢查 3 | pass | 3ecddcbd |
| 20:40:23 | 覆核 | skip | 3ecddcbd |

覆核發現：
（冇）

漏步：無

<!-- metrics: {"v": 1, "use": "chores", "size": "small", "lean": "claude", "rounds": 0, "launches": 0, "authors": {"Claude Sonnet 5.6": {"rounds": 0, "failed_checks": 0, "high": 0, "medium": 0, "low": 0}}} -->
