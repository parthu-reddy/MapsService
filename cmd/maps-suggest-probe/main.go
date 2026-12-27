// Command maps-suggest-probe asks a built type-ahead index many queries at once, for measuring what it finds
// (scripts/national/suggest_quality.py). Each input line is {"id","q","lon","lat"}; each output line is the id and the
// suggestions, as the page would be given them. With -search it gives instead what the full search takes from the
// index, which it then merges with the engine's answer. A line with a "box" gives the places in view
// (scripts/national/places_in_view.py).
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
	"time"

	"mapsservice.local/maps/internal/suggest"
)

type question struct {
	ID  string  `json:"id"`
	Q   string  `json:"q"`
	Lon float64 `json:"lon"`
	Lat float64 `json:"lat"`
	// Box asks for the places in view instead: west, south, east, north.
	Box    *[4]float64 `json:"box"`
	Groups []string    `json:"groups"`
}

type answer struct {
	ID    string         `json:"id"`
	Items []suggest.Item `json:"items"`
	// Places and Total answer a box.
	Places []suggest.Shown `json:"places,omitempty"`
	Total  int             `json:"total,omitempty"`
	Error  string          `json:"error,omitempty"`
	MS     float64         `json:"ms"` // the time of this one query
}

func run(directory string, search bool, in io.Reader, out io.Writer) error {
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
		query := suggest.Query{Text: q.Q, Limit: 8, Bias: &[2]float64{q.Lon, q.Lat}, Languages: []string{"en"}}
		began := time.Now()
		if b := q.Box; b != nil {
			a.Places, a.Total, e = index.InView(ctx, suggest.Box{West: b[0], South: b[1], East: b[2], North: b[3]}, q.Groups, suggest.MaxShown, []string{"en"})
		} else if search {
			var places []suggest.Place
			places, e = index.Places(ctx, query)
			for _, p := range places {
				a.Items = append(a.Items, p.Item)
			}
		} else {
			a.Items, e = index.Suggest(ctx, query, nil)
		}
		a.MS = float64(time.Since(began).Microseconds()) / 1000
		if e != nil {
			a.Error = e.Error()
		}
		if e := w.Encode(a); e != nil {
			return e
		}
	}
}

func main() {
	search := len(os.Args) == 3 && os.Args[1] == "-search"
	directory := os.Args[len(os.Args)-1]
	if len(os.Args) != 2 && !search || !filepath.IsAbs(directory) {
		fmt.Fprintln(os.Stderr, "usage: maps-suggest-probe [-search] INDEX_DIRECTORY < questions.ndjson > answers.ndjson")
		os.Exit(2)
	}
	if e := run(filepath.Clean(directory), search, os.Stdin, os.Stdout); e != nil {
		fmt.Fprintln(os.Stderr, e)
		os.Exit(1)
	}
}
