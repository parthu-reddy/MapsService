# Pinned OSM PBF messages

Exact generated messages and schemas from `github.com/qedus/osmpbf` v1.2.0,
verified by the Go module checksum recorded in `upstream.json`. Original files
and copyright/licence headers are unchanged. Only generated protocol messages
are used; the application adapter owns finite framing/decompression, cancellation
and the existing reference/projection/staging contracts. No external decoder
goroutines, C dependency or runtime download are introduced.

Upstream: https://github.com/qedus/osmpbf/tree/v1.2.0/OSMPBF
