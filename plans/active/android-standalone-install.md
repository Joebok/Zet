# Install Zet on Android Chrome

Status: active, Android acceptance pending

## Goal

Install Zet from Chrome on Android and launch it from the home screen. The dashboard and its same-origin workspaces should open in a standalone window with no Chrome address bar or tab row. Android may still show its system bars. Zet should load the current site on a fresh launch or reload under normal HTTP cache rules, with no service worker or offline cache.

## Current behavior

- [The dashboard head](../../zet/web/templates/index.html) already links to `/img/favicon_io/site.webmanifest`. [That manifest](../../img/favicon_io/site.webmanifest) has the Zet name, two PNG icons, `display: "standalone"`, and white theme and background colors. It lacks explicit `id`, `start_url`, and `scope` fields. The head has no theme color.
- Both checked-in Android icons have PNG signatures and the declared dimensions, 192×192 and 512×512. [The dashboard CSS](../../zet/web/static/zet.css) sets the header to `#20252b` and the default canvas to `#f5f7fa`.
- [FastAPI](../../zet/web/app.py) serves the manifest and icons through its existing `/img` mount. The root dashboard renders the shared shell, including Narrative. The host Python MIME table recognizes `.webmanifest` as `application/manifest+json`. The actual HTTP response and Android install flow still need verification.
- [Zet's HTTPS setup](../../Docs/LAN_HTTPS.md) documents `https://zet.schonbok.net` for the LAN and `https://zet2.schonbok.net` over Tailscale. Both reach the same dashboard, and Chrome treats the two hostnames as separate app origins. Either hostname works for the plan. Use the Tailscale hostname if the same installation should work away from home while connected to Tailscale.

## Proposed design

Keep one manifest at the existing URL and keep the checked-in icons. Set `start_url` and `scope` to `/` so the app launches at the dashboard and same-origin workspace routes stay in scope. Use a stable, origin-relative `id` of `/` for installs from the dashboard root. If an Android installation already exists, inspect its launch URL and identity before finalizing that value. Keep the existing launcher identity where it is compatible with the dashboard root. [Chrome manifest identity guidance](https://developer.chrome.com/docs/capabilities/pwa-manifest-id).

Keep `display: "standalone"` and both Zet names. Use the header color `#20252b` for the manifest theme and HTML theme meta tag. Use the normal canvas color `#f5f7fa` for the manifest background. Keep a single manifest link in the dashboard head. Chrome uses the manifest display mode for launches from the app icon. [Display modes](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Manifest/Reference/display).

Chrome's manual install menu supports sites without a service worker. Use that menu for acceptance. Expect the existing `/img` mount to suffice. If the response has the wrong MIME type, register a small FastAPI file response at the existing manifest URL before the `/img` mount with an explicit `application/manifest+json` media type. If the HTTPS response redirects or requires login, identify the responsible layer before changing it. Any fix must be limited to install metadata and icons and preserve Zet's network access controls. [Chrome menu install criteria](https://developer.chrome.com/blog/update-install-criteria). [Android installation steps](https://support.google.com/chrome/answer/9658361?co=GENIE.Platform%3DAndroid&hl=en).

## What happens after a Zet update

One installation per chosen hostname is enough for normal Zet releases. The installed app loads the website. A fresh load gets the deployed version subject to the site's normal HTTP cache rules. An already open window can keep running the code it loaded until it reloads, and changed front-end assets still need Zet's usual cache-busting or revalidation. Chrome updates launcher metadata, including the icon and app name, separately and on its own schedule. Keep the manifest URL and app identity stable across releases. [Chromium Android architecture](https://chromium.googlesource.com/chromium/src/+/HEAD/components/webapps/docs/android_architecture.md). [Chrome manifest updates](https://web.dev/articles/manifest-updates).

## Implementation packets

### 1. Complete the existing dashboard manifest

- **Dependencies**. Implementation approval and an isolated Zet fixture server for the HTTP smoke check.
- **Files and interfaces**. [site.webmanifest](../../img/favicon_io/site.webmanifest) and [index.html](../../zet/web/templates/index.html). [app.py](../../zet/web/app.py) is conditional on an observed delivery problem.
- **Work**. Complete the manifest and add the theme meta tag. Reuse the two icon files. Check how the isolated server serves the existing URL before adding any handler. Add no worker, install prompt, dependencies, or deployment configuration.
- **Acceptance and validation**. The isolated fast fixture returned HTTP 200 with `application/manifest+json` for the manifest and `image/png` for both icons. The home dashboard scenario passed with `npm.cmd run test:e2e -- fast.spec.mjs --grep "library and narrative authoring"` (1 passed). `git diff --check` passed.
- **Status**. Complete.

### 2. Verify Android launch and an ordinary site update

- **Dependencies**. Packet 1 and an Android Chrome device with access to the candidate on a trusted HTTPS origin. Use an authorized Test deployment if needed, or verify on the chosen production origin after a separately authorized rollout. Keep phone acceptance pending until a suitable origin and device are available.
- **Files and interfaces**. Chrome's install menu and Android launcher. Record the install and update instructions in [LAN_HTTPS.md](../../Docs/LAN_HTTPS.md) once verified.
- **Work**. Check the manifest and icons return HTTP 200 with the expected MIME types through HTTPS on the origin used for acceptance. Install through Chrome's menu, launch from the Zet icon, and open another dashboard workspace. After a subsequent authorized site update, relaunch or reload from the same icon. Use the dashboard's visible revision to confirm that the installed app picked up the update.
- **Acceptance and validation**. On the phone, Chrome offers **Install** or **Install app**. The launcher starts Zet without the Chrome address bar or tab row, and internal workspace navigation stays in the standalone window. When remote inspection is available, corroborate with `matchMedia("(display-mode: standalone)").matches`. Record Chrome/Android versions, origin, before/after Zet revisions, and any distinction between an installed app and a shortcut that opens a normal tab. Finish with `git diff --check`.
- **Status**. Pending. Android device installation and post-update relaunch were not available in this session. No Test or Production deployment was authorized.

## Planning verification

Reviewed the committed dashboard, manifest, asset routing, header colors, and HTTPS documentation at `00286cbe`. Both icons are valid PNGs with the declared dimensions. The isolated fixture returned HTTP 200, `application/manifest+json` for the manifest, and `image/png` for both icons. The approved dashboard E2E passed. Android installation and post-update relaunch remain unverified. No Test or Production deployment was performed.
