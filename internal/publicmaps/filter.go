package publicmaps

import (
	"bytes"
	"errors"
	"fmt"
	"net/url"
	"sort"
	"strings"
)

var allowedTileLayers = map[string]bool{
	"boundaries": true,
	"buildings":  true,
	"labels":     true,
	"land":       true,
	"pois":       true,
	"roads":      true,
	"water":      true,
}

func decodeVarint(buf []byte) (uint64, int) {
	var res uint64
	var shift uint
	for i, b := range buf {
		res |= uint64(b&0x7f) << shift
		if (b & 0x80) == 0 {
			return res, i + 1
		}
		shift += 7
		if shift >= 64 {
			return 0, 0
		}
	}
	return 0, 0
}

func encodeVarint(n uint64) []byte {
	var out []byte
	for {
		b := byte(n & 0x7f)
		n >>= 7
		if n != 0 {
			out = append(out, b|0x80)
		} else {
			out = append(out, b)
			break
		}
	}
	return out
}

func extractLayerName(fieldBytes []byte) string {
	pos := 0
	for pos < len(fieldBytes) {
		tag, n := decodeVarint(fieldBytes[pos:])
		if n == 0 {
			return ""
		}
		pos += n
		fn := tag >> 3
		wt := tag & 0x07
		switch wt {
		case 2: // Length-delimited
			length, n := decodeVarint(fieldBytes[pos:])
			if n == 0 || pos+n+int(length) > len(fieldBytes) {
				return ""
			}
			pos += n
			val := fieldBytes[pos : pos+int(length)]
			pos += int(length)
			if fn == 1 { // Layer name
				return string(val)
			}
		case 0: // Varint
			_, n := decodeVarint(fieldBytes[pos:])
			if n == 0 {
				return ""
			}
			pos += n
		case 1: // 64-bit
			if pos+8 > len(fieldBytes) {
				return ""
			}
			pos += 8
		case 5: // 32-bit
			if pos+4 > len(fieldBytes) {
				return ""
			}
			pos += 4
		default:
			return ""
		}
	}
	return ""
}

func parseAllowedLayers(query string) ([]string, string, error) {
	values, err := url.ParseQuery(query)
	if err != nil {
		return nil, "", errors.New("malformed_query")
	}
	for k := range values {
		if k != "layers" && k != "layer" {
			return nil, "", fmt.Errorf("unallowed_query_key: %s", k)
		}
	}
	var rawLayers []string
	for _, valList := range values {
		for _, val := range valList {
			for _, item := range strings.Split(val, ",") {
				t := strings.ToLower(strings.TrimSpace(item))
				if t != "" {
					rawLayers = append(rawLayers, t)
				}
			}
		}
	}
	if len(rawLayers) == 0 {
		return nil, "", errors.New("empty_layers_filter")
	}
	seen := make(map[string]bool)
	var canonical []string
	for _, l := range rawLayers {
		if !allowedTileLayers[l] {
			return nil, "", fmt.Errorf("unallowed_layer: %s", l)
		}
		if !seen[l] {
			seen[l] = true
			canonical = append(canonical, l)
		}
	}
	sort.Strings(canonical)
	canonicalKey := strings.Join(canonical, ",")
	return canonical, canonicalKey, nil
}

func filterMVT(raw []byte, allowed []string) ([]byte, error) {
	allowedSet := make(map[string]bool, len(allowed))
	for _, l := range allowed {
		allowedSet[l] = true
	}

	type layerEntry struct {
		name       string
		fieldBytes []byte
	}
	var nonLayerFields []byte
	var matchedLayers []layerEntry

	pos := 0
	for pos < len(raw) {
		tag, n := decodeVarint(raw[pos:])
		if n == 0 {
			return nil, errors.New("corrupt_protobuf")
		}
		pos += n
		fn := tag >> 3
		wt := tag & 0x07
		switch wt {
		case 2: // Length-delimited
			length, n := decodeVarint(raw[pos:])
			if n == 0 || pos+n+int(length) > len(raw) {
				return nil, errors.New("corrupt_protobuf_length")
			}
			pos += n
			fieldBytes := raw[pos : pos+int(length)]
			pos += int(length)

			if fn == 3 { // Layer field
				layerName := extractLayerName(fieldBytes)
				if allowedSet[layerName] {
					matchedLayers = append(matchedLayers, layerEntry{
						name:       layerName,
						fieldBytes: fieldBytes,
					})
				}
			} else {
				nonLayerFields = append(nonLayerFields, encodeVarint(tag)...)
				nonLayerFields = append(nonLayerFields, encodeVarint(length)...)
				nonLayerFields = append(nonLayerFields, fieldBytes...)
			}
		case 0: // Varint
			v, n := decodeVarint(raw[pos:])
			if n == 0 {
				return nil, errors.New("corrupt_protobuf_varint")
			}
			pos += n
			nonLayerFields = append(nonLayerFields, encodeVarint(tag)...)
			nonLayerFields = append(nonLayerFields, encodeVarint(v)...)
		default:
			return nil, errors.New("unsupported_wire_type")
		}
	}

	// Canonicalize layer ordering in output MVT by layer name
	sort.Slice(matchedLayers, func(i, j int) bool {
		return matchedLayers[i].name < matchedLayers[j].name
	})

	var out bytes.Buffer
	out.Write(nonLayerFields)
	layerTag := encodeVarint((3 << 3) | 2)
	for _, l := range matchedLayers {
		out.Write(layerTag)
		out.Write(encodeVarint(uint64(len(l.fieldBytes))))
		out.Write(l.fieldBytes)
	}
	return out.Bytes(), nil
}
