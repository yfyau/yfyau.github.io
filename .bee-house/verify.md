# How to verify the portfolio

## Start and stop

Use the repository root with the locked dependencies already installed. Put Node 24.22.1 (`.nvmrc`) and npm 11.19.1 (`packageManager`) first on PATH. Use Python 3.11+ for the static server. Substitute `python3` where needed and `npm.cmd` in PowerShell if script execution is restricted.

Before running, recheck package scripts, Vite config, tests, prerender and the HTML entry points. Check for Vite environment overrides (names and hosts only). At setup there were no root `.env`, `.env.local`, mode files for development/test/production or inherited `VITE_*` values. The gate runs local lint, Vitest (including a loopback Vite smoke test), build, SSR prerender and static file checks. It regenerates `build/`. There is no database, account, job queue or messaging backend. Stop if the output directory contains unrelated work or a new dependency cannot be isolated.

```sh
node -v
npm -v
git rev-parse HEAD
git status --short
npm run verify
```

Only after a successful gate, run in a dedicated terminal:

```sh
python -u -m http.server 0 --bind 127.0.0.1 --directory build
```

Use the printed port as `http://127.0.0.1:<port>`. Before **any** navigation, block external traffic. Both the homepage and service pages request Cloudflare Insights. With an existing Playwright browser, use this JavaScript in an async session (`browser` is a fresh browser and `origin` is the printed loopback origin without a trailing slash):

```js
const context = await browser.newContext({
  serviceWorkers: "block", viewport: { width: 1440, height: 960 }
});
await context.route("**/*", route =>
  new URL(route.request().url()).origin === origin ? route.continue() : route.abort()
);
const page = await context.newPage();
```

Before each walk confirm the block is still active and the selected action leads to a local fragment, disclosure or same-origin page. Inspect email and profile links without activating them. If isolation is unavailable, record `not run`. These walks change only the page and browser history. Save logs and screenshots under `.local/verify/<date>-<name>/`.

On completion or failure, close the dedicated browser with `await browser.close()` and press Ctrl+C in the server terminal. If automated, stop only the child process you started in a finally block and confirm its exit.

## Check first

Read the newly built homepage through the isolated browser:

```js
const response = await page.goto(origin + "/");
const fs = await import("node:fs");
if (!response.ok() || !(await response.body()).equals(fs.readFileSync("build/index.html")))
  throw new Error("Wrong build");
await page.locator("#v2-hero-title").waitFor();
await page.locator('.v2-nav a[href="#top"][aria-current="location"]').waitFor();
```

Confirm the greeting, the local hashed entry script under `/assets/` and the blocked analytics request. The page uses the checkout's static content. For each section jump below, wait for scrolling to settle and verify the fragment, destination in view and matching nav link with `aria-current="location"`. This checks interactive navigation after hydration.

## Journeys

### 1. Check current and previous experience

- Steps: From the homepage choose **My experience**, read the current role and expand BrokerBay.
- Drive: Click `.v2-hero-actions a[href="#experience"]`, then the `summary` containing BrokerBay.
- Proof: At `/#experience`, the current role shows Okta and Senior Software Engineer. The opened disclosure shows the 2022–2025 role and the PubSub result from 99% to 99.99%.
- Status: proven 2026-12-23 (2103256cf43afd80faffd1405a78a8f3e1fdfd4c, plus uncommitted changes).

### 2. Evaluate help taking a prototype to production

- Steps: Open the homepage, choose **Consulting**, explore the prototype service, check the enquiry option and return to the service list.
- Drive: Click `.v2-hero-actions a[href="#consulting"]`, then `#consulting a[href="/services/prototype-to-product/"]`. Read `.contact-link` and click `.header-back`.
- Proof: The local directory URL opens **From Prototype to Product**. The mailto subject decodes to **Prototype to product enquiry**. Compare its recipient with the contact email in journey 3. The header returns to `/#consulting`.
- Status: proven 2026-12-23 (2103256cf43afd80faffd1405a78a8f3e1fdfd4c, plus uncommitted changes).
- Watch out: The service footer returns to the homepage without the section fragment.

### 3. Find contact options and return to the introduction

- Steps: Choose **Contact**, inspect the three destinations, then choose **Back to top**.
- Drive: Click `.v2-nav a[href="#contact"]`. Read `#contact a:not([href="#top"])` at `/#contact`. Click `.v2-footer a[href="#top"]`.
- Proof: The mailto recipient matches the displayed address and service enquiry. The GitHub and LinkedIn HTTPS hosts and profile paths match the visible destinations. At `/#top`, Home is current and scroll position is zero.
- Status: proven 2026-12-23 (2103256cf43afd80faffd1405a78a8f3e1fdfd4c, plus uncommitted changes).
- Watch out: The footer is inside Contact. Check its fragment separately. No email delivery or external profile availability is tested.
