# Phase 3: voice

**Goal:** hear each turn in time to act, with one press to mute.

## The texts come from the engine

The engine already writes texts for speech, and our Go code drops them. Each turn gets three more fields, each at most 512 bytes:

| Field | From the engine | When it is spoken |
| --- | --- | --- |
| `say_ahead` | `verbal_transition_alert_instruction` | Well before the turn |
| `say_now` | `verbal_pre_transition_instruction` | Just before the turn |
| `say_after` | `verbal_post_transition_instruction` | After it, when the next turn is far |

They can be missing, and are then left out: a start has no `say_ahead`, and an end has no `say_after`. The saved-route rules, the contracts and `directions.ts` know them.

**Routes saved before this still open.** The first version of this plan warned that they might not. That was wrong: a turn without the texts is written exactly as before, so the
route's identity stays the same. Checked with a route that the code before the change had saved: the new code opens it and gives back the same bytes. Such a route has no texts to
speak, but a trip starts from a new calculation, not from a saved route.

Texts for walking and cycling are the same fields. Lanes are not part of this. The engine's documentation has an option for them; whether our version and India's map data give
useful lanes was not checked.

## When it speaks

The rules are in `apps/web/src/navigate/cues.ts`, and all their numbers in `SPEAK` at its top. They are first guesses, set with the replay. Real drives set them.

- `say_ahead` about 35 seconds before the turn, between 150 m and 2 km, with the distance: "In 300 metres, turn left onto Brigade Road." Only when both sentences fit before the turn.
- `say_now` about 8 seconds before the turn, or earlier when the sentence is long. It is said only if it ends 2 seconds before the turn. If only the short text fits, that one is said.
  If nothing fits, nothing is said, and the banner shows the turn.
- The engine joins most close turns itself ("Turn right onto Brigade Road. Then Turn right onto Church Street."). A turn at most 50 m behind such a sentence is not said again.
- `say_after` ("Continue for 2 kilometers.") within 80 m after a turn, when the next one is more than 1 km away.
- A trip or a new route opens with its first turn, or with "Continue for 2.0 kilometres." when that turn is far.
- Nothing twice, nothing for a turn already passed. A sentence ends in the middle when its turn, its route or its phase is over, and with End, Mute and a hidden page.
- Also spoken, once each: you left the route, a new route, no new route, your position is not sure, arrival, and a trip that ended by itself.

**It speaks about a turn only when the page is sure where the car is.** A wrong turn that is spoken is worse than one that is shown. So nothing about a turn is said

- with a position worse than 35 m, or one that jumps away from where the speed foretold, and for 3 seconds after that;
- for **8 seconds after a stretch without positions**, such as a tunnel;
- when the turn is nearer than the accuracy of the position, because it may be behind the car.

After 20 seconds of this the page says why it is quiet: "Your position is not sure. Follow the road signs."

## In the browser

- The first sentence is spoken **in the press on Start**, because an iPhone allows speech only after that.
- Only a voice with `localService` true is used: first `en-IN`, then the phone's own choice of English. If the phone has none, the page says "No voice on this phone" and guides by eye.
- [Safari](https://github.com/WebKit/WebKit/blob/main/Source/WebCore/platform/cocoa/PlatformSpeechSynthesizerCocoa.mm) lists only system voices, all as local.
  [Chrome on Android](https://github.com/chromium/chromium/blob/main/content/browser/speech/tts_android.cc) never marks a voice as remote, whatever the phone's engine does.
- Hiding the page may break speech until it is started again. On return the page stops what is left, and the next sentence starts fresh. If the browser says it cannot speak, or does not begin
  within 4 seconds, the Mute button turns into **Turn voice on**, whose press starts it again. Safari drops a sentence without a word when it wants a press.
- **On iPhone, music gets quieter while the page speaks.** The page cannot change that. Whether the silent switch mutes the voice is not known; the first real trip answers it.
- Mute is one press, large, and remembered on the device as on or off only.
- With a screen reader on, both would talk. The page cannot detect one, so Mute stops only the voice, and the reader keeps reading the banner.

## Language

English first (D5). The engine also has Hindi, and one route can be asked for in one language only. Hindi would need the page's own words in Hindi too, and street names are read as
they are written in the map. That is a later step, not a switch.
