# Phase 3 validation

```bash
npm --prefix apps/web run build
node --test --test-concurrency=1 tests/map/*.test.mjs
python3 scripts/testing/liquid_glass_ux.py   # existing gates; read its options in the first step
python3 scripts/testing/mutate.py tests/map/mutations/search-bar.json --out DIRECTORY
```

- The built page has exactly **one** search field and no button named like it, in every level.
- Typing needs one tap from the first screen. Back, Escape and the browser's Back each close the list and keep the map where it was.
- Every control is at least 44 px and has a name; contrast passes over light and dark map colours.
- Text at 200% and a 320 px screen lose nothing.
- **Seen to fail:** put the second field back; let a late suggestion replace a newer one; store a private result in the recent searches.
