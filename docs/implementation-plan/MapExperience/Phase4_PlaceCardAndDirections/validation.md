# Phase 4 validation

```bash
node --test --test-concurrency=1 tests/map/*.test.mjs
python3 scripts/e2e/navigate.py
python3 scripts/testing/mutate.py tests/map/mutations/place-card.json --out DIRECTORY
```

- Every card has one filled button. No card shows a raw kind (`overture:`, `historic site`): checked over every kind in the index.
- Copy puts the shown address on the clipboard; Share gives a link that opens the same place.
- With the pin under the sheet, the map moves so that it shows.
- **Seen to fail:** a second filled button; a raw kind; a card that hides its pin.
