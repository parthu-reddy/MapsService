package main

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"net/http"
	"os"

	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/routing"
	"mapsservice.local/maps/internal/routinganalysis"
	"mapsservice.local/maps/internal/routinggraph"
)

func readAnalysisDEM(input *os.Root, expected string) (*routinganalysis.Grid, error) {
	raw, err := routinggraph.Read(input, "analysis-dem.json", 2<<20)
	sum := sha256.Sum256(raw)
	if err != nil || hex.EncodeToString(sum[:]) != expected {
		return nil, routinggraph.ErrInvalid
	}
	var config struct {
		Version  int                         `json:"version"`
		Metadata routinganalysis.DEMMetadata `json:"metadata"`
		West     float64                     `json:"west"`
		South    float64                     `json:"south"`
		Step     float64                     `json:"step"`
		Rows     int                         `json:"rows"`
		Cols     int                         `json:"cols"`
		Values   []*float64                  `json:"values"`
	}
	if httpapi.StrictObject(raw, &config) != nil || config.Version != 1 || !config.Metadata.Synthetic || config.Metadata.Release != "" {
		return nil, routinggraph.ErrInvalid
	}
	return routinganalysis.NewSyntheticGrid(config.Metadata, config.West, config.South, config.Step, config.Rows, config.Cols, config.Values)
}

func openAnalyses(ctx context.Context, graph, input *os.Root, config directionsConfig, ordinary *routinggraph.Pool, coverage *routing.Coverage, profiles *routinggraph.ProfileGate) (http.Handler, func(), error) {
	dem, err := readAnalysisDEM(input, config.AnalysisDEMSHA)
	if err != nil {
		return nil, nil, err
	}
	pools := []*routinggraph.Pool{}
	close := func() {
		for _, pool := range pools {
			pool.Close()
		}
	}
	// These code-owned private DNS names select physically separate supervised
	// containers. User input cannot choose a worker, port or alternate upstream.
	for _, name := range []string{"matrix", "isochrones", "match", "optimise"} {
		pool, err := routinggraph.NewWorker(ctx, graph, "http://analysis-"+name+":8792")
		if err != nil {
			close()
			return nil, nil, err
		}
		pools = append(pools, pool)
		lease, err := pool.Pin(config.GraphRelease)
		if err == nil {
			_, err = lease.Check(ctx)
		}
		if err != nil {
			close()
			return nil, nil, err
		}
	}
	handler, err := routing.AnalysisCandidateHandler(routing.AnalysisWorkers{Ordinary: ordinary, Matrix: pools[0], Isochrone: pools[1], Match: pools[2], Optimise: pools[3]}, coverage, profiles, dem)
	if err != nil {
		close()
		return nil, nil, err
	}
	return handler, close, nil
}
