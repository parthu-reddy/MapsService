# Phase 4 validation

The pinned commit is reachable from a remote branch, and the pin reproduces:

```bash
git -C <FoodDeliveryAppUI clone> fetch origin
git -C <FoodDeliveryAppUI clone> branch -r --contains "$(python3 -c "import json;print(json.load(open('apps/web/labouffe-ui.pin.json'))['commit'])")"
```

The second command must list at least one branch. Then:

```bash
python3 scripts/dev/labouffe_ui.py check
```

The PR has a top-level comment for every push. Check with `gh pr view <n> --json comments`: the
number of comments mentioning each pushed SHA must be at least 1.

Deploy, only after approval:

- `python3 scripts/deploy/ship.py` exits 0.
- Its receipt records the web build key that the new pin produced.
- `check-staging` reports that the web bundle is live.

Then check `https://maps.labouffe.in/` on the in-app browser, at desktop width and at a 375px width:

- Sign in opens the sheet named "Sign in".
- The phone field and the "Send One-Time OTP" button are inside the viewport.
- No request is sent until the user submits.
