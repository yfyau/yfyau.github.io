| time | step | decision | why | evidence | result |
|---|---|---|---|---|---|
| 2026-12-29 | owner: 可以加快斬擊動作 | Retime the rendered HD frames (strike frames 50 to 30 ms), no re-render; wind-up and holds unchanged; saved beside the old loops | Same poses and bee sync, no machine load | swordsman-v9-final/hd/fast.py | 9.94 s, strikes 1.65 s to 0.99 s, decode verified; not seen by owner yet, no Opus review |
| 2026-12-29 | owner: 整體再加速50%，第4刀蓄力再加速50% | All frames 1.5x faster than the first fast version; F063-085 a further 1.5x | Owner request; cut 4 wind-up range read from hand travel and frames | hd/fast2.py | 6.37 s, strikes 20 ms/frame, wind-up 1.15 to 0.51 s, decode verified |
