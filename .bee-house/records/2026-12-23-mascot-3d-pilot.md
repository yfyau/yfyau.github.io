# 2026-12-23-mascot-3d-pilot
目標：Build a real Blender model of the coding bee mascot, matched to the current artwork, as a side-by-side pilot; the site is not changed
怎樣算做對（動手前寫）：
1. A .blend with the bee, desk, stool and laptop, plus the script that builds it, opens and renders headlessly in Blender 5.2.6 from a clean run
2. A still render at the current camera angle plus a turntable of four views show the approved features (glasses, antennae, hair, jacket, stripes, wings, gloves, shoes); remaining differences from the current artwork are listed honestly
3. A seamless typing and blink loop is rendered from a simple rig as an animated WebP, with hands meeting the keyboard and no intersection visible in sampled frames
4. A local comparison page shows current artwork and the 3D pilot side by side; src/ and public/ are unchanged by this task

錯誤（甚麼、誰發現、點修）：第一版三方覆核發現頭髮、laptop 方向、翼同枱假位、外套穿模等；Astra 改一輪，結構問題已修。第二版 Opus 覆核：544px 仍輸俾現有圖（表情、頭髮、構圖），建議停止 3D 路線；未再修。覆核改第二版只用 Opus 一個。
停下原因：完成標準已達到；只做一輪改善，質素未追上現有圖，交擁有者決定。

## 擁有者
收貨：　　介入次數（更正引擎數字）：　　備註：
收貨後才發現的缺陷：

## 引擎紀錄（自動）
開始 2026-12-23 22:18:41 28fc301a　結束 2026-12-23 22:54:05 66d3de5e
修正輪 1｜啟動 4｜擁有者訊息 0｜指令失敗 1｜Codex token 0

| 時間 | 步驟 | 結果 | tree |
|---|---|---|---|
| 22:18:50 | 檢查 1,2,3,4 | skip | 28fc301a |
| 22:33:34 | 檢查 1,2,3,4 | pass | 342c4993 |
| 22:38:37 | 覆核（claude-opus-5-6 high, gpt-6.3-astra high, gemini-4-neon high） | findings | 342c4993 |
| 22:38:37 | 檢查 2 | fail | 342c4993 |
| 22:38:37 | 檢查 3 | fail | 342c4993 |
| 22:50:53 | 檢查 1,2,3,4 | pass | 88987ba8 |
| 22:54:05 | 覆核（claude-opus-5-6 high） | findings | 66d3de5e |
| 22:54:05 | 檢查 1,2,3,4 | pass | 66d3de5e |

覆核發現：
- [high] Opus/Neon: hair does not match the approved character (radial grooves to a pinch pole, sawtooth fringe instead of layered rounded clumps).
- [high] Neon: lower wing pair asymmetric and camera-cheated (build.py:347), clips jacket/sleeve in other views; README understates it.
- [high] Neon: desk asymmetrically scooped/offset to mimic the 2D silhouette; breaks front, profile and rear views.
- [medium] Opus/Astra: laptop built reversed, trackpad on the hinge side (build.py:236); not in README.
- [medium] Opus: far lapel piping ends in a loose tube; jacket hem meets near leg in a torn-looking intersection; collar missing at back.
- [medium] Opus/Astra/Neon: hands pinched with yellow gap; typing is rigid whole-arm paddling; face/gaze flatter, pupils converge; blink squashes pupils.
- [medium] Opus/Neon: wings near opaque with sticker-like highlights; only one chest stripe visible; README omits these.
- [low] No floor contact shadow; surfaces less tactile than the current art.
- [medium] v2 expression reads tired/sceptical (heavy lids, raised lower lids).
- [medium] v2 composition: a black desk leg crosses the stool and near shoe; far wings hidden.
- [medium] Hair still reads as a smooth bowl cut rather than layered clumps.
- [low] Pointed jacket tail, sleeve corners, small stray colour patches.

漏步：無

<!-- metrics: {"v": 1, "use": "3d", "size": "large", "lean": "codex", "rounds": 1, "launches": 4, "authors": {"gpt-6.3-astra high": {"rounds": 1, "failed_checks": 2, "high": 3, "medium": 7, "low": 2}}} -->
