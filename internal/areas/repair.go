package areas

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"regexp"

	"mapsservice.local/maps/internal/access"
)

const RepairAlgorithm = "postgis_makevalid_v1"
const RepairReason = "Topology repair accepted from the displayed preview."

var repairHashPattern = regexp.MustCompile(`^[0-9a-f]{64}$`)

type RepairProvenance struct {
	Revision      int64  `json:"revision"`
	InputSHA256   string `json:"input_sha256"`
	PreviewSHA256 string `json:"preview_sha256"`
	Algorithm     string `json:"algorithm"`
	Reason        string `json:"reason"`
}

func repairHash(raw []byte) string {
	h := sha256.Sum256(raw)
	return hex.EncodeToString(h[:])
}

// The acceptance pins the complete canonical document and validation context,
// including exact metadata lexemes, geometry, metrics and coverage/source policy.
func repairPreviewHash(input string, document []byte, summary GeometrySummary) string {
	raw, _ := json.Marshal(struct {
		Input, Document, Algorithm string
		Summary                    GeometrySummary
	}{input, repairHash(document), RepairAlgorithm, summary})
	return repairHash(raw)
}

// AcceptRepair is a separate mutation from read-only preview and ordinary save.
// The validator recomputes the preview inside the current authority transaction
// before a new effect. Durable retries retain the original committed receipt;
// the shared authority store still rechecks current actor/resource permissions.
func (s Repository) AcceptRepair(ctx context.Context, p access.Identity, id string, expected int64, key string, input Document, preview string) (access.Receipt, error) {
	if !repairHashPattern.MatchString(preview) {
		return access.Receipt{}, issue(400, "MALFORMED_REQUEST")
	}
	operation := "replace"
	if id == "" {
		if expected != 0 {
			return access.Receipt{}, issue(400, "MALFORMED_REQUEST")
		}
		var err error
		id, err = areaID(p, "repair-create", key)
		if err != nil {
			return access.Receipt{}, err
		}
		operation = "create"
	}
	return s.savePrepared(ctx, p, operation, id, expected, key, input, &preview)
}
