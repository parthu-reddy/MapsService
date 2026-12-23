package database

import (
	"encoding/json"
	"strings"
	"testing"
)

func TestSchemaWindowRequiresExactReviewedFutureAndContractBounds(t *testing.T) {
	installed, err := load(files)
	if err != nil {
		t.Fatal(err)
	}
	w, all, err := parseWindow(schemaWindowJSON, installed)
	if err != nil || w.Minimum != 35 || w.Consumer != 35 || len(all) != 35 {
		t.Fatal("default exact window")
	}
	good := schemaWindow{Version: 1, Minimum: 31, Consumer: 32, Future: []schemaIdentity{{36, "0036_reviewed_addition.sql", strings.Repeat("a", 64)}}, Contracts: []schemaContract{{32, 32}}}
	raw, _ := json.Marshal(good)
	w, all, err = parseWindow(raw, installed)
	if err != nil || w.Minimum != 31 || len(all) != 36 || all[35].sql != "" {
		t.Fatal("explicit pinned future")
	}
	for name, mutate := range map[string]func(*schemaWindow){
		"minimum_above_installed":  func(w *schemaWindow) { w.Minimum = 36 },
		"negative_minimum":         func(w *schemaWindow) { w.Minimum = -1 },
		"consumer_below_minimum":   func(w *schemaWindow) { w.Consumer = 29 },
		"consumer_above_installed": func(w *schemaWindow) { w.Consumer = 36 },
		"future_gap":               func(w *schemaWindow) { w.Future[0].Version = 37 },
		"future_name_version":      func(w *schemaWindow) { w.Future[0].Name = "0032_other.sql" },
		"future_path":              func(w *schemaWindow) { w.Future[0].Name = "../0036_escape.sql" },
		"future_bad_hash":          func(w *schemaWindow) { w.Future[0].SHA256 = strings.Repeat("A", 64) },
		"contract_future":          func(w *schemaWindow) { w.Contracts[0].Migration = 36 },
		"contract_floor":           func(w *schemaWindow) { w.Contracts[0].MinimumConsumer = 33 },
		"contract_zero":            func(w *schemaWindow) { w.Contracts[0].MinimumConsumer = 0 },
		"contract_duplicate":       func(w *schemaWindow) { w.Contracts = append(w.Contracts, w.Contracts[0]) },
	} {
		t.Run(name, func(t *testing.T) {
			var v schemaWindow
			_ = json.Unmarshal(raw, &v)
			mutate(&v)
			b, _ := json.Marshal(v)
			if _, _, err := parseWindow(b, installed); err != ErrSchemaCompatibility {
				t.Fatal("invalid window admitted")
			}
		})
	}
	for _, raw := range []string{`null`, `{}`, `{"version":2}`, `{"version":1,"untrusted":true}`, `{"version":1} {}`, strings.Repeat(" ", 16385)} {
		if _, _, err := parseWindow([]byte(raw), installed); err != ErrSchemaCompatibility {
			t.Fatal("invalid compiled descriptor admitted")
		}
	}
}
