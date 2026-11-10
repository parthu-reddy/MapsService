package main

import (
	"context"
	"encoding/hex"
	"encoding/json"
	"errors"
	"net"
	"net/http"
	"os"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/server"
	"mapsservice.local/maps/internal/roadnative"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routing"
	"mapsservice.local/maps/internal/routinggraph"
	"mapsservice.local/maps/internal/savedroutes"
)

const directionsEngine = "127.0.0.1:8002"

type directionsConfig struct {
	Version           int    `json:"version"`
	GraphRelease      string `json:"graph_release"`
	CoverageRelease   string `json:"coverage_release"`
	StageSelections   bool   `json:"stage_selections,omitempty"`
	ExportRoadCatalog bool   `json:"export_road_catalog,omitempty"`
	Analyses          bool   `json:"analyses,omitempty"`
	AnalysisDEMSHA    string `json:"analysis_dem_sha256,omitempty"`
}

func readDirectionsConfig(graph, input *os.Root, manifest routinggraph.Manifest) (directionsConfig, error) {
	var config directionsConfig
	raw, err := routinggraph.Read(input, "directions.json", 4096)
	if err != nil || httpapi.StrictObject(raw, &config) != nil || config.Version != 1 ||
		config.GraphRelease != manifest.Release || !ingestion.ReleaseID.MatchString(config.CoverageRelease) {
		return config, routinggraph.ErrInvalid
	}
	if err := syntheticLoopbackEngine(graph); err != nil {
		return config, err
	}
	decoded, decodeError := hex.DecodeString(config.AnalysisDEMSHA)
	if (config.Analyses && (decodeError != nil || len(decoded) != 32)) || (!config.Analyses && config.AnalysisDEMSHA != "") {
		return config, routinggraph.ErrInvalid
	}
	return config, nil
}

func syntheticLoopbackEngine(graph *os.Root) error {
	var source ingestion.Manifest
	var err error
	var raw []byte
	raw, err = routinggraph.Read(graph, "source-manifest.json", routinggraph.MetadataLimit)
	if err != nil || httpapi.StrictObject(raw, &source) != nil || !source.Synthetic {
		return routinggraph.ErrInvalid
	}
	raw, err = routinggraph.Read(graph, "valhalla.json", routinggraph.MetadataLimit)
	var recipe struct {
		HTTPD struct {
			Service struct {
				Listen string `json:"listen"`
			} `json:"service"`
		} `json:"httpd"`
	}
	// The bundle verifier has already rejected duplicate JSON and bound the
	// full recipe to the selected graph. Only the HTTP binding is used here.
	if err != nil || json.Unmarshal(raw, &recipe) != nil || recipe.HTTPD.Service.Listen != "tcp://"+directionsEngine {
		return routinggraph.ErrInvalid
	}
	return nil
}

func openDirections(ctx context.Context, graph, input *os.Root, config directionsConfig, pool *routinggraph.Pool) (http.Handler, func(), string, error) {
	stage := "engine_readiness"
	lease, err := pool.Pin(config.GraphRelease)
	if err != nil {
		return nil, nil, stage, err
	}
	ready, cancel := context.WithTimeout(ctx, 15*time.Second)
	defer cancel()
	for {
		if _, err = lease.Check(ready); err == nil {
			break
		}
		select {
		case <-ready.Done():
			return nil, nil, stage, routinggraph.ErrUnavailable
		case <-time.After(50 * time.Millisecond):
		}
	}
	stage = "profile_corpus"
	corpus, err := routinggraph.Read(input, "profile-corpus.json", routinggraph.MetadataLimit)
	if err != nil {
		return nil, nil, stage, err
	}
	profiles, _, err := lease.ValidateProfileCorpus(ctx, corpus)
	if err != nil {
		return nil, nil, stage, err
	}

	stage = "coverage_database"
	info, err := input.Lstat("coverage-dsn")
	if err != nil || !info.Mode().IsRegular() || info.Mode().Perm()&0077 != 0 {
		return nil, nil, stage, routinggraph.ErrUnavailable
	}
	raw, err := routinggraph.Read(input, "coverage-dsn", 8192)
	if err != nil {
		return nil, nil, stage, err
	}
	cfg, err := database.SpatialPoolConfig(raw)
	clear(raw)
	if err != nil {
		return nil, nil, stage, err
	}
	db, err := pgxpool.NewWithConfig(ctx, cfg)
	if err != nil {
		return nil, nil, stage, err
	}
	if _, err := database.CheckSchema(ctx, db); err != nil {
		db.Close()
		return nil, nil, stage, err
	}
	coverage, err := routing.NewCandidateCoverage(ctx, db, config.CoverageRelease, lease.GraphRelease)
	if err != nil {
		db.Close()
		return nil, nil, "coverage_release", err
	}
	close := db.Close
	var publisher func(context.Context, routing.DirectionSet, routinggraph.ProfileOptions) routing.SelectionPublication
	var bridge *roadnative.Bridge
	if config.StageSelections {
		stage = "selection_database"
		info, e := input.Lstat("selection-dsn")
		if e != nil || !info.Mode().IsRegular() || info.Mode().Perm()&0077 != 0 {
			close()
			return nil, nil, stage, routinggraph.ErrUnavailable
		}
		raw, e := routinggraph.Read(input, "selection-dsn", 8192)
		if e != nil {
			close()
			return nil, nil, stage, e
		}
		cfg, e := database.RouteResultsPoolConfig(raw)
		clear(raw)
		if e != nil {
			close()
			return nil, nil, stage, e
		}
		writer, e := pgxpool.NewWithConfig(ctx, cfg)
		if e != nil {
			close()
			return nil, nil, stage, e
		}
		close = func() { writer.Close(); db.Close() }
		if _, e = database.CheckSchema(ctx, writer); e != nil {
			close()
			return nil, nil, stage, e
		}
		staged := savedroutes.NewSharedSelections(writer)
		publisher = func(ctx context.Context, set routing.DirectionSet, options routinggraph.ProfileOptions) routing.SelectionPublication {
			started := time.Now()
			var publication routing.SelectionPublication
			var bindings map[int]roads.Path
			if bridge != nil {
				bindings = make(map[int]roads.Path)
				proofCtx, stop := context.WithTimeout(ctx, 600*time.Millisecond)
				for i, direction := range set.Routes {
					proof, err := bridge.Direction(proofCtx, lease, direction, options)
					if err == nil {
						bindings[i] = proof
						publication.RoadAlternatives = append(publication.RoadAlternatives, i)
					} else {
						httpapi.DependencyFailure(ctx, httpapi.RoutingNativeBinding, started, err)
					}
					if proofCtx.Err() != nil {
						break
					}
				}
				stop()
			}
			token, err := staged.PublishBoundContext(ctx, set.Routes, options, savedroutes.Context{
				SetID: set.ID, ProfileGate: set.ProfileGate, Coverage: set.CoverageSnapshot, CoverageSource: set.CoverageSourceRelease,
			}, bindings)
			if err != nil {
				httpapi.DependencyFailure(ctx, httpapi.RoutingSelectionWrite, started, err)
				return routing.SelectionPublication{}
			}
			publication.Token = token
			return publication
		}
	}
	if config.ExportRoadCatalog {
		stage = "native_road_catalog"
		var request struct {
			Samples []routinggraph.Point        `json:"samples"`
			Groups  []roadnative.Group          `json:"groups"`
			Options routinggraph.ProfileOptions `json:"options"`
		}
		raw, e := routinggraph.Read(input, "road-catalog-input.json", routinggraph.MetadataLimit)
		if e != nil || httpapi.StrictObject(raw, &request) != nil {
			close()
			return nil, nil, stage, routinggraph.ErrInvalid
		}
		bridge, e = roadnative.Import(ctx, lease, request.Options, request.Samples, request.Groups)
		if e != nil {
			close()
			return nil, nil, stage, e
		}
		// Operator artifact from the supervisor-owned native child. It grants no
		// road identity/authority and is not imported into the database at startup.
		file, e := os.OpenFile("/tmp/maps-native-road-catalog.json", os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
		if e != nil {
			close()
			return nil, nil, stage, e
		}
		_, e = file.Write(bridge.Catalog().JSON())
		closed := file.Close()
		if e != nil || closed != nil {
			close()
			return nil, nil, stage, routinggraph.ErrUnavailable
		}
	}
	handler := routing.HandlerWithDirections(routing.DirectionsWithSelection(pool, coverage, profiles, publisher))
	if config.Analyses {
		analysis, release, e := openAnalyses(ctx, graph, input, config, pool, coverage, profiles)
		if e != nil {
			close()
			return nil, nil, "analysis_workers", e
		}
		previous := close
		close = func() { release(); previous() }
		handler = routing.HandlerWithAnalyses(handler, analysis)
	}
	return server.Handler("routing", handler), close, "", nil
}

func directionsPortFree(ctx context.Context) bool {
	// This port is dedicated to our foreground child in the private container
	// namespace. Never adopt an engine already listening there.
	var dial net.Dialer
	dial.Timeout = 200 * time.Millisecond
	conn, err := dial.DialContext(ctx, "tcp", directionsEngine)
	if err == nil {
		_ = conn.Close()
	}
	return ctx.Err() == nil && errors.Is(err, syscall.ECONNREFUSED)
}
