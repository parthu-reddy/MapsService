---
name: check-staging
description: Read-only health check of the Oracle staging stack: services, pinned image digests, public verification and live capabilities.
---

# Check staging

Read-only; safe to run any time.

```bash
python3 scripts/deploy/stack.py status    # every service running and healthy
python3 scripts/deploy/stack.py images    # every container runs its pinned digest, linux/arm64
python3 scripts/deploy/stack.py verify    # through Cloudflare: edge, sign-in, origin lock (writes a receipt)
curl -s https://maps.labouffe.in/api/v1/capabilities | python3 -m json.tool
```

Report each command's result and the receipt path `verify` prints. In capabilities, read `features.<name>.available`
and `reason`. Expected today: `postal`, `routing`, `search` true. `map`, `editing`, `terrain` are false until release
admin, private areas/routing and terrain are composed on staging; that is a known gap, not a regression.

`images` failing means the host runs something other than the pins: report which, then the `deploy-staging` skill fixes it.
