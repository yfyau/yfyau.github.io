# Site review 2026-12-23 (read-only, master 2103256)

Reviewer: gpt-6.3-astra high. Main spot-checked: contrast ratio 2.68:1, resize overflow and AI-headline wrap screenshots. Keyboard finding confirmed by Main from default-keyboard.json (390px: link at y=32-51, header bottom 122); only sections and service cards have scroll-margin-top. Evidence (local only): .local/review/2026-12-23/astra/.
Verdict: a focused improvement pass is worthwhile; keep the visual direction. No item is approved yet.

| # | Finding | Severity / effort | Where |
|---|---|---|---|
| 1 | Keyboard focus hidden under sticky header | High / S | src/v2/PortfolioV2.css:40, PortfolioV2.js:351 |
| 2 | Low contrast on coral Consulting copy (2.68:1) and service focus outline (2.31:1) | High / S | PortfolioV2.css:481,1020; public/services/service.css:28 |
| 3 | Resize during bee flight leaves horizontal overflow | Medium / M | src/v2/FlyingBee.js:78 |
| 4 | Professional title and results appear far down the page | Medium / S (opinion; conflicts with DEC-059: owner asked to keep the hero free of the job-title line and employer results) | src/v2/PortfolioV2.js:487 |
| 5 | Service pages: enquiry link far down, small link targets, duplicate labels | Medium / S | public/services/ |
| 6 | "Transformation" breaks mid-word around 833-890px | Medium / S | public/services/service.css:83,96 |
| 7 | Retired App.js/App.css and their tests still carried | Medium / M | src/SiteVersion.js:20, src/App.test.js |
| 8 | Duplicated service HTML, stale sitemap dates, social card, git.txt instructions | Medium / M | public/, git.txt |

npm audit 2026-12-23: 7 advisories (2 critical, 1 high, 4 moderate), all dev dependencies; --omit=dev found 0. audit fix not run.
Live 2026-12-23: homepage asset names and services/service.css match the local build/source.
Done: findings 1, 2, 3, 6 fixed (record 2026-12-23-ui-fixes-first-batch), uncommitted. 3D pilot done (record 2026-12-23-mascot-3d-pilot, docs/design/mascot-3d-2026-12-23/): v2 loses to current art; recommendation is to end the route and keep current art. Owner to decide: that, and commit of install/fixes/pilot.
Not checked: physical devices, Safari, screen readers, live headers, search indexing, hosted CI.

Update: owner made the T-pose sheet canonical and asked for Opus 5.6 to build the base model (record 2026-12-23-mascot-base-opus, docs/design/mascot-3d-opus/): reads as the same character; open: upper wing attachment, finger/knee deformation, hair. Next: owner decides whether to do that pass before the scene poses. Nothing committed.
Barista latte scene done (record 2026-12-24-mascot-barista-latte, docs/design/mascot-3d-opus/barista/). Open: art driven by pour, gaze, reset speed, smaller web variant. Owner to judge. Nothing committed.
- 2026-12-24 barista eyes fixed (Claude Opus 5.6; Astra review: one low, hidden apron strap overlap). Awaiting owner: eyes acceptance (cup vs viewer gaze); latte pour link and pacing fixes still open.
- 2026-12-24 eye-shape/art previews in docs/design/mascot-3d-opus/eye-options/ (Opus; Astra recommends B; C pupil fixed by Sonnet Main). Awaiting owner pick: eye A/B/C and which polish items; then apply to base + barista (Opus), Astra review.
- 2026-12-24 owner picked B + all polish + red-black plaid apron; applied to base + barista (Opus), Astra PASS. Open: owner acceptance; latte pour link and reset pacing; apply nothing to website yet.
- 2026-12-24 latte now drawn by the pour, longer hold + swirl reset (Opus; Astra PASS, one low). Awaiting owner acceptance.
- 2026-12-24 owner accepted the barista loop ("過關"): docs/design/mascot-3d-opus/. MP4 copy in .local/demo/ (disposable). Next, owner to decide: commit (public repo; scripts/README/small previews, no .blend), then next scene (gaming / snowboard / tree).
- 2026-12-24 snowboard still in docs/design/mascot-3d-opus/snowboard/ (Opus; Astra pass, one low: snow cropped at bottom). Awaiting owner look approval, then animation (improve snow). snowboard.blend is 67 MB (over GitHub 50 MB warning). Commit question still unanswered.
- 2026-12-24 snowboard still reworked (+12/-12 duck, arms, wings, snow; Opus; Astra pass, one low: head turn 16 deg). Awaiting owner OK, then animation.

- 2026-12-24 滑雪動畫完成（Claude Opus 5.6 寫，Astra medium 覆核）：snowboard/ride.webp、.local/demo/snowboard-ride.mp4。下一步：等擁有者收貨；commit 未批；之後場景：打機、畫樹、coding。
- 2026-12-24 擁有者睇完滑雪動畫：「唔夠型, 我諗緊一係平花一係刻滑會好D」。未收貨；等佢揀方向。
- 2026-12-24 刻滑示意圖 A/B/C（gpt-6.3-astra 生成，Claude Opus 覆核）：carve/concept/。下一步：擁有者揀圖，之後先入 Blender。
- 2026-12-24 換刃分鏡 v2（gpt-6.3-astra 生成，Claude Opus 覆核）：carve/concept/storyboard.png。下一步：擁有者 OK 後，Blender 粗版動畫（只睇節奏），再出正式版。
- 2026-12-25 換刃 S 彎粗版（Claude Opus 寫，gpt-6.3-astra 覆核）：carve/rough/、.local/demo/carve-rough.mp4。下一步：等擁有者評節奏；正式版要執 toe 邊手同雪牆、翼、表情。
- 2026-12-25 擁有者唔收貨粗版 v1（郁法唔啱）。Main 睇 Bilibili 實拍（BV19a4y1X7MS、BV13h4y1B7uK）：身同板一齊傾、換刃時企直放平、漸進壓低。Claude Opus 做緊 v2。
- 2026-12-25 粗版 v2 完成（Claude Opus，gpt-6.3-astra 覆核通過）：carve/rough/rough2.webp、.local/demo/carve-rough2.mp4。下一步：等擁有者評郁法；之後決定手掃雪、塊板顏色，再出正式版。
- 2026-12-25 擁有者：「上半身同埋個頭唔合理囉，應該係有少少望住板頭」。Claude Opus 執緊。
- 2026-12-25 粗版 v3（望板頭）完成，Astra 覆核通過。下一步：擁有者評；建議鏡頭移向板頭嗰邊，再出正式版。
- 2026-12-25 擁有者：「移鏡頭」。Claude Opus 執緊。
- 2026-12-25 擁有者參考：https://www.threads.com/share/FG1eA3BaF（3D 人偶三種刻滑：歐式 down-unweighted、日式 up-unweighted、加式 with extension；約 2 秒一個彎）。
- 2026-12-25 粗版 v4（鏡頭跟參考片）完成，Astra 覆核通過。下一步：擁有者揀款式，之後改甫士同節奏。
- 2026-12-25 擁有者揀咗「加式」。Claude Opus 做緊 rough3。
- 2026-12-25 加式粗版 rough3 完成，Astra 覆核通過。下一步：擁有者評；Main 建議伸直 heel 邊、雪由板邊出，之後出正式版。
- 2026-12-25 擁有者：個頭冇郁，上身同頭要跟住轉彎方向轉。Claude Opus 做緊 rough4。
- 2026-12-25 rough4（頭領轉）完成。擁有者：「睇落愈來愈好！再修一修就可以做正式版」。Main 建議修：heel 邊伸直、雪由板邊出、頭遲啲轉；等擁有者確認。
- 2026-12-25 擁有者：「照做，然後出正式版」。Claude Opus 做緊 carve/final/。
- 2026-12-25 正式版 carve/final/carve.webp、.local/demo/carve-final.mp4 完成（Claude Opus 寫，gpt-6.3-astra 覆核 PASS）。下一步：等擁有者收貨；commit 未批；之後場景：打機、畫樹、coding。

- 2026-12-25 carve-pose-stills: owner feedback (palm on snow, weight forward). Opus 5.6 made final2/ toe.png + heel.png (2 rounds, camera 108/18), Astra low reviewed both rounds, no blocking findings. Next: owner approves pose + camera, then Opus renders the loop (refit wings, smooth left forearm near f16, neck, hand snow spray, heel deepening over time, toe spray earlier). final/ untouched.

- 2026-12-25 carve-final2-loop: owner approved the two stills ("OK，出片"). Opus 5.6 rendered final2/carve.webp + .local/demo/carve-final2.mp4; full check passed; Astra low review PASS (medium: check script gaps, not fixed). Next: owner accepts or comments. final/ kept as previous version. Nothing committed.

- 2026-12-25 carve-final3-stills: owner feedback (board angle, wings, shoulders, toe front hand) + red-black plaid jacket. Opus 5.6 made final3/ stills; Astra low review PASS visually. Next: owner OK, then render loop (fix sleeve seam and wing roots, get check passing, write README). final2/ and final/ untouched.

- 2026-12-25 carve-final3-loop: owner approved final3 stills ("出片"). Opus 5.6 rendered final3/carve.webp + .local/demo/carve-final3.mp4 (plaid jacket); check passed; Astra low review PASS. Next: owner accepts or comments. final/ and final2/ kept. Nothing committed.

- 2026-12-25 carve-final4-shoulder-wings: owner: motion OK, fix shoulders + wings then acceptable. Opus 5.6 rebuilt jacket (final4/) and made wing options A/B/C stills; Astra low: no medium/high, prefers B (Opus prefers A). Next: owner picks, then Opus animates wings, fixes trousers poke at f9, renders loop, updates check.

- 2026-12-25 carve-base-wings: owner: base wings, rotate only, no root move/stretch. Opus 5.6 stills in final4/stills/base-wings; Astra low review; Main verified base identity. Next: owner OK then render loop (wing flutter, f9 trousers, update check with base-wing assertions). Gaming concepts A/B/C in .local/next/gaming (Astra xhigh), owner to pick. Skill draft in .local/next/skill (Astra xhigh, Opus reviewed, fixes applied): install next.

- 2026-12-25 bee-character-skill installed (.claude/.agents skills), retro at .bee-house/records/2026-12-25-bee-character-retro.zh.md. Waiting on owner: render carve with base wings; pick gaming concept A/B/C.

- 2026-12-25 gaming B: owner approved storyboard .local/next/gaming/b/storyboard.png ("分鏡 OK，滑雪 render 完就開 Blender"). Spec: .local/next/gaming/b/motion.md. Next after carve-final4-loop: Opus (Blender) low-res blockout, hands-on-hilt grip first.

- 2026-12-25 carve-final4-loop delivered (final4/carve.webp, .local/demo/carve-final4.mp4), check OK, Astra conditional pass; awaiting owner acceptance. Starting gaming B blockout.

- 2026-12-25 gaming-b-blockout: docs/design/mascot-3d-opus/gaming/blockout/ (Opus), Astra low review: high = arm re-mesh needs owner approval; medium = stronger silhouette/timing, right wings at clash. Waiting on owner; next round is pose/timing exaggeration before art.

- 2026-12-25 打機 B：擁有者否決 blockout 姿勢（「參考吓隻狼遊戲動作」）。Main（Sonnet 5.6）睇片抽動作，Astra xhigh 出新分鏡 `.local/next/gaming/b2/storyboard.png`（本機，未入 repo）。已畀擁有者睇，等批；另等批握拳手臂網格。批咗先叫 Opus 改 blockout，第一步只出五格靜圖，比對腳距、臀高、身轉角度。
- 2026-12-25 F18 3D 靜圖（Opus 寫、Astra low 覆核）：`docs/design/mascot-3d-opus/gaming/f18-test/`。雙手握到但左右手調轉、姿勢淺。等擁有者揀：A 單手刀（建議）／B 保持雙手／C 手腳拉長。紀錄 `2026-12-25-gaming-b-f18-still.md` 已結束。
- 2026-12-26 F18 手臂修正（Opus 寫、Astra low 覆核 pass）：`docs/design/mascot-3d-opus/gaming/f18-test-v2/`。手臂正常但似吹笛。等擁有者決定試唔試單手架刀。紀錄 `2026-12-25-gaming-b-f18-arms.md`。
- 2026-12-26 擁有者就 F18 手臂版講「收得貨」。下一步 Opus 出 F00/F32/F40/F56 靜圖（紀錄 gaming-b-poses-v2），之後先做動畫。
- 2026-12-26 五格 3D 靜圖完成（Astra xhigh 寫、Claude Opus 覆核）：`docs/design/mascot-3d-opus/gaming/poses-v2/`。等擁有者睇；批咗先做動畫。紀錄 `2026-12-26-gaming-b-poses-v2.md`。
- 2026-12-26 擁有者：「得，做個粗版loop睇下」。Astra xhigh 做粗版 loop（紀錄 gaming-b-rough-loop）。
- 2026-12-26 粗版 loop 完成：`docs/design/mascot-3d-opus/gaming/loop-rough/loop.webp`。已知：刀由 F00 反向垂刀轉去架刀要經下方轉一大圈。建議改 F00 刀尖向前。等擁有者決定。
- 2026-12-26 擁有者否決打機 B 粗版（「動作參考呢條片，而家完全重做」，YouTube X6v3aznds7A：弦一郎七連斬完美格擋）。舊五格同 loop 保留但作廢。下一步：Astra xhigh 出新分鏡（兩個鏡頭角度），批咗先開 Blender。
- 2026-12-26 擁有者揀 A 但要左右鏡像（蜜蜂喺左、敵人喺右）、對手用剪影、最緊要睇動畫。直接做 Blender 粗版七連斬 loop（紀錄 gaming-seven-parry-rough）。
- 2026-12-26 七連斬粗版完成：`docs/design/mascot-3d-opus/gaming/loop-seven/loop.webp`。已知（未修）：蜜蜂把刀幾乎唔郁、下路攻擊冇起手似翻棍。等擁有者意見。
- 2026-12-26 擁有者：「照上面改，蜜蜂每下都要彈刀迎上去」。Astra xhigh 做 v2（紀錄 gaming-seven-parry-v2）。
- 2026-12-26 七連斬 v2 完成：`docs/design/mascot-3d-opus/gaming/loop-seven-v2/loop.webp`。已知（未修）：刀略長、蜜蜂細咗、架刀刀尖頂住對手、光痕屈折、招式重複。等擁有者意見。
- 2026-12-26 擁有者：「照五樣改, 對手姿勢同把刀都係奇奇怪怪」。Astra xhigh 做 v3（紀錄 gaming-seven-parry-v3）。
- 2026-12-26 七連斬 v3 完成：`docs/design/mascot-3d-opus/gaming/loop-seven-v3/loop.webp`。未修：非交刀格兩刀相交（F15-17,32-33,45,60）。等擁有者意見。
- 2026-12-26 擁有者：「執走兩把刀穿過嘅位／自己把刀再短多20%，個人加大返啲」。Astra xhigh 做 v4（紀錄 gaming-seven-parry-v4）。
- 2026-12-26 七連斬 v4 完成：`docs/design/mascot-3d-opus/gaming/loop-seven-v4/loop.webp`。Claude 覆核只剩 low。等擁有者意見。
- 2026-12-26 擁有者睇完 v4：「係, 要擋唔係點／我好似有d太矮／刀可以再短10%, 刀柄好似可以短20%」。開 v5（Astra xhigh）。
- 2026-12-26 擁有者追加：「對手砍擊動作都係奇怪, 你研究吓日本劍道動作先」「研究埋格檔動作」。v5 第一版 Claude 覆核 4 個 high（七招似同一招），改為先出撞刀靜圖（.local/eyes/seven5-astra/impacts.png），已畀擁有者睇，等回覆先做動畫。
- 2026-12-26 擁有者：「睇正圖完全睇唔明個動作係乜嘢，不如你用簡單 HTML 去復現一下成個動畫個 flow」。Main（Sonnet 5.6）做咗 .local/next/gaming/flow/flow.html（本機，非最終畫面）；Blender 停住等佢確認 flow。
- 2026-12-26 擁有者：「對手連砍得唔流暢, 可能要用shortest path去做, 計埋刀重做重心flow path」「計埋慣性」。flow.html v2（舊版 flow-v1.html）：刀尖路程 6653→5218、連刀重心路程 1403→976；等佢睇。
- 2026-12-26 擁有者：第 3→4 唔合理（向下斬完唔應即刻向上），應拖落去轉橫劈，4→5 同一概念；5→6、6→7 OK。改做 flow.html v3（舊版 flow-v2.html），等佢睇。
- 2026-12-26 擁有者：「順喇，照呢個流程做返 3D」（flow.html v3）。Astra xhigh 照做，6 秒／120 格（同一批格可改返 4 秒），紀錄 gaming-seven-parry-v5 繼續。
- 2026-12-26 七連斬 v5（跟流程示意，120 格 6 秒）完成：docs/design/mascot-3d-opus/gaming/loop-seven-v5/loop.webp（4 秒版 .local/eyes/seven5-astra/flowframes/loop-30.webp）。覆核剩 1 medium（第 4 下似短劈）2 low。等擁有者意見。
- 2026-12-26 擁有者睇完 v5：蜜蜂成身郁得多；應該雙手喺眼水平打橫格擋，順住對手斬擊方向卸力（唔完全 parallel），唔係硬碰硬。開 v6：先改 flow 示意，同時 3D 試手提到幾高。
- 2026-12-26 擁有者：「做 1、2、3 先，4 出高清版時一齊做」（1 節奏、2 蜜蜂沉著、3 收尾；4 黃昏/鏡頭留高清版）。flow.html 已更新（舊版 flow-v4.html），8.6 秒。
- 2026-12-26 真模型試手高度：平舉最高只到肚，低過眼線 65.5px（膊到拳差約 27%）。.local/eyes/seven6-astra/guard.png。問緊擁有者揀：照現有手、呢場加長手、或低頭就手。
- 2026-12-26 擁有者：「出一張加長手同低頭嘅靜圖並排比較先」。Astra 做緊 .local/eyes/seven7-astra/compare.png。
- 2026-12-26 compare.png 出咗：加長手要 +86%（之前估 27% 錯，27% 係膊到拳總距離）去到眼水平；低頭仲差 55px。等擁有者揀。
- 2026-12-26 擁有者唔接受 compare.png：應該似拳擊格擋，手貼住個頭，唔係伸直舉。叫 Astra 用原本手長試「手踭屈、拳貼頭」幾個位（.local/eyes/seven8-astra/guard.png）。
- 2026-12-26 擁有者：對齊得太慢，想先快啲對齊咗先開工。已停 Astra 嘅貼頭架位試驗。建議：擁有者影相示範，或者做一個可以拖嘅擺位工具；等回覆。
- 2026-12-26 擁有者畀咗參考圖（隻狼 figma 格擋架）。叫 Astra 照做一張靜圖 .local/eyes/seven9-astra/pose.png，確認咗先繼續。
- 2026-12-26 pose.png 出咗（原本手長，刀柄喺下巴/面頰高度），問緊擁有者啱唔啱架位。
- 2026-12-26: owner approved one still: bee 1:1 height + blade raised for high block; delegated to Astra writer (seven10-astra/block.png); running.
- 2026-12-26: seven10-astra/block.png done (Astra), shown to owner; awaiting verdict.
- 2026-12-26: flow v6 (.local/next/gaming/flow/flow.html, backup flow-v5.html) done by main session and shown; awaiting owner approval before any 3D.
- 2026-12-26: owner approved flow v6 (「OK，開始做 3D」). v6 record closed; new record gaming-seven-parry-3d-v6, writer Astra xhigh, output docs/design/mascot-3d-opus/gaming/loop-seven-v6/; then Opus read-only review, then show owner.
- 2026-12-26: loop-seven-v6 delivered (Astra), shown to owner; Opus review running. Writer limits: bee 82% height, hands drop toward chin in high guard, quick guard changes, feet slide, subframe clearance unverified.
- 2026-12-26: fix round 1 done by Astra (cuts 4-6 crossing, guard roll, blade continuity); re-review running; owner to decide attacker footwork and jump.
- 2026-12-26: re-review: no high left; fix round 2 sent (F72 flip, knee clip F77-80). Unfixed, owner to choose: footwork, jump, attacker snaps F61/68/81.
- 2026-12-26: v6 3D record closed (no high). Waiting on owner: fix attacker footwork / jump / snaps? Also README of loop-seven-v6 not updated for round 2.
- 2026-12-26: owner: head and body need recoil. flow v7 (backup flow-v6.html) shown; 3D only after OK. Record gaming-parry-recoil open.
- 2026-12-26: owner: feet should move, head smaller. flow v8 (backup flow-v7.html) shown; 3D only after OK.
- 2026-12-26: owner OK'd flow v8. loop-seven-v7 (recoil) delegated to Astra; then Opus review and show. Attacker footwork/jump/snaps still undecided.
- 2026-12-26: loop-seven-v7 delivered and shown; Opus review running.
- 2026-12-26: v7 record closed (no high). Open for owner: strength verdict, F113 neck gap, attacker footwork/jump/snaps.
- 2026-12-27: owner: fix everything, then formal version. Record gaming-seven-parry-polish; output loop-seven-v8 by Astra; then Opus review; then one HD still (dusk, lower closer camera) for OK before full HD render.
- 2026-12-27: loop-seven-v8 delivered and shown; Opus review running; then HD still for dusk/camera approval.
- 2026-12-27: HD stills loop-seven-v8/hd-test/F018, F073 shown; full render (about 30-40 min, GPU) waits for owner OK.
- 2026-12-27: owner OK'd HD look; full render delegated to Astra, output loop-seven-v8/hd/; then check and show.
- 2026-12-27: HD render done (29 min), shown to owner; Opus review running.
- 2026-12-27: HD record closed. Waiting on owner acceptance; publish/commit not approved. Optional: brighter sparks.
- 2026-12-27: owner feedback on HD (not an acceptance): (1) bee head is stiff, no micro-expression/micro-motion; (2) attacker blade path and wrists look unnatural, must obey real anatomy and physics. Cause (main, from build.py): sword is placed by hand per frame and arms fitted afterwards, so nothing limits wrists. Proposed: rebuild attacker motion body->arms->wrist->blade; awaiting owner on whether cut paths/timing may change. No work started.
- 2026-12-27: stick-figure sketch .local/next/gaming/flow/stick.html shown (anatomy-driven attacker, new paths/timing 10.6s); awaiting owner OK before any 3D. Micro-expressions for the bee still to do.
- 2026-12-27: owner approved stick figure (「OK，火柴人套動作得，開始做 3D，連蜜蜂微表情一齊加」). Record gaming-seven-parry-v9; motion.js in loop-seven-v9 (hits snapped to frames 26,42,58,95,114,136,167); writer Astra xhigh delegated. Next: check output, Opus review, show rough loop + face crop.
- 2026-12-27: Astra STOPPED at cut 4 (approved stick blade passes through own pelvis F89-92; confirmed by main). Main searching a camera-side reroute that keeps the side view (.local/next/gaming/flow/opt4.js -> ov4.json), then show owner old vs new before Astra continues.
- 2026-12-27: camera-side reroute found (ov4.json; side view within 18 units, wrists 27-120, clear of torso/legs in cut 4) and shown as cut4.html. WAITING owner OK; then copy motion-cut4.js over loop-seven-v9/motion.js and tell Astra to continue (also check hit 6 near-body at t=6.83).
- 2026-12-27: owner: camera-side reroute arms look odd. Real cause: drag stance had hands on the LEFT while blade went to the right. New version pins hands at right hip (waki-gamae): .local/next/gaming/flow/{direct.js,set-d.json,motion-cut4.js,cut4b.html}. Shown; WAITING owner OK, then copy motion-cut4.js to loop-seven-v9/motion.js and resume Astra (also check t=6.83 near-body).
- 2026-12-27: owner OK'd new cut 4 (「順眼喇，繼續做 3D」). motion.js updated; Astra resumed.
- 2026-12-27: Astra stop 2 (left forearm through coat F69-96); main approved rear elbow pole change only (path/grip unchanged); resumed. Tell owner at delivery.
- 2026-12-27: Astra stop 3 (rear fist into coat F93-97); main allowed coat cloth to yield, else torso, else grip shift <=0.35 in F92-98. Disclose to owner at delivery.
- 2026-12-27: v9 delivered by Astra, check.py PASS (main run). Opus review running; main saw: squint subtle, attacker rear elbow sticks out during rear guard, right hand hidden from main camera.
- 2026-12-27: fix round 1 ok (sword pops, expressions); second review found rear upper-arm flip F90-97 + torso bob (same class as sword pop) -> fix round 2 sent to Astra: global continuity + generic spike check.
- 2026-12-27: v9 rough pass closed after third review (no high); shown to owner, awaiting verdict. No HD render, no commit.
- 2026-12-27: owner 收貨 on v9 rough. HD render started (record gaming-seven-parry-v9-hd, Astra, output loop-seven-v9/hd/). No commit/publish.
- 2026-12-27: HD done (loop-seven-v9/hd/), shown to owner; Opus output review running.
- 2026-12-27: HD review passed, record closed. Awaiting owner on HD. Commit/publish not approved. Next scenes: painting tree, coding.

- 2026-12-27 擁有者要求「Commit and push先」：推到分支 codex/mascot-scenes-and-ui-fixes（未合併、未部署）。
