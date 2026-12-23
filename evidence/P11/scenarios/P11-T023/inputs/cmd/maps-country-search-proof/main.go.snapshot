// Private native-namespace source proof. No request can select a database,
// credentials, query, source marker, engine or publication action.
package main

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/countrysearch"
)

func handler() http.Handler {
	gate := make(chan struct{}, 2)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store")
		if r.URL.Path != "/proof" || r.URL.RawQuery != "" || r.URL.ForceQuery || r.Method != "GET" {
			http.NotFound(w, r)
			return
		}
		var token [16]byte
		rand.Read(token[:])
		id := hex.EncodeToString(token[:])
		w.Header().Set("X-Request-ID", id)
		at := time.Now()
		unavailable := func() {
			slog.Error("country_search_proof_failed", "operation", "country_search_proof", "stage", "readonly_source_marker", "request_id", id, "duration_seconds", time.Since(at).Seconds(), "error_kind", "native_database_unavailable")
			w.WriteHeader(503)
		}
		select {
		case gate <- struct{}{}:
			defer func() { <-gate }()
		default:
			w.WriteHeader(429)
			return
		}
		ctx, cancel := context.WithTimeout(r.Context(), 2*time.Second)
		defer cancel()
		config, e := pgx.ParseConfig("host=/var/run/postgresql dbname=nominatim user=www-data sslmode=disable")
		if e != nil {
			unavailable()
			return
		}
		config.ConnectTimeout = time.Second
		config.RuntimeParams["default_transaction_read_only"] = "on"
		config.RuntimeParams["statement_timeout"] = "1500"
		config.Password = ""
		conn, e := pgx.ConnectConfig(ctx, config)
		if e != nil {
			unavailable()
			return
		}
		defer conn.Close(ctx)
		var proof countrysearch.Marker
		e = conn.QueryRow(ctx, `SELECT r.source_sha256,r.recipe_sha256,c.system_identifier::text,current_user,current_setting('transaction_read_only')='on',(SELECT rolsuper FROM pg_roles WHERE rolname=current_user) FROM maps_country_search_release r CROSS JOIN pg_control_system() c WHERE r.singleton`).Scan(&proof.Source, &proof.Recipe, &proof.System, &proof.User, &proof.ReadOnly, &proof.Superuser)
		if e != nil || proof.User != "www-data" || !proof.ReadOnly || proof.Superuser {
			unavailable()
			return
		}
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(proof)
	})
}
func main() {
	at := time.Now()
	var token [16]byte
	rand.Read(token[:])
	runID := hex.EncodeToString(token[:])
	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer cancel()
	server := &http.Server{Addr: "0.0.0.0:8004", Handler: handler(), ReadHeaderTimeout: time.Second, ReadTimeout: 2 * time.Second, WriteTimeout: 3 * time.Second, IdleTimeout: 5 * time.Second, MaxHeaderBytes: 8192}
	go func() {
		<-ctx.Done()
		c, stop := context.WithTimeout(context.Background(), 3*time.Second)
		defer stop()
		server.Shutdown(c)
	}()
	if e := server.ListenAndServe(); e != nil && e != http.ErrServerClosed {
		slog.Error("country_search_proof_failed", "operation", "country_search_proof", "stage", "listen", "run_id", runID, "duration_seconds", time.Since(at).Seconds(), "error_kind", "listener_unavailable")
		os.Exit(1)
	}
}
