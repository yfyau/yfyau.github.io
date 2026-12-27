# 2026-12-26-gaming-seven-parry-3d-v6
目標：3D seven-parry loop following the owner-approved 2D flow v6 (two guards, larger attacker, steady bee)
怎樣算做對（動手前寫）：
1. 3D loop follows flow v6: same seven cuts, order and rhythm; blade-up high guard for cuts 1,2,3,7 and sloped guard for 4,5,6; hands stay beside the face at original arm length; bee body steady
2. Bee left, attacker right; bee is about 85 percent of the attacker's height; face stays calm and focused; held ending and clean loop seam
3. Every frame passes: each of the seven cuts meets the bee blade, no blade crosses the other outside contacts, no blade enters head or body, wings unchanged, base and blockout blends unchanged

錯誤（甚麼、誰發現、點修）：第 4、5、6 下兩把刀喺畫面疊埋（Claude 覆核，high），改刀路加交叉角檢查；第 5 下 F72 刀向下翻、第 6 下對手把刀插入自己對腳（覆核指出，主 session 抽格／寫手 3D 量度確認），第二輪修正。
停下原因：三項條件通過、覆核冇 high；餘下中低項（對手跣腳、跳斬唔明顯、轉招急、第 7 下前蜜蜂刀一格好幼）交擁有者揀。

## 擁有者
收貨：　　介入次數（更正引擎數字）：　　備註：
收貨後才發現的缺陷：

## 引擎紀錄（自動）
開始 2026-12-26 17:42:00 6db1143f　結束 2026-12-26 18:24:01 35fd3599
修正輪 2｜啟動 1｜擁有者訊息 0｜指令失敗 1｜Codex token 0

| 時間 | 步驟 | 結果 | tree |
|---|---|---|---|
| 17:42:08 | 檢查 1,2,3 | skip | 6db1143f |
| 18:05:34 | 檢查 1,2,3 | skip | c927c94a |
| 18:07:40 | 覆核（Claude Opus agent） | findings | c927c94a |
| 18:07:40 | 檢查 1 | fail | c927c94a |
| 18:18:01 | 檢查 1,2,3 | skip | c26b371a |
| 18:19:12 | 覆核（Claude Opus agent (re-review)） | findings | c26b371a |
| 18:19:12 | 檢查 1 | fail | c26b371a |
| 18:23:34 | 檢查 1 | pass | 35fd3599 |
| 18:23:34 | 檢查 2 | pass | 35fd3599 |
| 18:23:34 | 檢查 3 | pass | 35fd3599 |
| 18:24:01 | 覆核（Claude Opus agent (narrow re-check)） | findings | 35fd3599 |

覆核發現：
- [high] Cuts 4-6 do not read as parries (F66-67, F73-74, F80-81): attacker blade lies almost parallel on the bee blade in screen projection, merging into one shape; flow v6 crosses at about 16-27 degrees. Cause: build.py rides table.
- [high] Because of that overlap, sweep, circling cut and thrust end in nearly the same picture (F66, F73, F80); the thrust barely advances F78-F79 then jumps F79-F80.
- [medium] Bee guard pops between low and high in one exposure (F13-14, F42-43, F106-107, F128-129), about 36 degrees in 50 ms; check.py has no blade-angle speed limit.
- [medium] Attacker feet slide together with fixed spread; no step, plant or weight transfer.
- [medium] Attacker blade seems to vanish end-on F42-44 and F62-64 (per-frame overrides in enemy()).
- [medium] Attacker blade passes visually over the bee face F65, F68, F75, F82.
- [medium] Jump before cut 7 barely reads (feet rise about 13 px, no crouch or landing).
- [medium] check.py does not fully prove criterion 3: no blend hash test, body collision omits arms/legs/wings/clothing and attacker body, no on-screen crossing test, no height or guard-type assertion.
- [low] Bee height about 82 percent of attacker versus target 85.
- [low] Small flow differences: no dip to ready between cuts 1-3; final lowered enemy blade foreshortened to a stub.
- [low] Contacts at F18,28,39,66,73,80,112 match flow beats; high-guard contacts are clear X crossings; no visible seam jump.
- [medium] Cut 5 loses its downward arc F71-73: F72 is a short stub pointing down, reads as a stab (confirmed by main on extracted frames; breaks criterion 1).
- [medium] Attacker blade appears to clip own front knee F79-80 (image judgement; no check for it).
- [medium] Attacker links still snap at F61-62, F68-69, F81-82 (hand-set frames).
- [medium] check.py gaps: end-on and face tests cover only listed frames; no blade turn speed or minimum width; blend files not compared; blade vs bee arms/hands/wings untested.
- [low] Both earlier highs resolved; cuts 4-6 read as three different parries.
- [low] Bee blade turns to a 1-2 px hairline for one frame on guard rolls; pupils clear.
- [low] Unchanged: attacker feet slide, small jump before cut 7, bee height 82 percent.
- [low] F72 flip resolved; F72 to F73 is still a large step (about 75 degrees) but reads as a fast chop.
- [low] Knee clipping at F77-80 resolved; check.py now tests attacker blade against his legs (F81 not included).
- [low] README.md not updated for round 2.
- [medium] Carried over: blade snaps F68-69 and F81-82, attacker foot sliding, check.py does not compare base and blockout blends (main compared hashes by hand: unchanged).

漏步：無

<!-- metrics: {"v": 1, "use": "3d", "size": "medium", "lean": "none", "rounds": 2, "launches": 1, "authors": {"Astra xhigh": {"rounds": 2, "failed_checks": 2, "high": 2, "medium": 11, "low": 9}}} -->
