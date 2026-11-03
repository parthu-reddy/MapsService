package releases

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"log/slog"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
)

type unavailableReadDB struct{}

func (unavailableReadDB) Begin(context.Context) (pgx.Tx, error) {
	return nil, errors.New("private-SQL-arguments-and-credentials")
}
func TestReadObservationClassifiesActualLookupFailureWithoutPrivateCause(t *testing.T) {
	var sink bytes.Buffer
	previous := retirementLog
	retirementLog = slog.New(slog.NewJSONHandler(&sink, nil))
	defer func() { retirementLog = previous }()
	if _, err := (Store{DB: unavailableReadDB{}}).Lookup(context.Background(), strings.Repeat("a", 64)); err == nil {
		t.Fatal("database failure passed")
	}
	var row map[string]any
	if json.Unmarshal(sink.Bytes(), &row) != nil || row["operation"] != "release_lookup" || row["stage"] != "begin" || row["error_kind"] != "dependency_unavailable" || len(row["run_id"].(string)) != 32 || strings.Contains(sink.String(), "private-") {
		t.Fatal("unsafe or unclassified observation", sink.String())
	}
	if row["duration_seconds"].(float64) < 0 || row["begin_seconds"].(float64) < 0 {
		t.Fatal("missing numeric elapsed")
	}
	allowed := map[string]bool{}
	for _, key := range []string{"time", "level", "msg", "operation", "stage", "run_id", "request_id", "context_state", "duration_seconds", "error_kind", "begin_seconds", "settings_seconds", "candidate_seconds", "components_seconds", "commit_seconds"} {
		allowed[key] = true
	}
	for key := range row {
		if !allowed[key] {
			t.Fatal("unreviewed diagnostic field", key)
		}
	}
	for _, id := range []string{strings.Repeat("b", 32), "private-untrusted-id", strings.Repeat("G", 32)} {
		sink.Reset()
		ctx, cancel := context.WithCancel(WithReadCorrelation(context.Background(), id))
		cancel()
		_, _ = (Store{DB: unavailableReadDB{}}).Lookup(ctx, strings.Repeat("a", 64))
		if json.Unmarshal(sink.Bytes(), &row) != nil || row["context_state"] != "canceled" || row["error_kind"] != "context_unavailable" {
			t.Fatal("missing cancellation diagnosis", sink.String())
		}
		want := ""
		if id == strings.Repeat("b", 32) {
			want = id
		}
		if row["request_id"] != want || strings.Contains(sink.String(), "private-") {
			t.Fatal("correlation was lost or untrusted text logged", sink.String())
		}
	}
}
func TestReadObservationShowsSlowStageAndKeepsFastSuccessQuiet(t *testing.T) {
	var sink bytes.Buffer
	previous := retirementLog
	retirementLog = slog.New(slog.NewJSONHandler(&sink, nil))
	defer func() { retirementLog = previous }()
	fast := newReadObservation("release_lookup")
	fast.finish(context.Background(), nil)
	if sink.Len() != 0 {
		t.Fatal("unbounded fast-path logging")
	}
	slow := newReadObservation("release_lookup")
	slow.started = slow.started.Add(-time.Second)
	slow.previous = slow.started
	slow.stage(3)
	slow.finish(WithReadCorrelation(context.Background(), strings.Repeat("c", 32)), nil)
	var row map[string]any
	if json.Unmarshal(sink.Bytes(), &row) != nil || row["error_kind"] != "slow_operation" || row["stage"] != "components" || row["begin_seconds"].(float64) < 1 {
		t.Fatal("slow stage missing", sink.String())
	}
}
