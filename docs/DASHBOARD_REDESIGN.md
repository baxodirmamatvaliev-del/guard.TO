# FireGuard AI dashboard — 7 December 2026

Historical QA output paths below were removed during the 8 December cleanup.
The production dashboard and its regression tests remain in `src/` and `tests/`.

The existing Python HTTP server and vanilla HTML/CSS/JavaScript application are
preserved. The design reference is [CCTV Smoke Monitoring Panel in Figma Make](https://www.figma.com/make/q2aLRHWFWwvqWZPKNsvjqT/CCTV-Smoke-Monitoring-Panel).
Figma MCP successfully supplied its original React source, CSS and inline SVG
icons. Its screenshot and asset-export tools do not support Make files. The
ordinary browser requires Figma sign-in. A local rendering of the exported source
was used to compare layout; its unavailable demonstration camera image was not
substituted with an invented image. Pixel-perfect image parity is not claimed.

## Design and supported behavior

- Original #080B10 canvas, #0B0E14 sidebar, #0D1118 panels, #2563EB primary
  controls, 218px desktop sidebar, 12px panel radii, 16/24/32px spacing and
  original inline SVG paths. The blue three-bar mark is reused with FireGuard AI.
- Manrope is self-hosted with its OFL license; Korean uses the macOS Korean font
  fallback. No external font, image or script request is needed in production.
- The source's responsive camera grid, stacked panels below 1536px, mobile
  header and bottom navigation are preserved. Added camera controls take space
  below the image. Images use `object-fit: contain` with no tint, crop or zoom,
  so backend FIRE/SMOKE boxes and labels remain visible.
- Korean is the fresh-browser default. English selection persists locally.
  Dates explicitly use Asia/Seoul. Errors, connection states, source controls,
  reference warnings and empty states are localized. User camera names are kept.
- Overview, live cameras, camera registry, event history and settings work.
  Search filters registered cameras. Online/offline filters use actual status.
  The camera dialog preserves local/USB, RTSP/DVR/NVR, ONVIF S/T, recorded-file,
  environment-variable and reference-image registration workflows.
- All statistics come from `/api/state`: connected/registered cameras, cameras
  currently alerting, summed processing FPS and the latest stored events (up to
  200). Stale API data is marked unavailable; previous frames are covered.
- `/api/frame/:id` supplies actual annotated JPEGs, including the existing red
  FIRE and blue SMOKE boxes. Enlarged feeds use those same frame objects.
  Snapshots link to real `/api/snapshot/:name` evidence. No client-made boxes.
- Browser sound is explicitly labeled as browser sound. Native backend audio,
  event persistence and reconnect logic are untouched. No fictitious alert
  acknowledgement, playback control, account, sensor, uptime, site health,
  temperature or emergency-response service is presented.
- ONVIF profile sessions are invalidated when endpoint or credentials change.
  Credentials are cleared when the registration dialog closes. Sources and
  credentials are never rendered from the API, logged or stored by the UI.

## Verification and evidence

The test harness uses a separate registry and event directory under
`output/dashboard-redesign/qa`; it does not modify the user's saved cameras or
history. It uses the production configuration's unchanged model/filter settings.

- 43 existing unit tests passed (`python -m unittest discover -s tests`).
- 57 browser checks passed for Korean default, English persistence, all five
  views, sound controls, source forms, ONVIF error states, video registration,
  connection testing, search/filtering, enlarged frames, two independent real
  recorded streams and stopping monitoring. No uncaught JavaScript errors.
- Both locales and all five views were checked at 1440×1000, 1024×1000 and
  390×844. No document horizontal overflow. Mobile registry/history rows become
  labeled cards instead of compressing names into narrow table columns.
- 16 further checks passed: local SOAP Media1/Media2 profile loading, session
  invalidation, registration, credential redaction, real MacBook connection and
  processed frames, API interruption/recovery, disabled offline actions,
  removal, discovery, saved JPEG retrieval and mobile registry layout.
- Both FIRE and SMOKE were observed from the unchanged models on genuine
  `fire-posVideo10.869.avi` footage. Displayed JPEGs used `contain`, no CSS
  filter, and their original 400×312 dimensions.
- The existing clear-reference action was exercised on known normal recorded
  footage in the isolated registry, with explicit scene confirmation.
- SHA-256 checks verify every protected detection/configuration file, both
  original trained weights, original Smoke sources, saved user camera registry
  and event log are unchanged. The only Python change is a fixed static route
  for the local Manrope font.

Reports: `output/dashboard-redesign/browser-results.json`, `extra-results.json`,
`integrity-results.json`. Screenshots are in `output/playwright/after-*` and
`final-*`; scripts and original reference source remain in the ignored output
folder for local reproduction.

## Korean UX review

This is an engineering review, not customer research. Observed strengths are
explicit Korean status text alongside colors, stable navigation at all three
widths, local time, readable camera names, and real evidence links. Supporting
text was raised to #94A3B8 from the reference's darker slate colors. Most mobile
controls use a 44px minimum target; no animation is required to understand state.
Dark mode is the specified design; a light theme and commerce checkout are N/A.

Reviewer judgments (0–100): first impression/premium appearance 88, palette 90,
cards/hierarchy 88, typography/Korean readability 84, spacing 88, brand 90,
navigation 88, responsive behavior 88, trust/data clarity 90, localization 88,
accessibility 82. Confidence is medium: desktop browser evidence covers the
listed sizes and flows; it is not physical mobile-device or assistive-technology
certification. Purchase motivation and checkout are N/A.

The relevant benchmark principles are consistent type hierarchy from
[Toss typography](https://tossmini-docs.toss.im/tds-mobile/foundation/typography/)
and text in addition to color from
[NAVER accessibility](https://accessibility.naver.com/accessibility/).
These are public guidance, not a claim of measured Korean customer preference.
Commerce-specific flows from Coupang, MUSINSA, Naver Shopping and 오늘의집 do not
map to a local industrial camera console; no checkout patterns were copied.
The Pet Friends public service was unavailable during the benchmark check.

## Limits

Physical USB cameras, network RTSP/DVR/NVR devices and ONVIF hardware were not
available for interoperability testing. ONVIF S/T evidence here is a local SOAP
contract fixture plus existing protocol unit tests. Codec, authentication and
network behavior still require testing with the actual devices. The MacBook
camera and genuine archived footage were tested locally; no live fire was used.

This UI work does not improve detector accuracy or establish safety performance.
Existing missed detections and false positives remain documented in
`DETECTION_QUALITY.md`. A video can end before temporal confirmation; empty
boxes or alerts must never be fabricated to fill the design. History can contain
legacy candidates and snapshots that have been manually removed from disk.
