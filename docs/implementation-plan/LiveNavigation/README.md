# Live navigation after directions

Written 26 December 2026. **Phase 1 is live since 26 December 2026, 18:17 IST (`b98e890eb`), marked Beta.** It has not been tried on a real phone or a real trip. **Phases 2 and 3, a new route by itself and voice, are live since 26 December 2026, 21:03 IST (`6f2e2de30`, pins `649b7dd4a`).** Phase 4 is a plan only. Pictures: [mockup.html](mockup.html) (open it in a browser).

**Goal.** After getting directions, a clear **Start** button opens a driving view: the next turn in large type, the map turned the way you
are going, the time left, spoken turns, and a new route when you leave the old one.

**The main limit.** This is a web page. On iPhone and Android it can guide only while it is **open on a lit screen**. When the screen locks or
you switch to another app, the page gets no positions. Google Maps does not have this limit because it is an installed native app. No phase below
removes it. The page can only keep the screen on, say so before the trip, and recover well when you come back.

## Phases

| Phase | What you can do after it | Server change |
| --- | --- | --- |
| [1 Start and follow](Phase1_StartAndFollow/plan.md) | Start a car trip between two places, follow it by eye, see when you leave the route | None |
| [2 Off route and new route](Phase2_OffRouteAndNewRoute/plan.md) | Get a new route by itself, in the direction you are driving | The first stop may carry a heading |
| [3 Voice](Phase3_Voice/plan.md) | Hear the turns, and mute them | Three spoken texts for each turn |
| [4 Stops, walking and comfort](Phase4_StopsWalkingAndComfort/plan.md) | Trips with several stops, on foot or by bicycle, through tunnels, in landscape, with measured battery use | None |

Phase 1 is useful alone and can ship alone. Phases 2 and 3 each need Phase 1 and not each other. Phase 4 needs all three.

## What the code and the browsers give today

| Fact | Source, read 26 December 2026 |
| --- | --- |
| Each turn has a type, up to 4 street names, a written instruction, its distance and time, and its first and last shape point. A roundabout has its exit number where the engine gives one. | `Maneuver` in `internal/routinggraph/route.go`; `apps/web/src/map/directions.ts` |
| Each leg has every shape point, up to 32,000 for India. | `CountryRouteVertexLimit` |
| Each turn has up to three texts for speech, since Phase 3. The engine writes them. | `SayAhead`, `SayNow` and `SayAfter` in `internal/routinggraph/route.go` |
| **Lanes, signs, speed limits and turn angles are not in the answer.** | `Maneuver` in `internal/routinggraph/route.go` |
| The written text is English: every request asks for `en-US`. | `directions.go`, `route.go`, `profile_candidate.go` |
| A stop was only longitude and latitude. Since Phase 2 the first stop may also have a heading. | `RouteStop` in `internal/routinggraph/heading.go` |
| The route engine works on 2 requests at a time. A third waits 250 ms, then gets "busy". A route under 50 km may take 4 s. | `CountryEngineSlots`, `SlotWait`, `directionsTimeout` |
| One route took 58 ms (median) and 740 ms (p95) at the engine, measured on 8 pairs. Our own checks of the route come on top. | LiquidGlassMapsUX Phase 6 checklist, P6.2 |
| The gateway counts requests for directions by the visitor's network address. | `MapsGatewayFilter` in ApiGateway |
| Times come from a fixed model. There is no live traffic, and the answer says so. | `eta_model: static_model`, `live_traffic: false` |
| India routing is marked as development: legal and geographic checks are not complete. | The text in `DirectionsLevel.tsx`; `production_admitted: false` |
| Motorcycle and scooter are not offered. A separate, deferred plan (RS14) holds them. | `routes.go`; `research-report-supplemental-plan/03_RoutingExtensions/Phase14…` |
| Following already exists for Locate me: it watches the position, turns the map and stops when you move the map. | `follow` in `apps/web/src/map/useLocation.ts` |

What browsers allow, from their documentation. **None of it was tried on a phone.**

| Need | iPhone | Android Chrome |
| --- | --- | --- |
| Position with the page hidden or the screen locked | No. The [standard](https://www.w3.org/TR/geolocation/) gives positions only to a visible page. WebKit [closed the request](https://bugs.webkit.org/show_bug.cgi?id=193946) for later. | [No](https://developer.chrome.com/blog/one-time-permissions) |
| Keep the screen on | From iOS 16.4 in Safari; in a Home Screen web app [only from 18.4](https://webkit.org/blog/16574/webkit-features-in-safari-18-4/). It ends when the page is hidden, and the phone may refuse it [to save power](https://www.w3.org/TR/screen-wake-lock/). | Yes, with the same two limits |
| Speech | Only [after a press](https://raw.githubusercontent.com/WebKit/WebKit/main/Source/WebCore/Modules/speech/SpeechSynthesis.cpp). It [lowers other sound](https://bugs.webkit.org/show_bug.cgi?id=278598). Reported to stop on lock. | Only after a press |
| Lock the screen's direction, vibrate | [No](https://caniuse.com/mdn-api_screenorientation_lock), [no](https://caniuse.com/vibration) | Yes in full screen; yes |
| Direction of travel | Given while moving, empty when standing still | The same |

**Would an installed web app (Add to Home Screen) help?** We found nothing that says it gets positions or speech while hidden. It would hide the
browser's bars and it allows notifications, but a notification cannot supply a position. It is not worth a phase now. Only a native app removes the limit.

**Not known until a real phone is tried:** whether the silent switch mutes speech; how often iPhone asks again for location; which voices a phone
offers to a page; how well a watch recovers after a lock; heat and battery.

## What changes in the privacy design

Today the page asks for a position only after a press, and follows the device only after a second press on Locate me.
[Phase 6 of the map design](../LiquidGlassMapsUX/Phase6_Directions/plan.md) left navigation out because it needs the position all the time.

**The change:** pressing Start lets the page read the position continuously until that trip ends. The rules:

1. **Only a press on Start begins it.** Never a link, a reload, a saved route or a granted permission.
2. **It ends** on End, on arrival, when the page closes or reloads, when location is turned off for the site, and after 15 minutes without movement
   (the page asks first, and ends the trip a minute later without an answer).
3. **Positions stay in the page's memory.** Only the latest few are kept. Never in the address, browser history, storage, logs, errors or a shared link.
   A reload therefore ends the trip.
4. **Two things do reach the server, and the page says so before the first trip.**
   - *A new route* sends one position and the direction, as its first stop. From Phase 2 this happens **without a press**, and the words before the trip say so.
     They are shown again to everyone who read the old ones. No log on the way holds a position (Phase 2 plan, "The logs on the way").
   - *Map tiles* are loaded for where you are, so the tile requests show the area you drive through. This is already so when Locate me follows you.
5. **The tab stays private afterwards,** as after Locate me: the view is neither remembered nor shared.
6. **No trip record.** No history, no analytics, no "improve the map" upload.
7. **Speech uses only voices that the browser calls local** (`localService`), because street names tell where you are. On iPhone these are the system's own voices. **On Android this
   is no proof:** Chrome calls every voice local, and the phone's speech engine may use an online voice. The words before the trip say so. This page sends the texts nowhere itself.

The Locate and Help texts that say location is used "only when you choose Locate me" change with Phase 1.

## Safety wording

The route data can be wrong, and nobody has checked the law for every road. Before the first trip the page says, once: *"Test navigation. Follow the road signs and
the law, not the map. Set it up before you drive."* The driving view has few, large buttons, and nothing in it needs typing. Arrival times always say **no live traffic**.

## Decisions only you can make

| # | Question | Recommendation |
| --- | --- | --- |
| D1 | May the page read your position continuously during a trip you started, under the rules above? | **Decided: yes, during a trip** (user, 26 December 2026) |
| D2 | A web page that must stay open, or a native iPhone and Android app? | **Decided: the web page first** (user, 26 December 2026) |
| D3 | Offer Start to every visitor while India routing is marked as development? | **Decided: every visitor, labelled "Beta"**, with the safety words above (user, 26 December 2026) |
| D4 | Phase 2: ask for a new route by itself, or only after a press? | **Decided: by itself** (user, 26 December 2026: "start phase 2, automatic rerouting"). At most once in 15 seconds, and a press after three failures, are this plan's defaults, not the user's words |
| D5 | Spoken language | **English first: this plan's default.** The user asked for the voice (26 December 2026) and named no language. Of the Indian languages the engine has only Hindi; Telugu, Tamil and Kannada would need our own texts |
| D6 | Motorcycle and scooter | **Not in this plan.** Until plan RS14 checks which roads they may use, do not offer the car route as a two-wheeler route |
| D7 | Who drives the test trips, and on which phone? | **You, or someone you name, with a passenger holding the phone.** Two short trips for each phase |

D1 to D4 are decided, and D5 has its default. The others can wait for their phase.

## Not in this plan

Live traffic, lanes, speed limits, speed cameras, offline maps, sharing a trip, CarPlay and Android Auto (native apps only), a compass for standing still.

## Check of this folder

```python
import pathlib, sys
root = pathlib.Path('docs/implementation-plan/LiveNavigation')
want = {'plan.md', 'checklist.md', 'validation.md'}
phases = sorted(p for p in root.iterdir() if p.is_dir())
bad = [p.name for i, p in enumerate(phases, 1) if not p.name.startswith(f'Phase{i}_') or {f.name for f in p.iterdir()} - {'mistakes_and_improvements.md'} != want]
print({'phases': len(phases), 'wrong': bad}); sys.exit(bool(bad) or len(phases) != 4)
```
