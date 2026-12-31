| time | step | decision | why | evidence | result |
|---|---|---|---|---|---|
| 2026-12-31 | build | Coding loop stays animated WebP; interest loops become H.264 MP4 | the coding loop is transparent and H.264 has no alpha | alpha range 0-255 | owner accepted the comparison |
| 2026-12-31 | review | medium, not fixed: without IntersectionObserver the video loads at once | outside the supported browsers (package.json browserslist); criterion 2 is met on the built site | src/v2/PortfolioV2.js:367-369 | listed for the owner |
| 2026-12-31 | review | medium, not fixed: a failed still shows the avatar even if its MP4 would play | avatar fallback is what criterion 3 allows; both files come from the same host | src/v2/PortfolioV2.js:676 | listed for the owner |
| 2026-12-31 | check | verify run in a clean worktree | prerender tests time out in the main checkout, which holds many render files | writer run: 145/147, two timeouts; clean worktree 147/147 | pass |
