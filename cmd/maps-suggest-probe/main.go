// Command maps-suggest-probe asks a built type-ahead index many queries at once, for measuring what it finds
// (scripts/national/suggest_quality.py). Each input line is {"id","q","lon","lat"}; each output line is the id and the
// suggestions, as the page would be given them.
package main

import (
	"bufio"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"

	"mapsservice.local/maps/internal/suggest"
)

type question struct {
	ID  string  `json:"id"`
	Q   string  `json:"q"`
	Lon float64 `json:"lon"`
	Lat float64 `json:"lat"`
}

type answer struct {
	ID    string         `json:"id"`
	Items []suggest.Item `json:"items"`
	Error string         `json:"error,omitempty"`
}

func run(directory string, in io.Reader, out io.Writer) error {
	raw, e := os.ReadFile(filepath.Join(directory, suggest.ManifestFile))
	if e != nil {
		return e
	}
	sum := sha256.Sum256(raw)
	ctx := context.Background()
	index, e := suggest.Open(ctx, suggest.Config{Directory: directory, ManifestSHA: hex.EncodeToString(sum[:])})
	if e != nil {
		return e
	}
	defer index.Close()
	d, w := json.NewDecoder(bufio.NewReader(in)), json.NewEncoder(out)
	for {
		var q question
		if e := d.Decode(&q); errors.Is(e, io.EOF) {
			return nil
		} else if e != nil {
			return e
		}
		// The page asks for 8 and sends the map's centre rounded to one decimal.
		a := answer{ID: q.ID}
		items, e := index.Suggest(ctx, suggest.Query{Text: q.Q, Limit: 8, Bias: &[2]float64{q.Lon, q.Lat}, Languages: []string{"en"}}, nil)
		if a.Items = items; e != nil {
			a.Error = e.Error()
		}
		if e := w.Encode(a); e != nil {
			return e
		}
	}
}

func main() {
	if len(os.Args) != 2 || !filepath.IsAbs(os.Args[1]) {
		fmt.Fprintln(os.Stderr, "usage: maps-suggest-probe INDEX_DIRECTORY < questions.ndjson > answers.ndjson")
		os.Exit(2)
	}
	if e := run(filepath.Clean(os.Args[1]), os.Stdin, os.Stdout); e != nil {
		fmt.Fprintln(os.Stderr, e)
		os.Exit(1)
	}
}
