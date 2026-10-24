// A compiler/runtime smoke probe, not an application service.
package main

import (
	"encoding/json"
	"fmt"
	"io"
	"os"
	"runtime"
)

func main() {
	decoder := json.NewDecoder(io.LimitReader(os.Stdin, 65537))
	decoder.UseNumber()
	var value map[string]any
	if err := decoder.Decode(&value); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	if err := json.NewEncoder(os.Stdout).Encode(map[string]any{
		"go_version": runtime.Version(), "os": runtime.GOOS,
		"arch": runtime.GOARCH, "round_trip": value,
	}); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
