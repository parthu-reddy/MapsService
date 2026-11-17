# PR #24 review preflight

Reviewed source and acceptance against Maps main `64e3c611` and submitted PR head
`1e998dc4`. The submitted batch is already marked passed, so the preflight
correctly refuses to treat it as a new campaign. The submitted finish command
passes, but its direct report references needed separate verification.

CP-006, CP-018, CP-022, CP-044, CP-046, CP-048, CP-049, CP-050, CP-051 and CP-052
apply. Reuse the original actor setup, native area edit/archive/access cases,
existing response reauthorization and relay unit tests, and exact unchanged Go
and Java images if their recorded IDs match. Rebuild the web bundle from the
reviewed tree. Run one owned live stack and one Chromium group covering all nine
original procedures and the six earlier shared-actor originals. Expected wall
time is about 8–10 minutes, including the real five-minute idle expiry.

The affected assertions add a PostgreSQL barrier during replay response
materialisation, an actual expired write through the composed API, explicit
cross-account form cleanup, and authenticated rejection of SQL/query parameters.
Reuse the existing unit session suite for the alternate sign-in entry point and
existing Go suites for identity, permission, read, replay and overlay transport.
One heavy local fixture at a time. Web and E2E type checks and Go unit tests may
run while the browser waits for the idle clock. Retain failed attempts and use a
selective retry when the rest of a run remains valid.

The deeper backend review found a saved-area edit-only grant can commit an edit
and then fail while fetching the private response. The product HTTP repository
now requires private read plus edit in the same authority transaction. Other
domain mutations use their existing permission policy. The native gate reuses
`scripts/arearevisions/probe.py` and covers the denied write's revision and
audit effects, authorization before or after revoke, and first-byte release
for both GET and replay. Existing Go unit cases pin durable command bytes and
compile the existing HTTP adapters.

The backend change affects the composed edge image. Rebuild the Go images from
the review commit, retain the verified exact Java image IDs, and run the same
shared-actor Chromium group once on the rebuilt stack. The earlier live attempt
remains evidence about the submitted backend and the reviewed web bundle.
