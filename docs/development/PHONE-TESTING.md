# Phone, tablet and HTTPS preview testing

The map is a web application. Open the current **Open HTTPS map preview** link on
http://127.0.0.1:8820/ in Safari on an iPhone. The dashboard itself stays local.
The map's Mac-only development URL is http://127.0.0.1:8810/; localhost on a phone
refers to the phone, so that address cannot connect to the Mac.

## HTTPS preview

A Cloudflare Quick Tunnel gives a temporary `https://…trycloudflare.com` origin.
Cloudflared connects outbound to a separate map preview on Mac loopback port 8840.
Native routing/search remain on loopback; the existing 8810 map stays separate.
All map styles, glyphs, tiles and APIs use the explicit HTTPS public origin. The
preview does not infer its origin from incoming request headers.

The Mac, Docker native services, preview application and cloudflared must remain
running. The link is public to anyone who has it, changes when restarted, and has
no uptime guarantee. This is a public regional development map, with no private
identity/session administration or original source/production acceptance implied.

Pinned client metadata: `config/toolchain/cloudflared.json`. Lifecycle:

```sh
python3 scripts/regional/phone_preview.py serve
python3 scripts/regional/phone_preview.py status
python3 scripts/regional/phone_preview.py stop
```

The installed cloudflared archive and executable are SHA-256 checked against the
official release metadata. Build the preview application with the pinned Go
runtime into `.tools/regional/phone-preview/maps-release` before serving. The
supervisor records exact child ownership, a fresh heartbeat, logs and its current
URL in `.tools/regional/phone-preview/state.json`; normal cancellation cleans only
those children. A stopped/expired link requires a new URL and board update.

## Browser mobile/tablet mode

Use the browser's device toolbar/responsive design mode to choose phone or tablet
sizes and rotate the viewport. Test layout, labels, scrolling, touch-sized
controls, map pan/zoom, search/detail, route controls and recovery. Automated
runs reuse the existing Chromium Pixel and WebKit iPhone profiles and add a tablet
viewport to the same public regional journey. Record them as **emulated**.

This covers most repeatable UI checks without requiring manual physical-device
repetition. Browser emulation is not physical Safari, a real GPS sensor or actual
VoiceOver. Changing viewport size alone does not change a desktop browser into
an iPhone browser engine.

## Short real-iPhone checks

1. In Safari open the current HTTPS map URL. Record iPhone model, iOS/Safari,
   orientation, URL, UTC time and the build/source identifiers prepared by the
   agent. The regional development extent and incomplete postal states stay
   visible; this preview is not an all-India acceptance deployment.
2. Pan/pinch and select features; run the provided place/PIN searches and route;
   rotate portrait/landscape, switch styles and retry. Record clipping, keyboard,
   gesture conflicts, crashes/reloads or unreadable controls.
3. Exercise location allow/deny and later permission changes, plus manual
   continuation. HTTPS and browser permission are required. Record only controlled
   test coordinates and uncertainty/timestamps needed for the assertion; do not
   upload personal location history, credentials, cookies or device identifiers.
4. With VoiceOver, inspect meaningful labels, focus order, selection announcements
   and error/recovery controls. Device-only failures must retain exact steps and
   screenshots/recording instead of being described as a generic failed gate.
5. Save observations in OG25 `HumanResponsibility/resources/` with model/version,
   build/source, expected/actual result, date and screenshots/recordings. Agents
   receipt/hash the files and validate the relevant assertions separately.

Deferred private/area/identity journeys need their own later deployed build; the
public regional preview cannot accept them. Optional Safari Add to Home Screen
is another way to launch the website, not a separate native iPhone app.

References: [Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/),
[Geolocation secure contexts](https://developer.mozilla.org/en-US/docs/Web/API/Geolocation_API),
[Apple web app instructions](https://support.apple.com/guide/iphone/open-as-web-app-iphea86e5236/ios).

## Current verified preview — 26 October 2026

[Open the HTTPS regional map](https://promised-ppm-hall-struck.trycloudflare.com/).
This temporary address is also shown on the local board and may expire when the
Mac/tunnel stops. The exact runtime state remains in phone-preview/state.json.

The earlier public map journey passed all five desktop/emulated profiles before
the location correction and at the previous tunnel address. Historical receipt:
`evidence/P13/phone-preview-checks/20261026T152707.364258Z/report.json`.
The iPhone rotation regression now keeps the top release banner within the
viewport. Browser evidence includes secure context, exact asset MIME/hash/pins,
search/detail, directions, partial postal state and recovery. This is emulation,
not physical Safari/GPS/VoiceOver acceptance. See the short real-iPhone steps above.


### Tunnel restart — 26 October 2026

The temporary link above replaces the expired tomorrow-gazette address. All five retained Docker services were restarted. The preview supervisor is detached with fresh ownership/heartbeat; the new HTTPS index, readiness and release context passed. Receipt: `evidence/P13/runtime-restoration/20261026T162153.935039Z/report.json`. The earlier five-profile receipt remains unchanged historical build evidence; current focused checks are recorded separately.


### Location and regional coverage

Locate me requests one browser position after your action. A marker can only be
shown within this preview’s bounded Bengaluru coverage (77.55–77.66 E,
12.92–13.04 N). An accepted position outside that area now receives an explicit
outside-coverage message; the camera is not moved to an unrelated edge and no
off-screen marker is created. The preview cannot supply map data for the rest
of Bengaluru or India. Sharing remains paused after an accepted location fix,
including an outside-coverage fix. No actual user coordinates were collected
for this correction; verification uses owned browser sensor fixtures.


### Current location verification

Five current local desktop/emulated profiles pass the bounded-location journey;
one actual HTTPS WebKit iPhone-emulation run also passes. The full local Firefox
regional journey passes with the current build. The map now focuses an accepted
in-coverage marker after Locate me. Exact current receipts and retained first
failures: `evidence/P13/runtime-restoration/20261026T162153.935039Z/closeout.json`. This does not accept physical Safari/GPS/VoiceOver.
