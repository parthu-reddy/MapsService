// Small shell-free process-health probe for the application container.
package main

import (
	"io"
	"net/http"
	"os"
	"time"
)

func main() {
	if len(os.Args) != 2 {
		os.Exit(2)
	}
	client := http.Client{Timeout: 3 * time.Second}
	r, e := client.Get(os.Args[1])
	if e != nil {
		os.Exit(1)
	}
	defer r.Body.Close()
	_, _ = io.Copy(io.Discard, io.LimitReader(r.Body, 4096))
	if r.StatusCode != 200 {
		os.Exit(1)
	}
}
