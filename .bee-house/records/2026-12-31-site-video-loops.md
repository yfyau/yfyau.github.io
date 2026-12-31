# 2026-12-31-site-video-loops
目標：Serve the owner-accepted smaller animations and load interest loops only near the viewport; local only, no deploy, no commit
怎樣算做對（動手前寫）：
1. public/v2/mascot holds the three accepted MP4s and the accepted coding WebP, byte-identical to the compared files; the pipeline to rebuild them is in docs/design/mascot-3d-opus; old interest loop WebPs are not deleted
2. On the built site no interest loop or video is requested before the interest card is near the viewport, and first-screen transfer is at most 1.0 MB at 390 and 1440 wide
3. Selected interest video autoplays muted, inline and loops; tab crossfade still works; reduced motion requests stills only; a failed or blocked video falls back to a still or the avatar without a blank card
4. npm run verify and npm run lint pass, and a browser walk at 390 and 1440 shows no console errors, horizontal overflow or broken media; tests are updated without weakening what they assert

錯誤（甚麼、誰發現、點修）：靜圖喺 React 掛上事件之前載入失敗會令卡片空白（寫手發現，已修並有瀏覽器檢查）；最後檢查第一次失敗，因為 Main 嘅腳本用咗系統 Node 21 起預覽伺服器（Main 發現，改用 Node 24 重跑通過，網站冇改）；覆核兩項 medium 冇修，理由見 decisions。
停下原因：四項完成條件通過；未部署、未 commit，等擁有者。

## 擁有者
收貨：「上線」（2026-12-31）　　介入次數（更正引擎數字）：　　備註：
收貨後才發現的缺陷：

## 引擎紀錄（自動）
開始 2026-12-31 10:15:35 f00fb374　結束 2026-12-31 10:37:18 10ed6472
修正輪 0｜啟動 2｜擁有者訊息 1｜指令失敗 1｜Codex token 0

| 時間 | 步驟 | 結果 | tree |
|---|---|---|---|
| 10:34:59 | 檢查 2,3,4 | fail | 10ed6472 |
| 10:37:04 | 檢查 2,3,4 | pass | 10ed6472 |
| 10:37:12 | 檢查 1 | pass | 10ed6472 |
| 10:37:13 | 覆核（gpt-6.3-astra medium） | findings | 10ed6472 |

覆核發現：
- [medium] src/v2/PortfolioV2.js:367–369：瀏覽器唔支援 IntersectionObserver 時，頁面一載入就會將 interestNear 設為 true。即使興趣卡仍然遠離畫面，亦會立即請求咖啡 MP4，違反延遲載入要求。
- [medium] src/v2/PortfolioV2.js:676：如果靜態 WebP 載入失敗，但對應 MP4 正常，切換至頭像後就會阻止影片掛載，甚至移除已經播放緊嘅影片。用戶會一直見到頭像，無法播放原本可用嘅影片。

漏步：無

<!-- metrics: {"v": 1, "use": "frontend", "size": "medium", "lean": "claude", "rounds": 0, "launches": 2, "authors": {"Opus 5.6 high": {"rounds": 0, "failed_checks": 1, "high": 0, "medium": 2, "low": 0}}} -->
