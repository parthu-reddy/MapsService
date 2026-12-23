// Command maps-suggest-build writes the type-ahead index from a restored,
// read-only Nominatim database. It is run by an operator, offline.
package main

import (
	"context"
	"io"
	"os"
)

func run(ctx context.Context, args []string, out, logs io.Writer) int { return 1 }

func main() { os.Exit(run(context.Background(), os.Args[1:], os.Stdout, os.Stderr)) }
