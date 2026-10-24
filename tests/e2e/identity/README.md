# Identity inventory

Use `python3 scripts/e2e/identity.py` and repeat at `--base /maps-service/` for
the configured external subpath. `--project chromium-desktop` selects a recorded
subset. See [protocol, privacy, ownership and limits](../../../docs/development/IDENTITY.md).

The actual UI controls drive login/MFA/logout. Direct session reads only observe
server outcomes. Native callback fault probes are recorded separately and are
not counted as rendered user journeys.
