# Compressed request bodies — batch decisions

- 3 December 2026, user ("Accept compressed"): Maps ingress accepts `Content-Encoding` request bodies again with the limit
  on the decompressed size. This replaces the 25 November refusal in ApiGateway (`33ef230`) and the Go edge.
- Design (no toggle, replaced in one step): the gateway inflates a gzip body once, bounded by the route limit on the wire and
  again after expansion, and forwards the decompressed body; the edge decodes the same way on its direct path. The gateway's
  per-route limits now equal the edge's, so an expansion is refused before the edge resolves identity.
- XC-T026 stays parked; P15-T007 runs on Oracle in another session; P14-T023 is still unmet (no passed rated run A).
