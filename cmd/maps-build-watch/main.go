package main

import (
	"context"
	"flag"
	"fmt"
	"mapsservice.local/maps/internal/buildwatch"
	"os"
	"os/signal"
	"path/filepath"
	"syscall"
)

func main() {
	root := flag.String("root", ".", "Maps workspace root")
	python := flag.String("python", "python3", "Python executable")
	flag.Parse()
	absolute, err := filepath.Abs(*root)
	if err != nil {
		os.Exit(2)
	}
	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer cancel()
	if err = buildwatch.Serve(ctx, absolute, *python); err != nil {
		fmt.Fprintln(os.Stderr, `{"operation":"build_completion_watch","stage":"stopped","cause":"WATCH_UNAVAILABLE"}`)
		os.Exit(1)
	}
}
