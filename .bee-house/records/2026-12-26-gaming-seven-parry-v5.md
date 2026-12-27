# 2026-12-26-gaming-seven-parry-v5
目標：Seven-parry loop v5: hard blocks with the blade, taller bee, shorter bee sword and hilt
怎樣算做對（動手前寫）：
1. At all seven hits the bee blocks with the body of its blade (contact point well below the tip), blades touch on the surface without penetrating, bee blade reads in front; outside hit windows the blades never cross, seam included
2. Bee is visibly taller than v4 relative to the attacker and the frame; bee sword about 10 percent shorter overall and hilt about 20 percent shorter than v4 relative to the bee, two-hand grip and arms still read correctly
3. Loop and sheet rendered and looked at frame by frame with no new clipping, cropping or odd poses; base model files unchanged

錯誤（甚麼、誰發現、點修）：(1) 第一版七下撞刀似同一招；Claude 覆核同 Main 發現，改做撞刀靜圖，擁有者睇唔明，改做 HTML 流程示意（擁有者三輪意見後通過）。(2) 3D 版橫劈一格鏡像反轉、撞完似穿刀（兩次同類）、手彈後再彈返；Claude 覆核發現，加掃刀過程、手只行一個方向、加「換邊要繞過刀尖」通用檢查。
停下原因：三條完成標準通過；覆核冇 high，剩 1 medium（第 4 下 F52-53 睇落似短劈多過平掃，屬判斷題，畀擁有者決定）同 2 low。

## 擁有者
收貨：　　介入次數（更正引擎數字）：　　備註：
收貨後才發現的缺陷：

## 引擎紀錄（自動）
開始 2026-12-26 11:42:08 f82f09c6　結束 2026-12-26 14:26:44 6db1143f
修正輪 4｜啟動 3｜擁有者訊息 7｜指令失敗 0｜Codex token 0

| 時間 | 步驟 | 結果 | tree |
|---|---|---|---|
| 11:42:14 | 檢查 1,2,3 | skip | f82f09c6 |
| 11:43:59 | 檢查 1,2,3 | skip | b6bea67e |
| 11:46:49 | 檢查 1,2,3 | skip | 30d326a1 |
| 12:10:06 | 檢查 1 | pass | 99cde52d |
| 12:11:39 | 覆核（claude opus (read-only agent)） | findings | 99cde52d |
| 12:11:39 | 檢查 1 | fail | 99cde52d |
| 12:11:39 | 檢查 2,3 | skip | 99cde52d |
| 12:23:23 | 檢查 1,2,3 | skip | 99cde52d |
| 12:26:57 | 檢查 1,2,3 | skip | 99cde52d |
| 12:33:25 | 檢查 1,2,3 | skip | 99cde52d |
| 12:58:27 | 檢查 1,2,3 | skip | 99cde52d |
| 13:01:37 | 檢查 1,2,3 | skip | 99cde52d |
| 13:14:07 | 檢查 1,2,3 | skip | 99cde52d |
| 13:40:08 | 檢查 1 | pass | f20230db |
| 13:41:16 | 覆核（claude opus (read-only agent)） | findings | f20230db |
| 13:41:16 | 檢查 1 | fail | f20230db |
| 13:41:17 | 檢查 2,3 | skip | f20230db |
| 13:59:17 | 檢查 1 | pass | e9d4a3a9 |
| 13:59:24 | 檢查 2,3 | skip | e9d4a3a9 |
| 14:00:03 | 覆核（claude opus (read-only agent, second pass)） | findings | e9d4a3a9 |
| 14:00:04 | 檢查 3 | fail | e9d4a3a9 |
| 14:00:04 | 檢查 1,2 | skip | e9d4a3a9 |
| 14:13:24 | 檢查 1 | pass | 1a321246 |
| 14:13:30 | 檢查 2 | pass | 1a321246 |
| 14:13:30 | 檢查 3 | pass | 1a321246 |
| 14:14:32 | 覆核（claude opus (read-only agent, third pass)） | findings | 1a321246 |
| 14:14:33 | 檢查 1 | fail | 1a321246 |
| 14:14:33 | 檢查 2,3 | skip | 1a321246 |
| 14:26:00 | 檢查 1 | pass | 6db1143f |
| 14:26:09 | 檢查 2 | pass | 6db1143f |
| 14:26:09 | 檢查 3 | pass | 6db1143f |
| 14:26:43 | 覆核（claude opus (read-only agent, fourth pass)） | findings | 6db1143f |

覆核發現：
- [high] Seven attacks read as about three. At impact the attacker is in nearly one pose: arms out at chest height, blade within roughly 15 degrees of horizontal, tip toward the bee (F12, F20, F29, F36, F42, F48, F57). Overlaying frames shows F17 = F45 and F20 = F48 (kesa vs yoko-men), F9 = F54 and F12 = F57 (shomen twice), almost line for line. No diagonal path is visible for the kesa and no lateral path for the yoko-men. Owner's 'attacks look weird, follow kendo' is not met. Give each cut its own impact blade angle, hand height and path.
- [high] The tsuki (F40-F42) is not a thrust and the do (F33-F36) is not a side cut. Both start with the tip raised about 25-35 degrees and drop it a little in one frame; F35 and F41 are nearly the same pose. In the tsuki the hands barely move forward and the tip swings down across the bee's blade instead of driving along its own axis. The do has no chamber to the side, and its blade stays tip-up and in front of the body rather than travelling flat to the torso. Neither is recognisable without the caption.
- [high] The rising cut lands with the back of the blade. In F27-F29 the white cutting edge faces down while the blade travels up, so the mune hits the bee's sword at F29. For kiriage the edge must be turned up. The path is also only a lift to horizontal that drops straight back at F30. Anyone who knows kendo will see it as wrong.
- [high] Seven parries read as one held guard. The bee's hands stay beside the chin/chest, tip always up and to the right, with blade angle varying only about 35-60 degrees, mostly from whole-body tilt (F12, F20, F29, F36, F42, F48, F57). F20 and F48 nearly coincide, as do F12 and F57. The named techniques are not visible: no hands-high or sloping blade for ukenagashi (F20), no downward press onto the rising cut (F29), no lateral sweep for harai (F42), no turnover for kaeshi (F48-F49). The same small forward dip precedes most hits (F10, F18, F34, F40, F46, F54-F55). Owner's request to study parry motions is not visibly met.
- [medium] The cuts snap. The blade is held for 2-3 frames, then covers the swing in two frames with a jump of about 55-60 degrees into impact (F11-F12, F19-F20, F47-F48, F56-F57), and is thrown back up about 40 degrees on the next frame (F13, F21, F49). The faint haze does not bridge the gap, so it looks like a jump and a ping-pong bounce, with no weight, follow-through or zanshin. Add an in-between or proper blade smear and hold or slide for 1-2 frames after contact.
- [medium] Blades appear to swap sides without contact between hits. At F22 the attacker's blade is above the bee's tip; at F23 the bee's blade has jumped upright to the left of the attacker's tip. F32-F33 reverses it, with the tips only a few pixels apart at F32. No sampled frame overlaps, but at 20 fps it can read as a pass-through or a missed hit.
- [medium] Contacts are now on the blade body, about two thirds up the bee's sword, and the X reads as a block at a glance. However the bee's blade simply overlaps in front of the attacker's, whose edge and tip continue well past it. When the flash is gone in the bind (F58-F59), it looks like two swords crossed at different depths rather than an edge being stopped. A slight deflection or edge-on-blade angle would help.
- [medium] Bee height is improved mainly relative to the attacker (README: 89.8% to 98.1%). In the frame it is up only from 41.8% to 44.3% of width, while against frame height it drops from about 66% to 57% (315 to 273 of 480 rows). Shown at the same height as v4 the bee is actually smaller, with a lot of empty sky above. Tighten the framing or enlarge the bee so it is taller either way.
- [low] The F22-F23 and F59-F60 body tilts are abrupt: the bee's head and antennae swing back sharply in one frame, and F23 has no hit to motivate it.
- [high] F51->F52: blade flips through depth. At F51 it points fully right, away from the bee; one frame later it points fully left at her, with no edge-on or foreshortened frame and no visible smear. The approved sketch passes through projected lengths of about 0.70, 0.13, 0.95 at F51-53. The horizontal sweep therefore reads as a mirror-flip, not a hip-driven swing. Show the blade coming round toward camera over at least 2-3 frames.
- [high] F44->F45: reads as a pass-through. At F44 the attacker's blade is stopped across the middle of the bee's blade with its tip well beyond it; at F45 the whole blade is underneath hers. No displayed frame shows it sliding down and off her tip, so the kesa appears to cut through the guard. The README says it goes round the free end between frames, but the viewer cannot see that. Add visible slide-off frames.
- [medium] F56->F57: same flip in reverse on the rebound. The blade points left at F56 and right/up at F57, then is steeply raised at F58. The sketch is strongly foreshortened at F57 (about 0.25); the 3D blade is still long. The one-circle recovery starts with a pop.
- [medium] F52-54: cut 4 is not recognisable as a horizontal sweep. After the flip the blade is already level and aimed at the bee, then only extends forward into contact. It looks like a thrust, much like cut 6 at F71-72.
- [medium] F67-72: the thrust is weak and breaks the chain. Hands and blade are almost still from F68 to F71, then the stab is a single short jump at F72. The sketch draws back to F68 and drives the hand continuously forward through F69-71. Here it reads as a pause and a poke.
- [low] F21-30 against F8-18: cut 2 also rises to near vertical in front of the head and falls in the same plane, so it looks like a smaller repeat of the overhead cut. Only the flatter contact at F30 suggests a high side cut.
- [low] F19-22 and F31-34: the bee's follow-through stays near 65 degrees, while the sketch carries her blade to about 92 and 122 degrees. The first two parries read more as static blocks than as an upward sweep and a wrist roll. README notes this as an arm-length limit.
- [medium] F45-49: the new slide-off adds a yank in the attacker's hands. The guard jumps right, away from the bee, by about 70 px (616 px frame) at F46, then snaps back about 55 px toward her at F47 and keeps moving left to F49, while the blade drops from near level to steeply down in the single step F46->F47. The sketch moves the hand steadily down and back over the same span. This is a brief reversal against momentum in a chain that must not reverse. Spread the withdrawal and keep the hands travelling one way.
- [low] F52 and F57: the foreshortened blade shows as a short upright spike above the guard, not as a blade coming level toward the camera. For one frame each it can read as a flick upward; F57 suits the rising recovery, F52 slightly weakens the flat sweep. The sketch dips the blade slightly below the hands here.
- [low] F52 and F57: the rear hand is mostly behind the front hand and guard, with only a sliver showing. One frame each; both hands read clearly on the neighbouring frames.
- [low] F24-30: cut 2 is now a shorter wind-up than cut 1 but still falls in nearly the same plane, so 'high side cut' rests mainly on the flatter contact at F30.
- [medium] F46->F47: with the yank gone, the end of the slide-off no longer clears visibly. At F46 the attacker's blade lies along the bee's, on its upper side, with his tip still back near the middle of her blade, over 100 px (616 px frame) short of her tip. At F47 his whole blade is underneath hers. In the previous render F46 was tip to tip, so the release was visible. The blades are nearly parallel and moving together, so this is much milder than the original F44->F45 jump, but frame by frame it still looks like his blade drops through hers. Bring his tip out to hers before the drop while keeping the smooth hand path.
- [low] F50->F51: the attacker's bright cutting edge is on the upper side of the blade at F50 and on the lower side at F51. The blade rolls over in one frame as the sweep starts; the previous render kept the edge underneath on both.
- [low] F52 and F57: the end-on blade still shows as a thin upright spike for one frame, slightly longer than before. At F52 it slightly weakens the flat sweep.
- [low] F50: the attacker's blade tip is about 5 px from the right frame edge. Not cropped, but tight.
- [low] F24-30: cut 2 still falls in nearly the same plane as cut 1; mainly the flatter contact at F30 marks it as a high side cut.
- [medium] F51-54: cut 4 now arcs upward instead of staying flat. The attacker's blade is near level at F51, upright at F52, still raised about 35 degrees at F53, and level only on contact at F54. In the previous render F53 was already close to level. The hands stay at waist height and it still swings round through depth, but on screen it can read as a short chop from above, where the approved flow asks for a blade that levels and sweeps horizontally. Lower the tip at F52-53. If that would cross the bee's blade outside her tip, clear it with her guard or his distance instead of raising his blade.
- [low] F50: the attacker's blade tip is still about 6 px from the right frame edge. Not cropped, but tight.
- [low] F24-30: cut 2 still falls in nearly the same plane as cut 1; mainly the flatter contact at F30 marks it as a high side cut.

漏步：無

<!-- metrics: {"v": 1, "use": "3d", "size": "medium", "lean": "none", "rounds": 4, "launches": 3, "authors": {"gpt-6.3-astra xhigh": {"rounds": 4, "failed_checks": 4, "high": 6, "medium": 10, "low": 12}}} -->
