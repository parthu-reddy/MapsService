// Package routing is the Go engine-adapter candidate exercised by P02.
// It does not activate a production graph or expose an unauthorised HTTP API.
package routing

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"math"
	"net"
	"net/http"
	"net/url"
	"strconv"
	"strings"
	"time"

	"google.golang.org/protobuf/proto"
	"mapsservice.local/p02-routing/enginepb"
)

var ErrInput = errors.New("invalid routing input")
var ErrUnavailable = errors.New("engine unavailable")
var ErrResponse = errors.New("invalid engine response")
var ErrGraph = errors.New("graph release mismatch")
var ErrNoRoute = errors.New("no route in fixture graph")

type Point struct {
	Lon float64 `json:"lon"`
	Lat float64 `json:"lat"`
}

func (p Point) valid() bool {
	return !math.IsNaN(p.Lon) && !math.IsInf(p.Lon, 0) && !math.IsNaN(p.Lat) && !math.IsInf(p.Lat, 0) && math.Abs(p.Lon) <= 180 && math.Abs(p.Lat) <= 90
}

type Profile string

const (
	Car        Profile = "auto"
	Bicycle    Profile = "bicycle"
	Pedestrian Profile = "pedestrian"
	Truck      Profile = "truck"
)

func (p Profile) valid() bool { return p == Car || p == Bicycle || p == Pedestrian || p == Truck }

type Observation struct {
	Endpoint          string
	Request, Response []byte
	HTTPStatus        int
}
type Client struct {
	base, graph string
	http        *http.Client
	fixture     bool
	record      func(Observation)
}

// New accepts an operator-configured private origin, never a URL from metadata.
// Fixture correlation permits a tiny disconnected graph and is deliberately explicit.
func New(origin, graph string, fixture bool, record func(Observation)) (*Client, error) {
	u, e := url.Parse(origin)
	if e != nil || u.Hostname() == "" || (u.Scheme != "http" && u.Scheme != "https") || u.User != nil || u.RawQuery != "" || u.Fragment != "" || (u.Path != "" && u.Path != "/") || u.Opaque != "" || !validGraph(graph) {
		return nil, ErrInput
	}
	tr := &http.Transport{Proxy: nil, DialContext: (&net.Dialer{Timeout: 2 * time.Second}).DialContext, TLSHandshakeTimeout: 2 * time.Second, ResponseHeaderTimeout: 3 * time.Second, MaxConnsPerHost: 4, MaxIdleConnsPerHost: 4, IdleConnTimeout: 30 * time.Second}
	return &Client{strings.TrimRight(origin, "/"), graph, &http.Client{Transport: tr, Timeout: 5 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}, fixture, record}, nil
}
func validGraph(s string) bool {
	if len(s) != 71 || !strings.HasPrefix(s, "sha256:") {
		return false
	}
	for _, c := range s[7:] {
		if !strings.ContainsRune("0123456789abcdef", c) {
			return false
		}
	}
	return true
}
func (c *Client) Close()        { c.http.CloseIdleConnections() }
func (c *Client) Graph() string { return c.graph }
func (c *Client) locations(points []Point, min, max int) ([]map[string]any, error) {
	if len(points) < min || len(points) > max {
		return nil, ErrInput
	}
	out := make([]map[string]any, len(points))
	for i, p := range points {
		if !p.valid() {
			return nil, ErrInput
		}
		out[i] = map[string]any{"lon": p.Lon, "lat": p.Lat}
		if c.fixture {
			out[i]["minimum_reachability"] = 0
			out[i]["radius"] = 10
		}
	}
	return out, nil
}
func (c *Client) call(ctx context.Context, endpoint string, request any) ([]byte, error) {
	body, e := json.Marshal(request)
	if e != nil || len(body) > 65536 {
		return nil, ErrInput
	}
	r, e := http.NewRequestWithContext(ctx, "POST", c.base+"/"+endpoint, bytes.NewReader(body))
	if e != nil {
		return nil, ErrInput
	}
	r.Header.Set("Content-Type", "application/json")
	response, e := c.http.Do(r)
	if e != nil {
		return nil, ErrUnavailable
	}
	defer response.Body.Close()
	raw, e := io.ReadAll(io.LimitReader(response.Body, 2*1024*1024+1))
	if e != nil || len(raw) > 2*1024*1024 {
		return nil, ErrResponse
	}
	if c.record != nil {
		c.record(Observation{endpoint, body, raw, response.StatusCode})
	}
	if response.StatusCode != 200 {
		var failure struct {
			Code int `json:"error_code"`
		}
		_ = json.Unmarshal(raw, &failure)
		if failure.Code == 442 {
			return nil, ErrNoRoute
		}
		return nil, ErrUnavailable
	}
	return raw, nil
}

type Route struct {
	Graph   string   `json:"graph_release"`
	Metres  float64  `json:"metres"`
	Seconds float64  `json:"seconds"`
	Shapes  []string `json:"encoded_polyline6"`
}

func (c *Client) Calculate(ctx context.Context, p Profile, points []Point) (Route, error) {
	return c.calculate(ctx, p, points, nil)
}
func (c *Client) calculate(ctx context.Context, p Profile, points []Point, controls map[string]any) (Route, error) {
	if !p.valid() {
		return Route{}, ErrInput
	}
	loc, e := c.locations(points, 2, 16)
	if e != nil {
		return Route{}, e
	}
	payload := map[string]any{"locations": loc, "costing": p, "units": "kilometers"}
	for k, v := range controls {
		payload[k] = v
	}
	raw, e := c.call(ctx, "route", payload)
	if e != nil {
		return Route{}, e
	}
	var native struct {
		Trip struct {
			Units   string `json:"units"`
			Summary struct {
				Length float64 `json:"length"`
				Time   float64 `json:"time"`
			} `json:"summary"`
			Legs []struct {
				Shape string `json:"shape"`
			} `json:"legs"`
		} `json:"trip"`
	}
	if json.Unmarshal(raw, &native) != nil || native.Trip.Units != "kilometers" || len(native.Trip.Legs) == 0 || !finiteNonnegative(native.Trip.Summary.Length) || !finiteNonnegative(native.Trip.Summary.Time) {
		return Route{}, ErrResponse
	}
	result := Route{Graph: c.graph, Metres: native.Trip.Summary.Length * 1000, Seconds: native.Trip.Summary.Time}
	if !finiteNonnegative(result.Metres) {
		return Route{}, ErrResponse
	}
	for _, leg := range native.Trip.Legs {
		if _, e := DecodePolyline6(leg.Shape); e != nil {
			return Route{}, e
		}
		result.Shapes = append(result.Shapes, leg.Shape)
	}
	return result, nil
}

type MatrixCell struct {
	Reachable bool     `json:"reachable"`
	Metres    *float64 `json:"metres"`
	Seconds   *float64 `json:"seconds"`
}

func (c *Client) Matrix(ctx context.Context, p Profile, sources, targets []Point) ([][]MatrixCell, error) {
	if !p.valid() {
		return nil, ErrInput
	}
	a, e := c.locations(sources, 1, 16)
	if e != nil {
		return nil, e
	}
	b, e := c.locations(targets, 1, 16)
	if e != nil {
		return nil, e
	}
	raw, e := c.call(ctx, "sources_to_targets", map[string]any{"sources": a, "targets": b, "costing": p, "units": "kilometers"})
	if e != nil {
		return nil, e
	}
	var native struct {
		Units string `json:"units"`
		Rows  [][]struct {
			From     *int            `json:"from_index"`
			To       *int            `json:"to_index"`
			Distance json.RawMessage `json:"distance"`
			Time     json.RawMessage `json:"time"`
		} `json:"sources_to_targets"`
	}
	if json.Unmarshal(raw, &native) != nil || native.Units != "kilometers" || len(native.Rows) != len(a) {
		return nil, ErrResponse
	}
	out := make([][]MatrixCell, len(a))
	for i, row := range native.Rows {
		if len(row) != len(b) {
			return nil, ErrResponse
		}
		for j, cell := range row {
			if cell.From == nil || cell.To == nil || *cell.From != i || *cell.To != j || len(cell.Distance) == 0 || len(cell.Time) == 0 {
				return nil, ErrResponse
			}
			v := MatrixCell{}
			if string(cell.Distance) != "null" && string(cell.Time) != "null" {
				var distance, seconds float64
				if json.Unmarshal(cell.Distance, &distance) != nil || json.Unmarshal(cell.Time, &seconds) != nil || !finiteNonnegative(distance) || !finiteNonnegative(seconds) || !finiteNonnegative(distance*1000) {
					return nil, ErrResponse
				}
				m := distance * 1000
				v = MatrixCell{true, &m, &seconds}
			} else if string(cell.Distance) != "null" || string(cell.Time) != "null" {
				return nil, ErrResponse
			}
			out[i] = append(out[i], v)
		}
	}
	return out, nil
}

type Edge struct {
	Sequence int     `json:"sequence"`
	Graph    string  `json:"graph_release"`
	ID       string  `json:"edge_id"`
	WayID    string  `json:"osm_way_id"`
	Forward  bool    `json:"forward_along_osm_way"`
	From     float64 `json:"source_fraction"`
	To       float64 `json:"target_fraction"`
	Metres   float64 `json:"matched_metres"`
}
type Walk struct {
	Graph         string  `json:"graph_release"`
	Edges         []Edge  `json:"edges"`
	Confidence    float64 `json:"native_confidence"`
	BindingStatus string  `json:"binding_status"`
	Precision     string  `json:"precision"`
}

// Trace always preserves protobuf float32 fractions and uint64 identifiers.
// It never substitutes map_snap after an edge_walk failure.
func (c *Client) Trace(ctx context.Context, p Profile, points []Point, exact bool) (Walk, error) {
	if !p.valid() {
		return Walk{}, ErrInput
	}
	shape, e := c.locations(points, 2, 256)
	if e != nil {
		return Walk{}, e
	}
	mode := "map_snap"
	if exact {
		mode = "edge_walk"
	}
	raw, e := c.call(ctx, "trace_attributes", map[string]any{"shape": shape, "shape_match": mode, "costing": p, "units": "kilometers", "format": "pbf", "best_paths": 3})
	if e != nil {
		return Walk{}, e
	}
	api := new(enginepb.Api)
	if e = (proto.UnmarshalOptions{RecursionLimit: 64}).Unmarshal(raw, api); e != nil || api.GetTrip() == nil || len(api.GetTrip().GetRoutes()) == 0 {
		return Walk{}, ErrResponse
	}
	route := api.GetTrip().GetRoutes()[0]
	if len(route.GetLegs()) == 0 {
		return Walk{}, ErrResponse
	}
	out := Walk{Graph: c.graph, Confidence: float64(route.GetConfidenceScore()), BindingStatus: "requires_review", Precision: "native protobuf float32 fractions; identifiers serialized as decimal strings"}
	for _, leg := range route.GetLegs() {
		for _, node := range leg.GetNode() {
			edge := node.GetEdge()
			if edge == nil {
				continue
			}
			from, to := float64(edge.GetSourceAlongEdge()), float64(edge.GetTargetAlongEdge())
			if !finiteNonnegative(from) || !finiteNonnegative(to) || from >= to || to > 1 || edge.GetId() == 0 || edge.GetWayId() == 0 || !finitePositive(float64(edge.GetLengthKm())) {
				return Walk{}, ErrResponse
			}
			out.Edges = append(out.Edges, Edge{len(out.Edges), c.graph, strconv.FormatUint(edge.GetId(), 10), strconv.FormatUint(edge.GetWayId(), 10), edge.GetForward(), from, to, float64(edge.GetLengthKm()) * 1000})
		}
	}
	if len(out.Edges) == 0 || len(out.Edges) > 10000 {
		return Walk{}, ErrResponse
	}
	if !exact {
		ambiguous, e := c.Ambiguous(ctx, p, points)
		if e != nil {
			return Walk{}, e
		}
		if ambiguous {
			out.BindingStatus = "ambiguous"
		}
	}
	return out, nil
}

// Ambiguous compares distinct nearby OSM ways, not opposite directions of one way.
// A conservative two-metre candidate margin is a declared engineering policy.
func (c *Client) Ambiguous(ctx context.Context, p Profile, points []Point) (bool, error) {
	if !p.valid() {
		return false, ErrInput
	}
	locations, e := c.locations(points, 2, 256)
	if e != nil {
		return false, e
	}
	raw, e := c.call(ctx, "locate", map[string]any{"locations": locations, "costing": p, "verbose": true})
	if e != nil {
		return false, e
	}
	var rows []struct {
		Edges []struct {
			Distance float64 `json:"distance"`
			Info     struct {
				Way json.Number `json:"way_id"`
			} `json:"edge_info"`
		} `json:"edges"`
	}
	decoder := json.NewDecoder(bytes.NewReader(raw))
	decoder.UseNumber()
	if decoder.Decode(&rows) != nil || len(rows) != len(points) {
		return false, ErrResponse
	}
	for _, row := range rows {
		if len(row.Edges) == 0 {
			return true, nil
		}
		best := math.Inf(1)
		for _, edge := range row.Edges {
			if !finiteNonnegative(edge.Distance) {
				return false, ErrResponse
			}
			best = math.Min(best, edge.Distance)
		}
		ways := map[string]bool{}
		for _, edge := range row.Edges {
			if edge.Distance <= best+2 {
				v := edge.Info.Way.String()
				if _, err := strconv.ParseUint(v, 10, 64); err != nil || v == "0" {
					return false, ErrResponse
				}
				ways[v] = true
			}
		}
		if len(ways) > 1 {
			return true, nil
		}
	}
	return false, nil
}
func finitePositive(n float64) bool    { return finiteNonnegative(n) && n > 0 }
func finiteNonnegative(n float64) bool { return !math.IsNaN(n) && !math.IsInf(n, 0) && n >= 0 }

func DecodePolyline6(s string) ([]Point, error) {
	if len(s) == 0 || len(s) > 2*1024*1024 {
		return nil, ErrResponse
	}
	out := []Point{}
	offset := 0
	lat, lon := int64(0), int64(0)
	next := func() (int64, error) {
		var n uint64
		var shift uint
		for {
			if offset >= len(s) || shift > 60 {
				return 0, ErrResponse
			}
			ch := s[offset]
			offset++
			if ch < 63 || ch > 126 {
				return 0, ErrResponse
			}
			v := uint64(ch - 63)
			n |= (v & 31) << shift
			if v < 32 {
				break
			}
			shift += 5
		}
		if n&1 != 0 {
			return ^int64(n >> 1), nil
		}
		return int64(n >> 1), nil
	}
	for offset < len(s) {
		a, e := next()
		if e != nil {
			return nil, e
		}
		b, e := next()
		if e != nil {
			return nil, e
		}
		if math.Abs(float64(a)) > 180e6 || math.Abs(float64(b)) > 360e6 {
			return nil, ErrResponse
		}
		lat += a
		lon += b
		p := Point{float64(lon) / 1e6, float64(lat) / 1e6}
		if !p.valid() {
			return nil, ErrResponse
		}
		out = append(out, p)
		if len(out) > 25000 {
			return nil, ErrResponse
		}
	}
	if len(out) < 2 {
		return nil, ErrResponse
	}
	return out, nil
}
