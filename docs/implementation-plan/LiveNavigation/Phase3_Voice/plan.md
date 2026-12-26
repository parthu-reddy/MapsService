# Phase 3: voice

**Goal:** hear each turn in time to act, with one press to mute.

## The texts come from the engine

The engine already writes texts for speech, and our Go code drops them. Each turn gets three more fields, each at most 512 bytes:

| Field | From the engine | When it is spoken |
| --- | --- | --- |
| `say_ahead` | `verbal_transition_alert_instruction` | Well before the turn |
| `say_now` | `verbal_pre_transition_instruction` | Just before the turn |
| `say_after` | `verbal_post_transition_instruction` | After it, when the next turn is far |

They can be missing, for example at the end, and are then left out. The saved-route rules, both contracts and `directions.ts` change in the same commit.
**A saved route made before this may no longer open,** as after Phase 6 of the map design, because a route's identity covers its turns. Check this first and tell the user.

Texts for walking and cycling are the same fields. Lanes are not part of this. The engine's documentation has an option for them; whether our version and India's map data give
useful lanes was not checked.

## When it speaks

- `say_ahead` at about 35 seconds before the turn, between 150 m and 2 km; `say_now` at about 8 seconds, between 30 m and 200 m. The page adds the distance: "In 300 metres, turn left onto Brigade Road."
- When two turns are close, the engine's text already joins them ("then turn right"). The second one's `say_ahead` is skipped.
- A new sentence replaces one that is out of date. Nothing is spoken twice, and nothing for a turn already passed.
- Also spoken: the route is being changed, position lost for 20 seconds, arrival.
- The times are first guesses. Real drives set them.

## In the browser

- The first sentence is spoken **in the press on Start**, because an iPhone allows speech only after that.
- Only a voice with `localService` true is used: first `en-IN`, then any English. If the phone has none, the page says "No voice on this phone" and guides by eye.
- Hiding the page may break speech until it is started again. On return the page stops what is left, and the next sentence starts fresh. If the browser says it cannot speak, the Mute button turns
  into **Turn voice on**, whose press starts it again.
- **On iPhone, music gets quieter while the page speaks.** The page cannot change that. Whether the silent switch mutes the voice is not known; the first real trip answers it.
- Mute is one press, large, and remembered on the device as on or off only.
- With a screen reader on, both would talk. The page cannot detect one, so Mute stops only the voice, and the reader keeps reading the banner.

## Language

English first (D5). The engine also has Hindi, and one route can be asked for in one language only. Hindi would need the page's own words in Hindi too, and street names are read as
they are written in the map. That is a later step, not a switch.
