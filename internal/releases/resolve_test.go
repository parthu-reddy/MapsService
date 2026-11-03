package releases

import (
	"context"
	"encoding/json"
	"errors"
	"testing"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
)

type resolveRecord struct {
	raw, payload        []byte
	payloadHash         string
	eligible, synthetic bool
}
type resolveRow struct {
	record resolveRecord
	err    error
}

func (r resolveRow) Scan(dest ...any) error {
	if r.err != nil {
		return r.err
	}
	*(dest[0].(*[]byte)) = r.record.raw
	*(dest[1].(*[]byte)) = r.record.payload
	*(dest[2].(*string)) = r.record.payloadHash
	*(dest[3].(*bool)) = r.record.eligible
	*(dest[4].(*bool)) = r.record.synthetic
	return nil
}

type resolveTx struct {
	pgx.Tx
	records                 map[string]resolveRecord
	batches, serial, queued int
	closed                  bool
	closeError              error
}

func (t *resolveTx) QueryRow(_ context.Context, _ string, args ...any) pgx.Row {
	t.serial++
	r, ok := t.records[args[0].(string)]
	if !ok {
		return resolveRow{err: pgx.ErrNoRows}
	}
	return resolveRow{record: r}
}
func (t *resolveTx) SendBatch(_ context.Context, b *pgx.Batch) pgx.BatchResults {
	t.batches++
	t.queued += b.Len()
	t.closed = false
	rows := make([]resolveRow, 0, b.Len())
	for _, q := range b.QueuedQueries {
		r, ok := t.records[q.Arguments[0].(string)]
		if !ok {
			rows = append(rows, resolveRow{err: pgx.ErrNoRows})
		} else {
			rows = append(rows, resolveRow{record: r})
		}
	}
	return &resolveResults{owner: t, rows: rows}
}

type resolveResults struct {
	pgx.BatchResults
	owner *resolveTx
	rows  []resolveRow
}

func (r *resolveResults) QueryRow() pgx.Row { row := r.rows[0]; r.rows = r.rows[1:]; return row }
func (r *resolveResults) Close() error      { r.owner.closed = true; return r.owner.closeError }

// Distinct wire-budget/freshness contract; reuse independent fixture descriptors.
// Native release tests separately exercise the real protocol, row locks, roles,
// rejection/readmission, changed payloads, retirement and connection recovery.
func TestResolveBatchesFreshChecksAndClosesEveryOutcome(t *testing.T) {
	m, artifacts, payloads := fixture("batch-a", 86400)
	tx := &resolveTx{records: map[string]resolveRecord{}}
	for kind, a := range artifacts {
		raw, _ := json.Marshal(a)
		tx.records[m.Components[kind].SHA256] = resolveRecord{raw, payloads[kind], a.PayloadSHA256, true, true}
	}
	s := Store{Engineering: true}
	ctx := context.Background()
	if e := s.resolve(ctx, tx, m); e != nil {
		t.Fatal(e)
	}
	if tx.batches != 1 || tx.serial != 0 || tx.queued != 21 || !tx.closed {
		t.Fatalf("artifact checks require one bounded batch, got batches=%d serial=%d queued=%d closed=%v", tx.batches, tx.serial, tx.queued, tx.closed)
	}
	hash := m.Components["tiles"].SHA256
	original := tx.records[hash]
	bad := original
	bad.eligible = false
	tx.records[hash] = bad
	if e := s.resolve(ctx, tx, m); e != ErrGate || !tx.closed {
		t.Fatal("live rejection/cache/drain", e, tx.closed)
	}
	bad = original
	bad.payload = []byte("changed byte fixture")
	tx.records[hash] = bad
	if e := s.resolve(ctx, tx, m); e != ErrCompatibility || !tx.closed {
		t.Fatal("payload integrity/drain", e, tx.closed)
	}
	bad = original
	bad.raw = append([]byte(" "), bad.raw...)
	tx.records[hash] = bad
	if e := s.resolve(ctx, tx, m); e != ErrCompatibility || !tx.closed {
		t.Fatal("warm parsed descriptor skipped fresh raw SHA", e, tx.closed)
	}
	delete(tx.records, hash)
	if e := s.resolve(ctx, tx, m); e != ErrGate || !tx.closed {
		t.Fatal("missing artifact/drain", e, tx.closed)
	}
	tx.records[hash] = original
	tx.closeError = errors.New("private protocol canary")
	if e := s.resolve(ctx, tx, m); e != access.ErrUnavailable || !tx.closed {
		t.Fatal("protocol close failure", e, tx.closed)
	}
}
