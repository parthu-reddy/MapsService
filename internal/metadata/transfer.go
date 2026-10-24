package metadata

import (
	"bytes"
	"encoding/json"
	"io"
)

// A transfer carries inert content and its domain-owned version context. It
// carries no ownership, ACL, approval, lifecycle, history or executable policy.
// A domain adapter must validate Context under current authority before import.
const TransferBytes = 131072

type Transfer struct {
	raw      []byte
	key      string
	document Document
	context  []byte
}

func (t Transfer) JSON() []byte       { return bytes.Clone(t.raw) }
func (t Transfer) SourceKey() string  { return t.key }
func (t Transfer) Document() Document { return t.document }
func (t Transfer) Context() []byte    { return bytes.Clone(t.context) }

func NewTransfer(key string, d Document, context json.RawMessage) (Transfer, error) {
	raw, e := json.Marshal(struct {
		Schema  int             `json:"schema_version"`
		Key     string          `json:"source_key"`
		Record  json.RawMessage `json:"record"`
		Context json.RawMessage `json:"context"`
	}{1, key, d.JSON(), context})
	if e != nil {
		return Transfer{}, issue(400, "INVALID_TRANSFER")
	}
	return DecodeTransfer(bytes.NewReader(raw))
}

func DecodeTransfer(r io.Reader) (Transfer, error) {
	m, e := decodeLimit(r, TransferBytes)
	if e != nil {
		return Transfer{}, e
	}
	key, ok := identifier(m["source_key"])
	if !ok || !keys(m, "schema_version", "source_key", "record", "context") || m["schema_version"] != json.Number("1") {
		return Transfer{}, issue(400, "INVALID_TRANSFER")
	}
	if _, ok := m["context"].(map[string]any); !ok {
		return Transfer{}, issue(400, "INVALID_TRANSFER")
	}
	ctx, e := json.Marshal(m["context"])
	if e != nil || len(ctx) > RecordBytes {
		return Transfer{}, issue(413, "PAYLOAD_TOO_LARGE")
	}
	raw, e := json.Marshal(m["record"])
	if e != nil {
		return Transfer{}, issue(400, "INVALID_TRANSFER")
	}
	d, e := DecodeRecord(bytes.NewReader(raw))
	if e != nil {
		return Transfer{}, e
	}
	// Keep a unique canonical record representation without converting numbers.
	m["record"] = json.RawMessage(d.JSON())
	raw, e = json.Marshal(m)
	if e != nil || len(raw) > TransferBytes {
		return Transfer{}, issue(413, "PAYLOAD_TOO_LARGE")
	}
	return Transfer{raw, key, d, ctx}, nil
}
