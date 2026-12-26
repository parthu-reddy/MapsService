# Phase 3: mistakes and improvements

Written 26 December 2026, after the build and before any real trip. Add what the two real trips show (N3.9).

## Mistakes in the plan

- **It warned that routes saved earlier would not open.** They do. The warning came from reading the rule, not from opening such a route. Try it before warning.
- **"Only voices on the phone, so no text leaves it" cannot be promised on Android.** Chrome calls every voice local. A flag of a browser is a claim; read who sets it.
- **It asked for no wrong sentence at all.** The built rules leave one in 200 drives in town at 10 m noise. The replay now has that as its limit.

## Mistakes in the code

- **What is good enough for the picture is not good enough for the voice.** Without a rule of its own about the position, 66 of 200 drives in town had a wrong sentence at 40 m noise.
- **A turn was announced at the opening and again on the way.** A trip whose first turn is far now opens with "Continue for …".
- **Turns that the engine had joined were said again** when the car was slow enough to have the time.
- **Four planted defects survived the first tests:** a sentence of the old route, a turn already joined, turns passed over while muted, and speaking at once after a gap. The last
  test compared with the constant it should have checked. Write the number into the test.

- **The longer words before Start pushed the Start button out of sight.** The buttons are now in the fixed foot of the dialog, and only the text scrolls.
- **Two faults were seen only in the pictures, with every check green.** Renaming the note about the words before Start also renamed the class of their dialog, so its text lost its
  margins. Mute beside the open list of turns took the room of the banner, and the second line of a long street name was cut. Both have a browser check now. Look at the pictures.

## Known limits

- With a poor position the voice is quiet, and behind a tunnel up to 4 in 10 near turns are only shown. The driver is told once that the position is not sure.
- The speed of the voice (14 letters a second) is a guess.
- The texts say "kilometers", and the page's own words "kilometres". Heard, they are the same.

## For the next phases

- Tune `SPEAK` in `cues.ts` only with `replay.mjs --part voice`, and then with what the real trips show.
- `listen` in `tests/map/drive.mjs` gives every sentence of a drive with its time and turn.
- Page and server ship together: without the new server the page has no texts, and only its own sentences are spoken.
