package ingestion

import "unicode/utf8"

// ValidateSourceJSON reuses the acquired-source duplicate/depth/reference guard
// for one separately bounded feature. It grants no dataset or source admission.
func ValidateSourceJSON(raw []byte) error {
	if len(raw) > 16<<20 {
		return issue(413, "PAYLOAD_TOO_LARGE", "feature")
	}
	if !utf8.Valid(raw) {
		return issue(400, "MALFORMED_JSON", "feature")
	}
	return strict(raw)
}
