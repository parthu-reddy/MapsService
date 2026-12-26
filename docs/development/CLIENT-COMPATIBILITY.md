# Client compatibility — P12-W05

`make compatibility-test` runs both root and `/maps-service/` through the existing
owned workflow harness. Each run uses capped disposable PostGIS/Go fixture
stores, current product TypeScript, native public asset serving and five exact
Playwright browser projects. Desktop compatibility runs use DPR 2; Pixel/iPhone
projects retain their pinned emulated device settings. Dependencies, browser
revisions, commands, source/build hashes, network/console and failure traces stay
in immutable run folders. Automatic retries are disabled. `--project` / `--grep`
on `scripts/compatibility/probe.py` are explicitly selective. Resume with
`scripts/compatibility/matrix.py --resume <report>` only for exact-current inputs
and retained artifacts.

Public search/postal responses replay hash-verified native captures. The
compatibility route interaction replays one retained native directions response
only after its complete request matches (including graph, profile and coverage
pins). This verifies keyboard/recovery rendering; fresh native routing legality
remains separate. Private area save/export checks use actual isolated stores
with fixed principals and do not establish authenticated product acceptance.
The native directions regression observes a clone of the current browser fetch
response. Requests and responses are unchanged; no retained body is replayed.
Protocol header observation still checks account-cookie omission. Missing
observed bodies still fail, and native cancellation, stop ordering and geometry
assertions remain required. The first protocol capture failures and selective
retries remain separate from the full current regression inventory.

The workspace exposes focusable map/tools/detail regions, shortcut links,
keyboard instructions, labelled canvas, visible focus and textual results. The
area dialog retains its existing Tab boundary and returns focus to its opener.
Vertex controls require a selected ring, and its coordinate text initializes in
a layout effect before it can receive input; a deferred initializer cannot
overwrite the first coordinate edit.
Both renderers explicitly retain MapLibre's native `trackResize`. The pinned
6.15 implementation already owns a throttled container ResizeObserver, skips an
unchanged initial notification and disconnects on map removal. An extra observer
would emit redundant movement and discard restored selections. Context loss
disables drawing/selection until restoration; forms and
results remain in owning React state. Unsupported graphics has a useful text
fallback and an explicit retry. Area map retry retains draft/canonical results
and does not close or recreate the editing form.
If a draft update arrives while the style is loading, its redraw stays pending
until idle; a completed redraw clears that flag. Repair previews also wait for
style readiness. Raster checks require the canonical polygon to be visible
after resizing, style changes, actual graphics restoration and area-map retry.
The drawing adapter unregisters in the canvas capture phase before MapLibre
destroys sources on context loss, then restarts after restored-style readiness;
queued frames must not write to destroyed sources.

Locate me and a directions stop ask for one fix, by a press. A device can give an
old or rough position first, so the page listens with watchPosition for at most
10 seconds, takes the first usable fix, and clears the watch on success, failure,
cancel and unmount. Only a second press on Locate me, or Start on a route, follows the device.
A trip begun with Start has one high-accuracy watch and one screen lock. Both end with End, arrival,
a refusal, a hidden page, a closed or left page, and 15 minutes without movement plus a minute without an
answer; a page that is seen again asks for both again. A position older than 10 s moves nothing in a
trip. Its positions stay in memory. Off the route the page asks for a new
one by itself: that sends one position, and the direction while driving, as the first stop (`navigate/reroute.ts`).
A request under way ends with the trip, on a hidden page and without a connection.
The voice (`navigate/speaker.ts`) uses `speechSynthesis` and only voices with `localService`. Its first sentence is spoken in the press on Start, because an iPhone allows
speech only after one. Chrome on Android calls every voice local, so there it is no proof that the text stays on the phone. A browser that refuses or stays silent for 4 s
gets the button Turn voice on. Mute is kept as `maps.trip-voice.v1`, and only as off.
A usable fix has finite WGS84 coordinates, a finite nonnegative uncertainty of
at most 1000 m and a receipt age from -5 s to 30 s inclusive. A time further ahead
than 5 s means that two clocks disagree; it is accepted only after three updates
that advance in step with the page's monotonic clock. A time further back than
30 s is always refused. When none is usable, the page says what was wrong with the
last one, offers Try again where that can help, and allows manual browsing. Accepted fixes declare uncertainty rounded up
in metres and age at receipt; they clear remembered public state and pause
sharing/persistence for the rest of the tab. Clear location and a supported
permission revocation event remove the marker and fence late callbacks. Clearing
a marker keeps sharing paused so its former centre cannot become a public link.
These are client engineering bounds, not positioning accuracy guarantees.
The legacy granted-fix regression uses browser permission/coordinate overrides
with an explicitly fresh platform-fixture timestamp. A pinned Firefox override
returned a timestamp almost 24 hours ahead of its page clock; the raw value and
correct rejection are retained. Real browser/device sensor timestamps remain
outside this synthetic granted-fix proof. Separate stale/future rejection tests
and inclusive age-boundary checks remain unchanged.

English is the current language scope. Physical Android/iOS touch/GPU/frame-time,
assistive-technology, full independent-origin product/private/session scenarios,
source/India and production acceptance remain open. See the OG25 human
responsibility files for exact future device evidence. No whole-unit lessons
file is due until the complete unit and applicable acceptance finish.

Choose verification from the changed dependency surface: focused reproduction
or unit checks first, then affected feature suites. Reuse passing evidence with
unchanged relevant inputs and artifacts. The broad composition below is the
closeout gate for this shared workspace/editor change, rather than a requirement
after each small edit. A recorder-only correction calls for its affected suite;
unrelated test-file globs are a conservative harness limitation, not evidence
that every product workflow changed. Retain that distinction when reporting
reruns and when refining dependency closures.

After a matrix, `python3 scripts/compatibility/validate.py --after-matrix <report.json>`
waits for that exact inventory and then runs both workflow
base paths and the affected native/browser/foundation/lifecycle/packaging gates
serially. Resolve the report path from actual command output. `--resume <driver
report>` passes the previous child reports to their exact-current reuse checks.
The lifecycle gate includes CI, so the driver does not run CI a second time.
