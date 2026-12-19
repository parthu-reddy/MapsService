# P15-T025: screen-reader and readability check for a person

**Not done.** No person has run this. Automated checks cover accessible names, live regions, landmarks, keyboard order, focus
return, contrast and script glyphs (`tests/e2e/compatibility/client.spec.ts`); they cannot tell whether what is read aloud makes
sense. Use one screen reader per row. Physical phones are outside scope; desktop screen readers are enough.

| Row | Screen reader | Browser |
|---|---|---|
| A | VoiceOver (macOS, Cmd+F5) | Safari |
| B | VoiceOver (macOS) | Chrome |
| C | NVDA (Windows), if a Windows machine is available | Firefox |

For each step mark pass, or write down exactly what was read.

1. Load the app. Is the page title and the heading announced? Can you reach "Skip to map" first and land on the map region?
2. Move through the controls with Tab only. Does every control say what it does (no bare "button")?
3. Press "Browse visible features" and choose one. Are the list and the feature details announced?
4. Search for a place, then for a six-digit PIN. Is "Searching…" and then the result announced without moving focus?
5. Calculate directions. Are the status, the route summary and each instruction understandable?
6. Open the area studio. Is it announced as a dialog, is focus inside it, and does closing it return you to the opening button?
7. Enter longitude 181 and apply. Is the refusal announced, and does it say what to fix?
8. Turn the network off and search. Is the failure announced in plain words? Turn it on and retry.
9. In Streets and Dark, at 200% browser zoom: is all text readable, with nothing clipped or overlapping?
10. Find a place with a Kannada or Devanagari name. Are the letters and conjuncts joined correctly on the map and in text?

## Result

| Row | Date | Browser and screen reader versions | Failed steps and what was read | Name |
|---|---|---|---|---|
| A | | | | |
| B | | | | |
| C | | | | |
