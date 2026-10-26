package releasestartup

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"strings"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routing"
	"mapsservice.local/maps/internal/routingcontrols"
	"mapsservice.local/maps/internal/routinggraph"
)

type controlHost struct {
	compiler routing.ControlCompiler
	close    func()
}

// LegalityDocument is trusted pinned build/review input. Public requests cannot
// choose support flags, edges, permissions or source evidence. Unknown hard
// restrictions remain the compiler's explicit refusal, never an ignored rule.
type LegalityDocument struct {
	Version   int                                 `json:"version"`
	Graph     string                              `json:"graph_release"`
	Source    string                              `json:"source_sha256"`
	Catalogue string                              `json:"catalog_sha256"`
	Support   routingcontrols.Support             `json:"support"`
	Legality  map[string]routingcontrols.Legality `json:"legality"`
}

func controlDigest(raw []byte) string { h := sha256.Sum256(raw); return hex.EncodeToString(h[:]) }

func openControls(ctx context.Context, c ControlsConfig, root *os.Root, graph string) (controlHost, error) {
	failed := func() (controlHost, error) { return controlHost{}, ErrConfiguration }
	raw, e := ReadFile(c.CatalogueFile, 1<<20)
	if e != nil || controlDigest(raw) != c.CatalogueSHA256 {
		return failed()
	}
	var doc roads.CatalogDocument
	if json.Unmarshal(raw, &doc) != nil || doc.Graph != graph {
		return failed()
	}
	catalog, e := roads.NewCatalog(doc)
	if e != nil || !bytes.Equal(raw, catalog.JSON()) {
		return failed()
	}
	manifest, e := routinggraph.Verify(ctx, root)
	if e != nil || manifest.SourceSHA != doc.SourceSHA256 {
		return failed()
	}
	raw, e = ReadFile(c.LegalityFile, 1<<20)
	if e != nil || controlDigest(raw) != c.LegalitySHA256 {
		return failed()
	}
	var evidence LegalityDocument
	if json.Unmarshal(raw, &evidence) != nil {
		return failed()
	}
	canonical, _ := json.Marshal(evidence)
	if !bytes.Equal(raw, canonical) || evidence.Version != 1 || evidence.Graph != graph || evidence.Source != doc.SourceSHA256 || evidence.Catalogue != catalog.Hash() {
		return failed()
	}
	compiler, e := routingcontrols.NewCompiler(catalog, evidence.Support, evidence.Legality)
	if e != nil {
		return failed()
	}
	secret, e := ReadFile(c.DatabaseFile, 8<<10)
	if e != nil {
		return failed()
	}
	pc, e := pgxpool.ParseConfig(strings.TrimSpace(string(secret)))
	clear(secret)
	if e != nil {
		return failed()
	}
	pc.MaxConns = 2
	pc.ConnConfig.ConnectTimeout = time.Second
	db, e := pgxpool.NewWithConfig(ctx, pc)
	if e != nil {
		return controlHost{}, e
	}
	store := routingcontrols.NewStore(db, compiler)
	// This checks the durable exact catalogue and current epoch before startup;
	// each route compiles again under the store's current-approval query.
	if _, e = store.Compile(ctx, "car", time.Now().UTC().Truncate(time.Microsecond).Format(time.RFC3339Nano)); e != nil {
		db.Close()
		return controlHost{}, e
	}
	return controlHost{compiler: routing.ControlCompiler{Binding: routing.ControlBinding{CatalogSHA256: catalog.Hash(), CompilerSHA256: compiler.Fingerprint()}, Compile: store.Compile}, close: db.Close}, nil
}
