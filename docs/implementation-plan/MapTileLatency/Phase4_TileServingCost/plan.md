# Phase 4: make serving a tile cheaper

**Start only if** Phase 2's gate ended with exit 1: the generator's CPU was saved, but a minute is still over 100 ms or the recovered window is over
70 ms. Otherwise mark this phase as not needed.

Do the steps in order. Measure after each one and stop when the target is reached. If Phase 1 found one slow hop, start with the step for that hop.

## Step 1. CPU priority (C3)

Set `cpu_shares` for proxy, gateway, public and martin above the default 1024 in `compose.production.json`. Priority only matters when the host is
full, which is when tiles are slow. No CPU is saved, so something else waits longer.
- **Gain:** unknown. **Cost:** four settings.
- **Risk:** `search_poi` and `route_short` have little room. Both must stay on target, or the change is taken out.

## Step 2. Tiles from memory (C4) and more idle connections (C6)

- Keep the stored compressed bytes and their ETag in `internal/publicmaps`, limited by total bytes and evicting the least recently used. The key is the
  tile address within an immutable release, so nothing expires. Several requests for one missing tile share one read from Martin.
- Raise the container's memory limit by the size of the cache, and set `GOMEMLIMIT` for the public service, which has none today.
- Set `MaxIdleConnsPerHost` to 32, equal to the allowed connections.
- **Gain:** inferred, at most 0.1–0.2 cores: martin's 0.10 and part of public's 0.19.
- **Honesty of the result:** the test asks for only 1,168 different tiles, 145 MB, over and over. A cache of that size would answer nearly everything,
  which real traffic would not see. Measure twice: with the chosen size, and with a cache of 32 MB. Only the 32 MB result supports a claim about the
  service. Report the hit rate with every number.

## Step 3. Tiles skip the gateway (C5), only if the user chooses it

- Caddy sends `/public/<release>/` straight to the public service. This saves the gateway's share for 200 of its 220 requests/s: inferred, up to about
  0.4 cores.
- **What is lost:** the gateway's per-client limit (100/s) and total limit (1,000/s), its removal of credentials and client headers, and its request
  ID. The proxy would have to do each of these.
- **What else changes:** the proxy container joins the `app` network, where the private services listen.
- This goes against the current direction that Maps traffic uses the shared gateway
  ([15-JAVA-IDENTITY-GATEWAY-REUSE.md](../../15-JAVA-IDENTITY-GATEWAY-REUSE.md)). Do not start it without the user's yes.
