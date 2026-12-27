# 2026-12-26-gaming-seven-parry-v4
目標：Seven-parry gaming loop v4: no blade-through-blade between hits, bee sword 20% shorter, bee bigger
怎樣算做對（動手前寫）：
1. Bee and attacker blades never cross or touch outside the seven hit windows, over all frames including the loop seam, proven by a geometric check that also covers the blade tips and by looking at the frames
2. Bee sword is 20 percent shorter than v3 relative to the bee, and the bee appears visibly bigger on screen than v3; it still flicks up to meet all seven hits, two-hand grip intact
3. An animated loop and contact sheet are rendered, looked at frame by frame, with no new clipping, cropping or odd poses; base model files unchanged

錯誤（甚麼、誰發現、點修）：(1) F59 蜜蜂刀尖由對手刀後凸出，check 將壓刀段當接觸跳過；Main 睇圖發現，Astra 改軌跡兼加接觸段斷言。(2) 畫面加闊令蜜蜂按闊度只大約 3%；Claude 覆核發現，拉近走位、裁闊度。(3) 撞擊白光似穿刀；Claude 覆核同 Main 發現，換細閃光。(4) 拉近後對手後手陷入身；Claude 覆核發現，改手位兼加遮擋檢查。
停下原因：三條完成標準通過，第三次覆核只剩 low（刀尖接觸、F59 餘光、F60 火星、刀邊鋸齒）；等擁有者睇。

## 擁有者
收貨：　　介入次數（更正引擎數字）：　　備註：
收貨後才發現的缺陷：

## 引擎紀錄（自動）
開始 2026-12-26 10:42:50 647b3b3f　結束 2026-12-26 11:31:16 f82f09c6
修正輪 3｜啟動 1｜擁有者訊息 0｜指令失敗 6｜Codex token 0

| 時間 | 步驟 | 結果 | tree |
|---|---|---|---|
| 10:42:59 | 檢查 1,2,3 | skip | 647b3b3f |
| 10:57:09 | 檢查 1 | pass | 494145d7 |
| 10:57:21 | 檢查 1 | fail | 494145d7 |
| 10:57:26 | 檢查 2,3 | skip | 494145d7 |
| 11:03:57 | 檢查 1 | pass | dad314d3 |
| 11:05:20 | 覆核（claude opus (read-only agent)） | findings | dad314d3 |
| 11:05:20 | 檢查 2 | fail | dad314d3 |
| 11:05:20 | 檢查 1 | fail | dad314d3 |
| 11:05:24 | 檢查 3 | skip | dad314d3 |
| 11:16:35 | 檢查 1 | pass | 441d9c04 |
| 11:16:49 | 檢查 2 | pass | 441d9c04 |
| 11:16:49 | 檢查 3 | pass | 441d9c04 |
| 11:18:01 | 覆核（claude opus (read-only agent, second pass)） | findings | 441d9c04 |
| 11:18:01 | 檢查 3 | fail | 441d9c04 |
| 11:30:31 | 檢查 1 | pass | f82f09c6 |
| 11:30:38 | 檢查 2 | pass | f82f09c6 |
| 11:30:38 | 檢查 3 | pass | f82f09c6 |
| 11:31:11 | 覆核（claude opus (read-only agent, third pass)） | findings | f82f09c6 |

覆核發現：
- [medium] Bee is only about 3% larger relative to frame WIDTH. F00 height is 271 px of 768 wide in v3 and 315 px of 864 wide in v4 (35.3% -> 36.5%). The 16-17% gain holds only at equal display height. The attacker grew by the same amount (303 -> 351 px), so bee:attacker is unchanged (0.89 -> 0.90). If shown in a fixed-width slot, the owner may not see a bigger bee.
- [medium] White flash rays at impact look like the bee's blade passing through. At F12 and F20 a hard white ray leaves the contact point up and to the right, roughly continuing the bee's blade beyond the attacker's blade. At F57 a long white ray crosses both blades as an X. The blades themselves do not cross, but this resembles the fault the owner asked to remove, for one frame each. Suggest shortening the white rays, recolouring them, or aiming them away from the bee's blade line.
- [low] Every contact is on the extreme tip of the bee's blade (F12,20,29,36,42,48,57-59), so the parries read as tip touches rather than blocks with the blade. All seven still connect.
- [low] F34: attacker's blade tip is about 3 px from the bee's right antenna ball. F35 and F36 are also close. No overlap, but it looks like a near-poke.
- [low] F59: blades are still touching lower down, but the residual glow stays at the old contact point about 50 px up and to the left, detached from the blades.
- [low] The attacker's blade has a stair-stepped white edge on diagonal poses (e.g. F00, F13, F30, F60). Probably the rough render; recheck in the final render.
- [high] New clipping: the attacker's rear hand and grip sink into his own torso on wind-up frames. At F34 the rear hand is gone and the forearm is swallowed by the chest, so he appears to hold the sword one-handed. At F46 only a small skin-coloured speck of the hand shows through the chest. F18 and F33 are partly buried. The earlier v4 (864 wide) showed both hands in these poses, so this came in with the closer staging. It breaks criterion 3; each case lasts about 1 frame (50 ms) and is dark on dark, so it is less obvious at full speed.
- [medium] F46: the attacker's far elbow jumps up beside his chest for a single frame. It is below the hands at F45 and back below at F47. Reads as an arm glitch; same wind-up as the F46 hand clipping, so probably one fix.
- [low] F34: attacker's blade tip is still only about 2-3 px from the bee's right antenna ball; F35 and F36 are also close. No overlap, but it looks like a near-poke.
- [low] All seven contacts are on the extreme tip of the bee's blade, so the parries read as tip touches rather than blocks. All seven still connect.
- [low] F59: the residual glow stays at the old contact point, up and to the left of where the blades now touch.
- [low] The attacker's blade has a stair-stepped white edge on diagonal poses (e.g. F00, F13, F30, F60). Probably the rough render; recheck in the final render.
- [low] All seven contacts are on the extreme tip of the bee's blade, so the parries read as tip touches rather than blocks. All seven still connect.
- [low] F59: the residual glow stays at the old contact point, up and to the left of where the blades now touch.
- [low] F60: a few red ember specks sit over the attacker's masked face and hat for one frame, reading briefly as marks on his face. Already present in the previous render, not reported then.
- [low] The attacker's blade has a stair-stepped white edge on diagonal poses (e.g. F00, F13, F30, F60). Probably the rough render; recheck in the final render.

漏步：無

<!-- metrics: {"v": 1, "use": "3d", "size": "medium", "lean": "none", "rounds": 3, "launches": 1, "authors": {"gpt-6.3-astra xhigh": {"rounds": 3, "failed_checks": 4, "high": 1, "medium": 3, "low": 12}}} -->
