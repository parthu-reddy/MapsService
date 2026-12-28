// Package command starts a command-line tool.
package command

import (
	"context"
	"io"
	"os"
	"os/signal"
	"syscall"
)

// Main runs a tool until it ends or the process is told to stop, and exits with its code.
func Main(run func(ctx context.Context, args []string, out, logs io.Writer) int) {
	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	code := run(ctx, os.Args[1:], os.Stdout, os.Stderr)
	cancel()
	os.Exit(code)
}
