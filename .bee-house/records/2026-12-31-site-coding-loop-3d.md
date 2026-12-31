# 2026-12-31-site-coding-loop-3d
目標：Put the owner-accepted v9 coding scene on the homepage (HD transparent still and loop), local only, no deploy, no commit
怎樣算做對（動手前寫）：
1. public/v2/mascot coding still and loop are the v9 scene with alpha, same motion and timing as the accepted preview, framed like the old picture in the hero
2. First-screen transfer on the built site stays at or below 1.0 MB at 390 and 1440 wide; reduced motion shows the still only
3. npm run lint and verify pass in a clean checkout; browser check at 390 and 1440 shows no errors, overflow, fringe or jump between still and loop; rebuild pipeline updated

錯誤（甚麼、誰發現、點修）：陰影有淡圈、手套有污點（寫手發現，出版前已修）。
停下原因：本機已換好，等擁有者睇同批上線；頭部移動分 16 格、重建依賴本機未追蹤檔案，列俾擁有者。

## 擁有者
收貨：「commit 同上線」（2026-12-31）　　介入次數（更正引擎數字）：　　備註：
收貨後才發現的缺陷：

## 引擎紀錄（自動）
開始 2026-12-31 17:00:49 a9edf3cc　結束 2026-12-31 18:20:44 da416ce3
修正輪 0｜啟動 1｜擁有者訊息 0｜指令失敗 1｜Codex token 0

| 時間 | 步驟 | 結果 | tree |
|---|---|---|---|
| 18:11:54 | 檢查 2,3 | pass | da416ce3 |
| 18:20:44 | 覆核（Sonnet 5.6 high (different model, same company)） | findings | da416ce3 |
| 18:20:44 | 檢查 1 | skip | da416ce3 |

覆核發現：
- [medium] Head and antenna drift held in 16 poses instead of 90, so motion differs slightly from the accepted preview
- [medium] Rebuild depends on 134 MB of untracked HD frames and blend files on this machine; checksum pins PNG bytes that include render metadata
- [low] Slight sharpness change at the loop wrap

漏步：無

<!-- metrics: {"v": 1, "use": "3d", "size": "medium", "lean": "claude", "rounds": 0, "launches": 1, "authors": {"claude-opus-5-6 high": {"rounds": 0, "failed_checks": 0, "high": 0, "medium": 2, "low": 1}}} -->
