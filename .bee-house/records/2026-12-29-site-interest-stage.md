# 2026-12-29-site-interest-stage
目標：Show the interest animations large: tabs in a row, art above text, card at about 80 percent of the approved mock
怎樣算做對（動手前寫）：
1. Desktop: tabs in one row, art about 800px wide above heading and copy; Boss fights uses a wide 4:3 loop and still without padded sky; flying bee untouched
2. Coffee and Snowboard not cropped and without visible side bars that clash; phone 390 fine, no horizontal overflow, tab switching and reduced motion work
3. Loop files under 3.5 MB and npm run verify passes

錯誤（甚麼、誰發現、點修）：闊版出咗 924x720 而唔係條件寫嘅 4:3（覆核者發現，改 924x693）。覆核中等、冇修：手機用鍵盤喺展開咗嘅頂欄撳導航，--v2-header-offset 仍係收起高度，區塊頂部有約 3.6rem 喺頂欄後面（覆核者發現，留畀擁有者決定）。
停下原因：完成標準已達到；未 commit、未部署，等擁有者睇。

## 擁有者
收貨：「上線」（2026-12-29）　介入次數（更正引擎數字）：　　備註：
收貨後才發現的缺陷：

## 引擎紀錄（自動）
開始 2026-12-29 14:29:37 02354923　結束 2026-12-29 14:54:42 195314a8
修正輪 1｜啟動 2｜擁有者訊息 2｜指令失敗 1｜Codex token 342306

| 時間 | 步驟 | 結果 | tree |
|---|---|---|---|
| 14:34:48 | 檢查 1,2,3 | skip | 85836b51 |
| 14:34:55 | 檢查 1,2,3 | skip | 5b8c9caf |
| 14:50:58 | 檢查 1 | pass | cf8b0f39 |
| 14:50:58 | 檢查 2 | pass | cf8b0f39 |
| 14:50:58 | 檢查 3 | pass | cf8b0f39 |
| 14:51:33 | 覆核 | findings | cf8b0f39 |
| 14:51:51 | 檢查 1 | fail | cf8b0f39 |
| 14:54:03 | 檢查 1 | pass | 195314a8 |
| 14:54:03 | 檢查 2 | pass | 195314a8 |
| 14:54:03 | 檢查 3 | pass | 195314a8 |
| 14:54:37 | 覆核 | clean | 195314a8 |

覆核發現：
- [medium] docs/design/mascot-3d-opus/site_loops.py:6 — The exported Boss fights loop and still are 924×720 (77:60), which fails the explicit 4:3 requirement. Use 960×720 or another exact 4:3 size, and update the matching CSS aspect ratio and image dimensions while preserving the scene without padded sky.
- [medium] src/v2/PortfolioV2.js:360 — The phone header changes its sticky top from -3.6rem to 0 when keyboard focus enters it, but the offset is recalculated only on initialization and resize. Changing top does not trigger ResizeObserver, so --v2-header-offset can remain stale by 3.6rem. Recalculate on focus transitions as well, including when focus leaves the header.

漏步：無

<!-- metrics: {"v": 1, "use": "frontend", "size": "small", "lean": "claude", "rounds": 1, "launches": 2, "authors": {"claude-sonnet-5-6 medium": {"rounds": 1, "failed_checks": 1, "high": 0, "medium": 2, "low": 0}}} -->
