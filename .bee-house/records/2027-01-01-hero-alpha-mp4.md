# 2027-01-01-hero-alpha-mp4
目標：Homepage hero loop: replace the animated WebP with a packed-alpha MP4 drawn by WebGL, locally only (no commit, no deploy)
怎樣算做對（動手前寫）：
1. The homepage hero plays the packed-alpha MP4 through WebGL with all 90 poses, looking like the comparison the owner saw, with no ghosting or jump when it replaces the still; only one hero animation file is downloaded
2. Reduced motion never requests the MP4; no WebGL, decode error, context loss or refused play leaves the still; drawing pauses offscreen and in a hidden tab
3. Lint and verify pass; browser walk at 390 and 1440 passes with no console errors or overflow and first-screen download at most 1.0 MB
4. site_videos.py rebuilds the MP4 from the v9 frames matching the approved encode, and the coding still stays byte-identical
5. Checked on a real iPhone or Safari

錯誤（甚麼、誰發現、點修）：HeroLoop.js 只檢查到第一格成功為止，之後畫唔出可能空白或定格（Codex 覆核，high）；Opus 先用 4 個失敗測試重現再修，之後恢復後第一格同每 25 格檢查一次。未修（兩個 medium，Codex 第二次覆核）：(a) 畫面仲可見時 play() 嘅 AbortError 一律略過，動畫可能定格；(b) 清理後排緊隊嘅 IntersectionObserver callback 可能重新啟動播放。
停下原因：條件 1-4 通過；條件 5（iPhone/Safari 實機）冇得試，skip。冇 commit、冇上線，等擁有者睇本機版。播放途中畫圖失敗，最多約一秒先換返靜圖。public/v2/mascot/bee-coding-loop.webp 已冇用但未刪。

## 擁有者
收貨：「咁直接deploy啦」（2027-01-01，上線指示）　　介入次數（更正引擎數字）：　　備註：
收貨後才發現的缺陷：

## 引擎紀錄（自動）
開始 2027-01-01 00:00:50 eee1bfd9　結束 2027-01-01 00:35:05 b6262201
修正輪 1｜啟動 3｜擁有者訊息 0｜指令失敗 1｜Codex token 236770

| 時間 | 步驟 | 結果 | tree |
|---|---|---|---|
| 00:22:11 | 檢查 1,2,3 | pass | d3305ff7 |
| 00:23:02 | 檢查 4 | pass | d3305ff7 |
| 00:23:02 | 檢查 5 | skip | d3305ff7 |
| 00:23:35 | 覆核 | findings | d3305ff7 |
| 00:23:45 | 檢查 2 | fail | d3305ff7 |
| 00:33:40 | 檢查 1,2,3 | pass | b6262201 |
| 00:34:30 | 檢查 4 | pass | b6262201 |
| 00:34:30 | 檢查 5 | skip | b6262201 |
| 00:34:55 | 覆核 | findings | b6262201 |

覆核發現：
- [high] src/v2/HeroLoop.js:96 — WebGL errors and empty video texture uploads are checked only until the first successful frame. A subsequent failed upload, including an empty texture after playback resumes, can leave a blank or frozen canvas visible with the still hidden. Detect rendering failures after readiness and restore the still.
- [medium] src/v2/HeroLoop.js:118 — Every AbortError from play() is ignored, even when the player has not requested a pause. If playback is aborted while the hero remains visible, running stays true and the player neither retries nor restores the still. Ignore only rejections belonging to an intentionally interrupted playback attempt.
- [medium] src/v2/HeroLoop.js:130 — An IntersectionObserver notification queued before cleanup can still run after disconnect(). Because update() does not check disposed, a late intersecting notification can restart playback and schedule drawing on the detached video and released context. Guard the observer callback and drawing loop against disposal.
- [medium] src/v2/HeroLoop.js:130 — Every AbortError is still ignored, including one from the current play attempt while the hero remains visible. If playback aborts after the canvas has been revealed, the still stays hidden and the animation freezes. Track playback attempts and ignore only rejections from attempts superseded by a pause or cleanup.
- [medium] src/v2/HeroLoop.js:142 — A queued IntersectionObserver callback can still run after cleanup. An intersecting entry sets onScreen back to true and calls update(), restarting playback and scheduling draws against the detached video and released context. Guard the callback or update() against disposed instances.

漏步：無

<!-- metrics: {"v": 1, "use": "frontend", "size": "medium", "lean": "none", "rounds": 1, "launches": 3, "authors": {"Claude Opus 5.6 High": {"rounds": 1, "failed_checks": 1, "high": 1, "medium": 4, "low": 0}}} -->
