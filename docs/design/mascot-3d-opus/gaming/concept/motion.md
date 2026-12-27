# B　木橋上的一記格擋

[五格分鏡](storyboard.png)　·　[原定造型](../b.png)　·　[概念 B](../notes.md)　｜　4 秒，20 fps，輸出 F00–79

**先看來刀，沉身帶起銀刀，在眼鏡右邊擦開深色刀。** 雙刀近停兩格，紅腰帶還在動。對手退出，Jason 保持原來的小笑容，沿外弧收刀。只有一次交鋒，沒有反擊。

## 五個姿勢和中間動作

所有方向以觀眾為準。鏡頭、焦距、橋欄及地平線固定。銀刀角度以畫面上護手到刀尖的連線估算，水平向右為 0°。這些角度只用來檢查剪影。刀側朝向及兩刀的前後距離要另外處理。

| 格數 | 起始秒 | 身體、視線和銀刀 | 來刀與次要動作 |
| --- | ---: | --- | --- |
| **F00–07** | 0.00 | **預備 READY**。兩腳分開，膝微曲，重量居中。兩掌靠近腰帶，銀刀約 −23°，尖端離開橋板。 | 畫外。保持細微呼吸。 |
| F08–17 | 0.40 | 眼睛先向右上，頭慢兩格才跟。髖向左下，後腳承重增加，屈肘把柄收近腹前，刀尖開始抬起。 | F08 右邊界有一線冷光，F12 深色刀尖才從右上方入畫。 |
| **F18–23** | 0.90 | **蓄力 LOAD**。F18 髖最低，銀刀約 +17°。左腳壓地，F19 髖先轉向右，F21 胸口跟上，F23 兩肘帶柄向前上方走。 | 刀尖朝左上，刀身向右下延伸至畫外。來刀整體向左下移，兩刀留空。 |
| F24–31 | 1.20 | 重心移向畫面右腳，膝仍有彈性。雙腕帶刀側向外，刀尖加速，兩手一直低於下巴。 | 來刀加速下落。F31 仍有深度間隙，不亮火花。 |
| **F32–33** | 1.60 | **交刀 CLASH**。銀刀約 +53°，深色刀約 −45°。畫面右上形成清楚的 X，雙手只微讓，肘不鎖直。 | 以銀刀偏前段的刀側迎接，接觸點沿刀側短滑。近停 0.10 秒，僅接觸點有一小撮金光。腰帶繼續向左。 |
| **F34–40** | 1.70 | F34 分離。手肘屈回卸力，肩和頭稍回左，刀尖仍沿原來弧線向右帶出。**F40 回彈 RELEASE**，銀刀約 +30°，雙手仍在身前。 | 深色刀先被帶離原來的攻擊線，再由對手抽向右上。F40 只餘刀尖。金光已熄，腰帶尾端此時甩得最遠。 |
| F41–45 | 2.05 | 身體止住後移，目光仍追着來刀，柄開始下降。 | F42 整把深色刀越過右邊界，連反光和影子一併離場。觸角稍後回擺。 |
| F46–61 | 2.30 | 重量回到兩腳之間，腰、胸依次回正。雙手沿腹前短弧回落，銀刀從右側降過水平。 | 對手一直在畫外。腰帶回落一次，逐漸減幅。 |
| F62–75 | 3.10 | 視線回到預備位置。刀尖減速，微屈兩膝接回呼吸。 | 觸角和腰帶依次回穩。 |
| **F76–79** | 3.80 | **歸位 RETURN**。F76 已接近 F00，最後四格繼續呼吸，F79 自然接回 F00。 | 深色刀和金光均不可見。 |

## 固定位置與風險

- **踏穩。** 兩隻鞋從 F00 起固定在同一對木板座標，腳跟、前掌和朝向都不變。以髖、膝和踝的配合表現承重。分鏡左鞋在 F18 相對 F00 約差 15 px（每格寬 512 px），不應照抄成滑步。若短腿屈曲不足，先減少下沉量。
- **先定雙手，再定交點。** 先擺 F32。靠畫面右邊的手貼近蜂巢護手，另一手靠柄尾，鎖定兩掌在同一柄上的順序、間距和朝向。按 [基底尺寸](../../../../docs/design/mascot-3d-opus/bee_build.py#L410) 和 [骨鏈](../../../../docs/design/mascot-3d-opus/bee_rig.py#L28) 計算，肩至肘約 0.495、肘至腕約 0.494，肩至腕伸直上限約 0.988 模型單位。實際要留屈肘空間。只用 FK 轉上臂、前臂和手腕，保留黑臂原長和手部網格。先試扁身短柄貼合放鬆的手掌，拇指單獨微調，避免全指捲曲互穿。若遠手不及，先把柄收回中線、微轉胸口，再調來刀路徑。檢查兩掌根、掌心、指尖與柄的間隙和滑移。
- **保護臉部輪廓。** 握柄留在大頭下方。銀刀只在離開下巴的投影後上揚。以 F32 可見畫幅左上為原點，交點約在寬 80%、高 33%，深色刀尖止於右鏡框之外。兩刀長度固定，靠刀身朝向鏡頭的角度改變投影長度。逐格連同中間姿勢檢查整段刀身、護手和火花，不得蓋過臉或眼鏡。關掉特效確認 F31 尚未碰到、F32–33 相切滑過、F34 已分開，不能只靠畫面上的 X 判斷。留意預備姿勢的刀尖與橋面距離。
- **四翼。** 沿用基底兩對原翼 `WingUp.L`、`WingLo.L`、`WingUp.R`、`WingLo.R`，各自只繞翼根旋轉。翼根相對胸部的偏移保持不變，比例為 1，不平移、縮放或改形。F32 右下翼局部在護手後，仍要看得見翼尖。優先調護手方向和褂邊。以 [角色規格](../../../../.claude/skills/bee-character-modeling/SKILL.md) 為準。
- **接縫。** F80 僅作對照，姿勢、速度和呼吸相位等同 F00，輸出略去。圖中銀杏葉標示構圖位置。試片時以相隔 40 格的同形葉輪流沿同一條 80 格路徑飄落，只在畫外重置，避開眼鏡和交點。連播三次，核對 F78、F79、F00、F01 的速度和方向，並檢查雙刀每格的遮擋。

## 真人參考和改編

- [小川春喜《Ōji Waza – Men》，第 1–4 頁的連拍和講解](https://industrykendo.com/Articles/OjiWaza_Men.pdf#page=1) 顯示迎刀、側撥到還擊的連續過程。第 2 頁可見交點在身前，雙手配合肘腕控制方向。這裏保留短促提刀和分離後的延續動作，省去過頭舉刀與反擊。
- Matt Jackson 的《Kendo Training Handbook》[第 8 頁](https://www.industrykendo.com/wp-content/uploads/2023/02/Kendo-Training-Handbook.pdf#page=8) 說明兩腳之間的平衡及後跟位置，[第 32 頁](https://www.industrykendo.com/wp-content/uploads/2023/02/Kendo-Training-Handbook.pdf#page=32) 說明擦上時髖部前送、雙手提起的配合。真人會移步。這版改為雙鞋貼地，以髖先行兩格帶出重心變化。
- [八段教士 Yagisawa Makoto 談刃筋與鎬](https://kendojidai.com/2021/12/27/hasuji-and-shinogi-yagisawa-makoto/) 說明以鎬（刀身側稜）改變對方的路線。[《Tenouchi》所載的 Shimatani Yasohachi 教法意譯](https://kenshi247.net/blog/2014/07/03/tenouchi/) 談及擊後放鬆、維持注意再回架勢。這裏用微屈肘表現卸力，手掌不離柄。深色刀的大幅退場包含對手抽刀，兩格近停、金光和腰帶滯後均為動畫設計。參考來自竹刀連拍與教學資料，沒有量度鋼刀碰撞。

**待批項目**　五個姿勢、同一固定鏡頭和交刀節奏。已看過分鏡，尚未開啟 Blender。握柄、腳底、碰撞、翼根及接縫均待批准後以試片驗證。

<details>
<summary>分鏡製作紀錄與提示詞</summary>

使用內置 imagegen。第一輪以 [B 圖](../b.png) 及[基底四面圖](../../../../docs/design/mascot-3d-opus/turntable.png) 作參考。第二輪修正 F18 和 F40 來刀方向，選用這一版。另試兩次收窄腳距，仍有偏差，保留原來較清楚的握柄和服裝細節。

```text
Use case: identity-preserve, storyboard for animation approval. Edit image 1 (the chosen design) into ONE crisp high-resolution landscape 3:2 storyboard contact sheet. Image 2 is a reference only for the mascot's fixed proportions, eyes, fingers and FOUR ice blue wings. Reproduce the gorgeous softly lit 3D render of image 1 exactly. Same single bee, same indigo sleeveless gold-trimmed jacket, gold honeycomb sword guard, red knotted belt with two short tails trailing left, same wooden bridge, rail post on right, blue hills, apricot sky. Lock the near-frontal camera, scene, light and crop. Every shot is a FULL BODY of the exact same bee at the same scale, planted on the exact same two floor points, both feet and both antenna balls in every frame. Keep the sweet tiny smile, round dark glinting pupils with eye whites, blush, thin round glasses and gold bridge, shiny molded hair, large round yellow head and tiny black legs. Two short BLACK arms with bent elbows. Two small black hands TOGETHER around ONE short black handle just ahead of his belly BELOW HIS CHIN and a little to screen-right. FOUR original wings behind him, one bigger round blue teardrop above one smaller blue teardrop on EACH side, same size, count and attachment in ALL images, four distinct wing tips visible. Never let either blade overlap face, hair or glasses. No hat, no scabbard, no extra sword or enemy person.
Use a rigorous 3-column x 2-row grid with thin ivory gutters. FIVE same-size almost-square frames read left to right, first row 1 2 3, second row 4 5 then the simple typography block. Each panel has a narrow warm ivory caption strip BELOW it, a single bold dark blue sans-serif label EXACTLY as below, clearly readable. Distinct key poses of just ONE parry. The blade directions and contrast in weight are vital:
1. "F00  READY" Quiet, knees soft, facing slightly right, silver sword LOW pointing gently DOWN to the right, hands low near belt. No enemy blade or sparks. Sash hangs left and down.
2. "F18  LOAD" Deepest crouch, head dips and tilts towards right, weight pulled back screen LEFT, elbows tucked into belly, eyes looking high right, silver sword begins to lift, about 15 degrees ABOVE horizontal toward screen right. Only a sliver of dark incoming steel at UPPER RIGHT EDGE, pointing up-left, still far from the silver sword. NO sparks.
3. "F32  CLASH" Recreate image 1's exact action, the rising SILVER blade from his hands points steeply UP RIGHT, a dark enemy blade from the RIGHT EDGE points UP LEFT forming a clean X well to the RIGHT of his head. Tiny burst of gold sparks right at that X ONLY. Braced, weight goes to his screen-right foot.
4. "F40  RELEASE" Blades have clearly SEPARATED with open sky in between. The dark tip retreats into the far TOP RIGHT corner, almost gone. His own silver sword sweeps out to a shallower uphill diagonal about 30 degrees above horizontal to the right. Small bodily recoil to the left, head tipped slightly back, hips still low, the two red belt tails fly out almost horizontal towards screen LEFT. No sparks.
5. "F76  RETURN" Match panel 1 exactly, both hands still on hilt, his own sword has settled LOW toward the right, gaze soft, red belt tails settling. No other steel or sparks.
Bottom right sixth cell ONLY: flat warm ivory with a small centered navy typographic legend "B  /  DEFLECT" then "4 s   ·   20 fps   ·   80 frames" and "F79  →  F00" below. No sixth picture or illustrations. No other words, panel numbers, arrows, charts, callouts or watermark. No camera changes. Do not cut off any feet or antennae. Preserve clear negative space to right of face. Only 3 has sparks. Keep the strong staging of image 1.

Use case: precise-object-edit. This is an approved layout of a five-panel storyboard. Make one continuity correction to the two tiny dark triangular blade tips only and keep the rest exactly as in the input. At top middle F18 LOAD and lower left F40 RELEASE, the opponent's tiny sword point in the peach sky has the wrong slope. Flip each of those two little tips vertically in place so each tip aims UP AND LEFT like the opponent blade in F32 CLASH. The pointed end should be the HIGHEST part and the THICK end must touch the right border lower down. The slope must look like a backslash, same angle as the F32 dark blade. At F18 show a short dark blade starting at the RIGHT edge at 28 percent of picture height ending in a sharp tip higher and to its left, at 9 percent of picture height, entirely in empty sky. At F40 show only the very end of the same dark blade at the RIGHT edge, pointing up and left. No other changes. Keep the first, third and fifth frames and the text block exactly unchanged, keep ALL poses, tiny smile, both pairs of blue wings and 2 short black arms per bee, camera, fixed feet, labels, lights and the SAME layout. Do not alter the bee swords. No extra text. One landscape 3:2 sheet.
```

</details>
