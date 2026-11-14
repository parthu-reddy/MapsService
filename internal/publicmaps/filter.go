package publicmaps

import (
	"errors"
	"net/url"
	"sort"
	"strings"
	"unicode/utf8"

	"google.golang.org/protobuf/encoding/protowire"
)

const maxLayerQueryBytes = 512

func parseAllowedLayers(query string) (string, error) {
	if len(query) > maxLayerQueryBytes {
		return "", errors.New("filter query exceeds budget")
	}
	values, err := url.ParseQuery(query)
	if err != nil {
		return "", errors.New("malformed filter query")
	}
	seen := map[string]bool{}
	for key, entries := range values {
		if key != "layers" && key != "layer" {
			return "", errors.New("unsupported filter parameter")
		}
		for _, entry := range entries {
			for _, item := range strings.Split(entry, ",") {
				layer := strings.ToLower(strings.TrimSpace(item))
				switch layer {
				case "boundaries", "buildings", "labels", "land", "pois", "roads", "water":
					seen[layer] = true
				default:
					return "", errors.New("unsupported tile layer")
				}
			}
		}
	}
	if len(seen) == 0 {
		return "", errors.New("empty layer filter")
	}
	layers := make([]string, 0, len(seen))
	for layer := range seen {
		layers = append(layers, layer)
	}
	sort.Strings(layers)
	return strings.Join(layers, ","), nil
}

func tileLayerName(raw []byte) (string, error) {
	var name string
	for len(raw) > 0 {
		number, wire, n := protowire.ConsumeField(raw)
		if n < 0 {
			return "", protowire.ParseError(n)
		}
		if number == 1 {
			_, _, tag := protowire.ConsumeTag(raw)
			value, m := protowire.ConsumeString(raw[tag:n])
			if wire != protowire.BytesType || m <= 0 || name != "" || value == "" || !utf8.ValidString(value) {
				return "", errors.New("invalid vector tile layer name")
			}
			name = value
		}
		raw = raw[n:]
	}
	if name == "" {
		return "", errors.New("missing vector tile layer name")
	}
	return name, nil
}

func filterMVT(raw []byte, canonicalLayers string) ([]byte, error) {
	layers := "," + canonicalLayers + ","
	out := make([]byte, 0, len(raw))
	for len(raw) > 0 {
		number, wire, n := protowire.ConsumeField(raw)
		if n < 0 {
			return nil, protowire.ParseError(n)
		}
		if number != 3 {
			out = append(out, raw[:n]...)
		} else {
			if wire != protowire.BytesType {
				return nil, errors.New("invalid vector tile layer")
			}
			_, _, tag := protowire.ConsumeTag(raw)
			layer, _ := protowire.ConsumeBytes(raw[tag:n])
			name, err := tileLayerName(layer)
			if err != nil {
				return nil, err
			}
			if !strings.Contains(name, ",") && strings.Contains(layers, ","+name+",") {
				out = append(out, raw[:n]...)
			}
		}
		raw = raw[n:]
	}
	return out, nil
}
