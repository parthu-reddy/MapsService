# Phase 3: no slow minutes after a deploy

**Goal.** The first minute of 1x traffic after a deploy meets the target. This covers the baseline minutes. The recovered minutes come after about
14 minutes of load and are already warm.

## Evidence

- Verified: in run `20261222T011433Z`, the first load after a deploy, the gateway used 0.81, 0.65, 0.63, 0.60 and 0.52 cores in the five baseline
  minutes. In the warm run before it, it used 0.52–0.53. No other tile service used more than its warm level.
- Verified: ApiGateway's Dockerfile raises four Java compile thresholds (`Tier4*`) tenfold. Its comment gives the reason: 22 Java services starting
  together on the Food Delivery server. On the Maps VM there is one. `compose.production.json` does not override it.
- Verified: containers had been up for 13 hours before that run. Waiting does not warm them; traffic does.
- **Inferred:** the extra CPU is Java running slow code until it is compiled. Step 1 checks this.

## Design

1. **Confirm the cause.** In a local container of the pinned gateway image with a stub tile server, send a fixed number of tile requests and measure
   CPU per request as they progress, once with the image's settings and once with Java's default thresholds. This compares the two settings with each
   other and does not measure staging performance. If the CPU per request does not fall as requests progress, stop and rewrite this phase.
2. **Choose the smallest fix that works:**
   - **A. Default thresholds on Maps**, through `JAVA_OPTS` for the gateway in `compose.production.json`. Keep the memory settings. Cheapest, no extra
     deploy step, but the first requests stay slower.
   - **B. Warm-up in the deploy.** After the health checks, `stack.py` sends a bounded number of tile requests through the proxy from the VM, and the
     deploy finishes when CPU per request is level. Costs deploy time. It must stay under the gateway's limit of 100 public requests/s per client.
   - Use A if step 1 shows it is enough; otherwise add B.
3. **Search** also starts cold: nominatim's open files rose from 218 to 784 in that run. That affects `search_poi` and one resource gate, not tiles.
   Report it here; do not widen this phase.

**Risk.** With default thresholds the gateway compiles sooner and may use more CPU in its first seconds.
