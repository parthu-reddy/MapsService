# Phase 8 validation

```bash
python3 -m unittest tests.deploy.test_mapassets_build
python3 scripts/mapassets/build.py <new empty dir>
python3 scripts/testing/run.py --suite unit --package ./internal/mapassets/...
python3 scripts/testing/run.py --suite assets --project chromium-desktop --project webkit-ios-emulated
node --test --test-concurrency=1 tests/map/*.test.mjs
python3 scripts/testing/liquid_glass_ux.py phase8 --bundle <dir> --report <run>/report.json
```

`liquid_glass_ux.py phase8` asserts:

- **style_contrast:** it loads both styles with `json` and evaluates each label layer's `text-color` against its
  `text-halo-color` and the land, park and water fills at z10, z14 and z17. It evaluates `interpolate` and `step`
  expressions with a small evaluator in the script, which is unit-tested. Labels need ≥ 4.5:1 against their halo,
  and route-accent salience needs a contrast ≥ 3:1 against every road colour.
- **no_saturated_conflict:** no road or fill colour lies within ΔE2000 < 15 of `--color-maps-accent` (read from the
  pinned package theme).
- **scripts_render:** the Playwright assets suite renders one owned fixture label per script. The test compares the
  label canvas region against a blank-glyph render. Tofu, meaning identical boxes for distinct codepoints, fails.
  Shaped output must differ from the per-codepoint-isolated render for conjunct-bearing samples.
- **client_adaptation_gone:** `countryStyle.ts` does not exist, and no AST node calls `structuredClone` on
  a `StyleSpecification`.
- **reduced_motion:** in a Playwright run with `reducedMotion: 'reduce'`, an injected `Map.prototype` spy records no
  `easeTo` or `flyTo` call with a duration > 0. Every sheet transition has a computed `transition-duration` of `0s`.
- **copy_complete:** every JSX text literal in the shell (parsed AST) comes from `copy.ts` keys. Required
  procedure strings from phase 1 exist verbatim in `copy.ts`.

Seen failing first: a low-contrast label, a red road near the accent hue, a removed Tamil font-face (tofu), a
`flyTo` with a duration under reduced motion, and a hard-coded string.
