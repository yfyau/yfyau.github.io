# 2027-01-01-hero-loop-fallbacks
目標：Fix the two medium findings in HeroLoop.js and say in the console why the still stays
怎樣算做對（動手前寫）：
1. An AbortError from the current play attempt no longer leaves a frozen canvas, and nothing restarts after cleanup
2. Each fallback to the still logs one console warning naming the reason
3. Lint, tests and browser walk pass

錯誤（甚麼、誰發現、點修）：play() 的 AbortError 一律略過、清理後嘅 IntersectionObserver callback 可重啟播放（Codex 覆核，medium）；擁有者要求修，Opus 先寫失敗測試再修，並加停喺靜圖嘅原因紀錄。未修（low，Codex）：恢復播放後 waitingFor 冇重設，警告原因可能唔準。
停下原因：三項通過。擁有者喺自己部機見唔到動畫，推測係 iPhone，未證實；iPhone/Safari 實機未試。

## 擁有者
收貨：「咁直接deploy啦」（2027-01-01，上線指示）　　介入次數（更正引擎數字）：　　備註：
收貨後才發現的缺陷：

## 引擎紀錄（自動）
開始 2027-01-01 15:29:21 c206faa4　結束 2027-01-01 15:41:56 949068d5
修正輪 0｜啟動 1｜擁有者訊息 1｜指令失敗 1｜Codex token 108855

| 時間 | 步驟 | 結果 | tree |
|---|---|---|---|
| 15:31:13 | 檢查 1,2,3 | skip | 082132ff |
| 15:41:17 | 檢查 1,2,3 | pass | 949068d5 |
| 15:41:47 | 覆核 | findings | 949068d5 |

覆核發現：
- [low] src/v2/HeroLoop.js:170 — Resuming playback resets the warning timer but leaves `waitingFor` unchanged. If an empty frame was observed before pausing and no frames arrive after resuming, the warning incorrectly reports an empty picture for the new ten-second interval. Reset `waitingFor` to `"no video frame"` on each start.

漏步：無

<!-- metrics: {"v": 1, "use": "frontend", "size": "small", "lean": "none", "rounds": 0, "launches": 1, "authors": {"Claude Opus 5.6 Medium": {"rounds": 0, "failed_checks": 0, "high": 0, "medium": 0, "low": 1}}} -->
