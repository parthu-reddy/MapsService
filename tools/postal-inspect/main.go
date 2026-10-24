// Bounded source inspection, never an application service or a data admission.
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"math"
	"os"
	"sort"
	"strconv"
	"strings"
	"time"
)

type Feature struct {
	Type       string         `json:"type"`
	Properties map[string]any `json:"properties"`
	Geometry   struct {
		Type        string          `json:"type"`
		Coordinates json.RawMessage `json:"coordinates"`
	} `json:"geometry"`
}
type Report struct {
	Index              []map[string]string `json:"-"`
	File               string              `json:"file"`
	Bytes              int64               `json:"bytes"`
	SHA                string              `json:"sha256"`
	Name               string              `json:"collection_name"`
	CRS                any                 `json:"declared_crs"`
	Features           int                 `json:"features"`
	UniquePINs         int                 `json:"unique_pins"`
	DuplicatePINs      map[string]int      `json:"duplicate_pin_counts"`
	BadPINs            int                 `json:"malformed_or_missing_pin_count"`
	GeometryTypes      map[string]int      `json:"geometry_types"`
	Parts              int                 `json:"parts"`
	Holes              int                 `json:"holes"`
	Vertices           int                 `json:"coordinate_positions"`
	Bounds             []float64           `json:"bounds"`
	GeometryErrors     []string            `json:"geometry_errors_first_20"`
	GeometryErrorCount int                 `json:"geometry_error_count"`
	FeatureSetSHA      string              `json:"feature_multiset_sha256"`
	NormalizedSHA      string              `json:"polygon_type_normalized_multiset_sha256"`
	SampleFeatures     int                 `json:"sample_features"`
	SampleBytes        int                 `json:"sample_bytes"`
	ElapsedMS          int64               `json:"elapsed_ms"`
	Scope              string              `json:"scope"`
}

func addError(r *Report, s string) {
	r.GeometryErrorCount++
	if len(r.GeometryErrors) < 20 {
		r.GeometryErrors = append(r.GeometryErrors, s)
	}
}
func geometry(r *Report, f Feature) {
	var parts [][][][]float64
	if f.Geometry.Type == "Polygon" {
		var rings [][][]float64
		if err := json.Unmarshal(f.Geometry.Coordinates, &rings); err != nil {
			addError(r, "invalid polygon coordinates")
			return
		}
		parts = [][][][]float64{rings}
	} else if f.Geometry.Type == "MultiPolygon" {
		if err := json.Unmarshal(f.Geometry.Coordinates, &parts); err != nil {
			addError(r, "invalid multipart coordinates")
			return
		}
	} else {
		addError(r, "unsupported or null geometry: "+f.Geometry.Type)
		return
	}
	if len(parts) == 0 {
		addError(r, "empty geometry")
	}
	for _, part := range parts {
		r.Parts++
		if len(part) == 0 {
			addError(r, "empty component")
			continue
		}
		r.Holes += len(part) - 1
		for _, ring := range part {
			if len(ring) < 4 {
				addError(r, "short ring")
			}
			for _, p := range ring {
				r.Vertices++
				if len(p) != 2 || math.IsNaN(p[0]) || math.IsInf(p[0], 0) || math.IsNaN(p[1]) || math.IsInf(p[1], 0) || math.Abs(p[0]) > 180 || math.Abs(p[1]) > 90 {
					addError(r, "invalid 2D longitude/latitude")
					continue
				}
				r.Bounds[0] = math.Min(r.Bounds[0], p[0])
				r.Bounds[1] = math.Min(r.Bounds[1], p[1])
				r.Bounds[2] = math.Max(r.Bounds[2], p[0])
				r.Bounds[3] = math.Max(r.Bounds[3], p[1])
			}
			if len(ring) > 0 {
				a, b := ring[0], ring[len(ring)-1]
				if len(a) != 2 || len(b) != 2 || a[0] != b[0] || a[1] != b[1] {
					addError(r, "open ring")
				}
			}
		}
	}
}
func inspect(input io.Reader, maxBytes int64, maxFeatures int, selected ...string) (Report, []json.RawMessage, error) {
	r := Report{GeometryTypes: map[string]int{}, DuplicatePINs: map[string]int{}, Bounds: []float64{180, 90, -180, -90}, GeometryErrors: []string{}, Scope: "Read-only bounded inventory; no national import/build, topology correctness, source authority, rights or production admission."}
	limited := &io.LimitedReader{R: input, N: maxBytes + 1}
	dec := json.NewDecoder(limited)
	dec.UseNumber()
	t, err := dec.Token()
	if err != nil || t != json.Delim('{') {
		return r, nil, errors.New("FeatureCollection object required")
	}
	pins := map[string]int{}
	fingerprints := map[string]int{}
	normalized := map[string]int{}
	rootKeys := map[string]bool{}
	samples := []json.RawMessage{}
	sampleBudget := 2_000_000
	seenFeatures := false
	collectionType := ""
	targets := map[string]bool{"110001": true, "560001": true, "400001": true, "737101": true, "175131": true, "744101": true, "682553": true, "194101": true, "585102": true}
	customSample := len(selected) > 0
	if customSample {
		targets = map[string]bool{}
		for _, pin := range selected {
			targets[pin] = true
		}
	}
	for dec.More() {
		key, e := dec.Token()
		if e != nil {
			return r, nil, e
		}
		keyName, ok := key.(string)
		if !ok || rootKeys[keyName] {
			return r, nil, errors.New("duplicate or invalid root member")
		}
		rootKeys[keyName] = true
		switch key {
		case "type":
			err = dec.Decode(&collectionType)
		case "name":
			err = dec.Decode(&r.Name)
		case "crs":
			err = dec.Decode(&r.CRS)
		case "features":
			if seenFeatures {
				return r, nil, errors.New("duplicate features member")
			}
			seenFeatures = true
			var open json.Token
			open, err = dec.Token()
			if err != nil || open != json.Delim('[') {
				return r, nil, errors.New("features array required")
			}
			for dec.More() {
				if r.Features >= maxFeatures {
					return r, nil, errors.New("feature budget exceeded")
				}
				var raw json.RawMessage
				if err = dec.Decode(&raw); err != nil {
					return r, nil, err
				}
				if len(raw) > 5_000_000 {
					return r, nil, errors.New("single feature budget exceeded")
				}
				var f Feature
				if err = json.Unmarshal(raw, &f); err != nil {
					return r, nil, err
				}
				if f.Type != "Feature" {
					return r, nil, errors.New("feature type required")
				}
				r.Features++
				r.GeometryTypes[f.Geometry.Type]++
				geometry(&r, f)
				pin, ok := f.Properties["Pincode"].(string)
				valid := ok && len(pin) == 6 && pin[0] != '0'
				if valid {
					for _, c := range pin {
						if c < '0' || c > '9' {
							valid = false
						}
					}
				}
				if !valid {
					r.BadPINs++
				}
				if valid {
					pins[pin]++
				}
				var canonical any
				if err = json.Unmarshal(raw, &canonical); err != nil {
					return r, nil, err
				}
				object := canonical.(map[string]any)
				props, _ := json.Marshal(object["properties"])
				propertyDigest := sha256.Sum256(props)
				originalGeometry, _ := json.Marshal(object["geometry"])
				geometryDigest := sha256.Sum256(originalGeometry)
				encoded, _ := json.Marshal(canonical)
				digest := sha256.Sum256(encoded)
				fingerprints[hex.EncodeToString(digest[:])]++
				if m, ok := canonical.(map[string]any); ok {
					if g, ok := m["geometry"].(map[string]any); ok && g["type"] == "Polygon" {
						g["type"] = "MultiPolygon"
						g["coordinates"] = []any{g["coordinates"]}
					}
				}
				normalBytes, _ := json.Marshal(canonical)
				normalDigest := sha256.Sum256(normalBytes)
				normalized[hex.EncodeToString(normalDigest[:])]++
				normalizedGeometry, _ := json.Marshal(object["geometry"])
				normalizedGeometryDigest := sha256.Sum256(normalizedGeometry)
				r.Index = append(r.Index, map[string]string{"pin": pin, "geometry_type": f.Geometry.Type, "properties_sha256": hex.EncodeToString(propertyDigest[:]), "geometry_sha256": hex.EncodeToString(geometryDigest[:]), "normalized_geometry_sha256": hex.EncodeToString(normalizedGeometryDigest[:]), "normalized_feature_sha256": hex.EncodeToString(normalDigest[:])})
				if (targets[pin] || (!customSample && r.Features <= 3)) && len(samples) < 16 && r.SampleBytes+len(raw) <= sampleBudget {
					samples = append(samples, append(json.RawMessage(nil), raw...))
					r.SampleBytes += len(raw)
				}
			}
			_, err = dec.Token()
		default:
			var ignored json.RawMessage
			err = dec.Decode(&ignored)
		}
		if err != nil {
			return r, nil, err
		}
	}
	if _, err = dec.Token(); err != nil {
		return r, nil, err
	}
	var extra any
	if err = dec.Decode(&extra); err != io.EOF {
		return r, nil, errors.New("trailing JSON or unreadable input")
	}
	if limited.N <= 0 {
		return r, nil, errors.New("byte budget exceeded")
	}
	if collectionType != "FeatureCollection" || !seenFeatures {
		return r, nil, errors.New("FeatureCollection with features required")
	}
	r.UniquePINs = len(pins)
	for pin, n := range pins {
		if n > 1 {
			r.DuplicatePINs[pin] = n
		}
	}
	keys := make([]string, 0, len(fingerprints))
	for key := range fingerprints {
		keys = append(keys, key)
	}
	sort.Strings(keys)
	h := sha256.New()
	for _, key := range keys {
		fmt.Fprintf(h, "%s:%d\n", key, fingerprints[key])
	}
	r.FeatureSetSHA = hex.EncodeToString(h.Sum(nil))
	keys = keys[:0]
	for key := range normalized {
		keys = append(keys, key)
	}
	sort.Strings(keys)
	h.Reset()
	for _, key := range keys {
		fmt.Fprintf(h, "%s:%d\n", key, normalized[key])
	}
	r.NormalizedSHA = hex.EncodeToString(h.Sum(nil))
	r.SampleFeatures = len(samples)
	return r, samples, nil
}
func main() {
	file := flag.String("file", "", "source GeoJSON")
	out := flag.String("report", "", "new report path")
	pins := flag.String("pins", "", "comma-separated PINs for tiny targeted sample")
	index := flag.String("index", "", "new per-feature fingerprint inventory path")
	sample := flag.String("sample", "", "new tiny sample path")
	flag.Parse()
	start := time.Now()
	f, err := os.Open(*file)
	if err != nil {
		panic(err)
	}
	defer f.Close()
	info, _ := f.Stat()
	if info.Size() > 100_000_000 {
		panic("100 MB inspection budget exceeded")
	}
	h := sha256.New()
	var selected []string
	if *pins != "" {
		selected = strings.Split(*pins, ",")
	}
	r, samples, err := inspect(io.TeeReader(f, h), 100_000_000, 25_000, selected...)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	r.File = *file
	r.Bytes = info.Size()
	r.SHA = hex.EncodeToString(h.Sum(nil))
	r.ElapsedMS = time.Since(start).Milliseconds()
	for path, data := range map[string]any{*out: r, *index: r.Index, *sample: map[string]any{"type": "FeatureCollection", "features": samples}} {
		if path == "" {
			continue
		}
		encoded, _ := json.MarshalIndent(data, "", "  ")
		target, e := os.OpenFile(path, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
		if e != nil {
			panic(e)
		}
		_, e = target.Write(append(encoded, '\n'))
		target.Close()
		if e != nil {
			panic(e)
		}
	}
	fmt.Println("inspected features=" + strconv.Itoa(r.Features) + " unique_pins=" + strconv.Itoa(r.UniquePINs) + " geometry_errors=" + strconv.Itoa(r.GeometryErrorCount))
}
