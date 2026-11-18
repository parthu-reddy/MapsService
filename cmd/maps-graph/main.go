// maps-graph prepares/seals inactive bounded candidates and supervises one
// candidate engine on an internal listener. It cannot activate a release.
package main

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"io"
	"net"
	"net/http"
	"os"
	"os/exec"
	"os/signal"
	"syscall"
	"time"

	"mapsservice.local/maps/internal/routinggraph"
)

func run(ctx context.Context, args []string, out io.Writer) int {
	started := time.Now()
	var correlation [16]byte
	_, _ = rand.Read(correlation[:])
	stage := "arguments"
	fail := func(err error) int {
		code := "INVALID_GRAPH_CANDIDATE"
		if errors.Is(err, routinggraph.ErrUnavailable) {
			code = "GRAPH_UNAVAILABLE"
		}
		_ = json.NewEncoder(out).Encode(map[string]string{"status": "rejected", "code": code})
		_ = json.NewEncoder(os.Stderr).Encode(map[string]any{"operation": "graph_candidate", "stage": stage, "run_id": hex.EncodeToString(correlation[:]), "elapsed_ms": time.Since(started).Milliseconds(), "cause": code})
		return 1
	}
	if len(args) == 0 {
		return fail(routinggraph.ErrInvalid)
	}
	flags := flag.NewFlagSet("maps-graph", flag.ContinueOnError)
	flags.SetOutput(io.Discard)
var rootPath, acquiredPath, manifestPath, configPath, profilePath, listen, directionsPath, engineImage string
	var nativeTransport bool
	flags.StringVar(&rootPath, "root", "", "owned output/candidate root")
	flags.StringVar(&acquiredPath, "acquired-root", "", "acquired-object root")
	flags.StringVar(&manifestPath, "manifest", "", "source manifest below acquired root")
	flags.StringVar(&configPath, "osm-config", "", "OSM config below acquired root")
	flags.StringVar(&profilePath, "profile", "", "smoke profile below acquired root")
	flags.StringVar(&listen, "listen", "127.0.0.1:8792", "internal candidate probe listener")
	flags.StringVar(&directionsPath, "directions-config-root", "", "optional read-only synthetic directions configuration root")
	flags.BoolVar(&nativeTransport, "native-transport", false, "private isolated synthetic analysis worker protocol")
flags.StringVar(&engineImage, "engine-image", "", "explicit immutable engine pin for seal only")
if flags.Parse(args[1:]) != nil || flags.NArg() != 0 || rootPath == "" || (directionsPath != "" && args[0] != "serve") || (engineImage != "" && args[0] != "seal") {
		return fail(routinggraph.ErrInvalid)
	}
	root, err := os.OpenRoot(rootPath)
	if err != nil {
		return fail(err)
	}
	defer root.Close()
	switch args[0] {
	case "prepare":
		acquired, err := os.OpenRoot(acquiredPath)
		if err != nil {
			return fail(err)
		}
		defer acquired.Close()
		read := func(name string) ([]byte, error) {
			return routinggraph.Read(acquired, name, routinggraph.MetadataLimit)
		}
		manifest, err := read(manifestPath)
		if err != nil {
			return fail(err)
		}
		config, err := read(configPath)
		if err != nil {
			return fail(err)
		}
		profile, err := read(profilePath)
		if err != nil {
			return fail(err)
		}
		if err = routinggraph.Prepare(ctx, acquired, manifest, config, profile, root); err != nil {
			return fail(err)
		}
		_ = json.NewEncoder(out).Encode(map[string]any{"status": "prepared", "production_admitted": false})
		return 0
	case "seal", "verify":
		var m routinggraph.Manifest
		if args[0] == "seal" {
if engineImage == "" {
engineImage = routinggraph.EngineImage
}
m, err = routinggraph.SealForEngine(ctx, root, engineImage)
		} else {
			m, err = routinggraph.Verify(ctx, root)
		}
		if err != nil {
			return fail(err)
		}
		_ = json.NewEncoder(out).Encode(m)
		return 0
	case "serve":
		// Fixed mount/config/engine address bind provenance to the child we start.
		// A caller cannot claim a graph release for an unrelated remote engine.
		if rootPath != "/data" {
			return fail(routinggraph.ErrInvalid)
		}
		stage = "serve_verify"
		if err = verifyServingGraph(ctx, root); err != nil {
			return fail(err)
		}
		host, _, err := net.SplitHostPort(listen)
		if err != nil || host == "" {
			return fail(routinggraph.ErrInvalid)
		}
		var input *os.Root
		var config directionsConfig
		if nativeTransport {
			stage = "native_worker_configuration"
			if directionsPath != "" || syntheticLoopbackEngine(root) != nil {
				return fail(routinggraph.ErrInvalid)
			}
			if !directionsPortFree(ctx) {
				return fail(routinggraph.ErrUnavailable)
			}
		}
		if directionsPath != "" {
			stage = "directions_configuration"
			if directionsPath != "/run/maps/routing" {
				return fail(routinggraph.ErrInvalid)
			}
			input, err = os.OpenRoot(directionsPath)
			if err != nil {
				return fail(err)
			}
			defer input.Close()
			manifest, e := routinggraph.Verify(ctx, root)
			if e != nil {
				return fail(e)
			}
			config, err = readDirectionsConfig(root, input, manifest)
			if err != nil {
				return fail(err)
			}
			stage = "engine_port"
			if !directionsPortFree(ctx) {
				return fail(routinggraph.ErrUnavailable)
			}
		}
		childCtx, stop := context.WithCancel(ctx)
		defer stop()
		stage = "engine_start"
		child := exec.CommandContext(childCtx, "valhalla_service", "/data/valhalla.json", "1")
		if input == nil && !nativeTransport {
			child.Stdout, child.Stderr = os.Stderr, os.Stderr
		}
		child.WaitDelay = time.Second
		if err = child.Start(); err != nil {
			return fail(err)
		}
		finished := make(chan error, 1)
		go func() { finished <- child.Wait(); stop() }()
		defer func() { stop(); <-finished }()
		stage = "graph_pool"
		pool, err := routinggraph.New(childCtx, root, "http://"+directionsEngine)
		if err != nil {
			return fail(err)
		}
		defer pool.Close()
		srv := &http.Server{Addr: listen, Handler: routinggraph.Handler(pool), ReadHeaderTimeout: time.Second, ReadTimeout: 3 * time.Second, WriteTimeout: 3 * time.Second, IdleTimeout: 5 * time.Second, MaxHeaderBytes: 8192}
		if nativeTransport {
			stage = "native_worker_readiness"
			ready, cancel := context.WithTimeout(childCtx, 15*time.Second)
			lease, _ := pool.Pin("")
			for {
				_, err = lease.Check(ready)
				if err == nil || ready.Err() != nil {
					break
				}
				select {
				case <-ready.Done():
				case <-time.After(50 * time.Millisecond):
				}
			}
			cancel()
			if err != nil {
				return fail(err)
			}
			srv.Handler = routinggraph.NativeTransport(pool)
		}
		if input != nil {
			startup, cancel := context.WithTimeout(childCtx, 90*time.Second)
			handler, close, failedStage, e := openDirections(startup, root, input, config, pool)
			cancel()
			if e != nil {
				stage = failedStage
				return fail(e)
			}
			defer close()
			srv.Handler = handler
			// Preserve the directions owner's four-second calculation deadline.
			srv.WriteTimeout = 5 * time.Second
			if config.Analyses {
				srv.WriteTimeout = 22 * time.Second
			}
		}
		stage = "listener"
		go func() { <-childCtx.Done(); _ = srv.Close() }()
		err = srv.ListenAndServe()
		if ctx.Err() != nil && errors.Is(err, http.ErrServerClosed) {
			return 0
		}
		return fail(routinggraph.ErrUnavailable)
	default:
		return fail(routinggraph.ErrInvalid)
	}
}

// Serving requires a usable graph; malformed/missing graph bytes are an
// unavailable candidate. The verify command retains its validation diagnosis.
func verifyServingGraph(ctx context.Context, root *os.Root) error {
	if _, err := routinggraph.Verify(ctx, root); err != nil {
		return routinggraph.ErrUnavailable
	}
	return nil
}

func main() {
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	os.Exit(run(ctx, os.Args[1:], os.Stdout))
}
