package publicmaps

import (
	"bytes"
	"strings"
	"testing"
)

func TestParseAllowedLayers(t *testing.T) {
	for _, query := range []string{"layers=roads,pois", "layers=pois&layers=roads", "layers=roads&layers=pois&layers=roads", "layer=POIS,roads"} {
		if key, err := parseAllowedLayers(query); err != nil || key != "pois,roads" {
			t.Fatalf("canonical filter for %q: %q, %v", query, key, err)
		}
	}
	for _, query := range []string{"", "layers=", "layers=roads&evil=drop", "layers=roads,secret_layer", "layers=roads,", "layer=%zz", strings.Repeat("layer=roads&", 50)} {
		if _, err := parseAllowedLayers(query); err == nil {
			t.Fatalf("accepted invalid filter %q", query)
		}
	}
}

var roadLayer = []byte("\x1a\x07\x0a\x05roads")
var poiLayer = []byte("\x1a\x06\x0a\x04pois")
var waterLayer = []byte("\x1a\x07\x0a\x05water")

func TestFilterMVTDeterminism(t *testing.T) {
	raw := bytes.Join([][]byte{roadLayer, waterLayer, poiLayer}, nil)
	for _, query := range []string{"layers=roads,pois", "layers=pois&layers=roads"} {
		key, err := parseAllowedLayers(query)
		if err != nil {
			t.Fatal(err)
		}
		got, err := filterMVT(raw, key)
		if err != nil || !bytes.Equal(got, bytes.Join([][]byte{roadLayer, poiLayer}, nil)) {
			t.Fatalf("filtered payload did not preserve selected layers: %x, %v", got, err)
		}
	}
	for _, raw := range [][]byte{
		[]byte("\x1a\xff\xff\xff\xff\xff\xff\xff\xff\xff\x01"),
		[]byte("\x1a\x02\x0a\x7f"),
		[]byte("\x1a\x08\x0a\x02ab\x0a\x02cd"),
		[]byte("\x18\x01"),
	} {
		if _, err := filterMVT(raw, "roads"); err == nil {
			t.Fatalf("malformed layer accepted: %x", raw)
		}
	}
}
