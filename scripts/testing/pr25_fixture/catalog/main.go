// Command catalog exports a tiny owned review catalogue from actual native
// Valhalla evidence. It neither grants Maps authority nor publishes a release.
package main

import (
	"context"
	"flag"
	"fmt"
	"os"
	"time"

	"mapsservice.local/maps/internal/roadnative"
	"mapsservice.local/maps/internal/routinggraph"
)

func run() error {
	graph := flag.String("graph", "", "sealed synthetic graph root")
	engine := flag.String("engine", "", "owned native engine URL")
	output := flag.String("output", "", "new catalogue file")
	flag.Parse()
	if *graph == "" || *engine == "" || *output == "" || flag.NArg() != 0 {
		return fmt.Errorf("explicit owned graph, engine and output required")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 40*time.Second)
	defer cancel()
	root, err := os.OpenRoot(*graph)
	if err != nil {
		return err
	}
	defer root.Close()
	pool, err := routinggraph.New(ctx, root, *engine)
	if err != nil {
		return err
	}
	defer pool.Close()
	lease, err := pool.Pin("")
	if err != nil {
		return err
	}
	options := routinggraph.ProfileOptions{Profile: "car"}
	samples := []routinggraph.Point{{Lon: 77.592, Lat: 12.97}}
	evidence, err := lease.InspectRoadCatalog(ctx, samples, options)
	if err != nil {
		return err
	}
	_, _, _, edges := evidence.Values()
	group := roadnative.Group{
		RoadID: "71000000-0000-4000-8000-000000000001",
		Carriageway: "owned-synthetic-main", Level: 0,
	}
	for _, edge := range edges {
		if edge.Way == "101" && edge.Forward {
			if group.ForwardID != "" {
				return fmt.Errorf("ambiguous authored source road")
			}
			group.ForwardID = edge.ID
		}
	}
	if group.ForwardID == "" {
		return fmt.Errorf("authored source road absent from native evidence")
	}
	bridge, err := roadnative.Import(ctx, lease, options, samples, []roadnative.Group{group})
	if err != nil {
		return err
	}
	file, err := os.OpenFile(*output, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o600)
	if err != nil {
		return err
	}
	_, writeErr := file.Write(bridge.Catalog().JSON())
	closeErr := file.Close()
	if writeErr != nil {
		return writeErr
	}
	return closeErr
}

func main() {
	if err := run(); err != nil {
		// This command consumes only synthetic public graph data, never identity
		// credentials, database DSNs or private resource documents.
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
