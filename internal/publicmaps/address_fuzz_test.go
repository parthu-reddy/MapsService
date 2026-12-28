package publicmaps

import (
	"bytes"
	"strconv"
	"strings"
	"testing"

	"google.golang.org/protobuf/encoding/protowire"
)

// FuzzAddress: a tile address from the URL becomes part of a cache key and of the path asked of the tile server. Only
// the one plain spelling of a tile that can exist may pass.
func FuzzAddress(f *testing.F) {
	for _, a := range [][3]string{{"0", "0", "0"}, {"14", "16383", "16383"}, {"14", "16384", "0"}, {"15", "0", "0"}, {"01", "0", "0"}, {"+1", "0", "0"}, {"1", "-0", "0"},
		{"1", "0", "../x"}, {"1", "0", "0?a"}, {"1", "1_0", "0"}, {"", "", ""}, {"99999999999999999999", "0", "0"}} {
		f.Add(a[0], a[1], a[2])
	}
	f.Fuzz(func(t *testing.T, z, x, y string) {
		key, ok := address(z, x, y)
		if !ok {
			if key != "" {
				t.Fatalf("refused, but gave %q", key)
			}
			return
		}
		parts := strings.Split(key, "/")
		if len(parts) != 3 || key != z+"/"+x+"/"+y || len(key) > len("14/16383/16383") || strings.Trim(key, "0123456789/") != "" {
			t.Fatalf("%q, %q, %q gave %q", z, x, y, key)
		}
		zoom, _ := strconv.Atoi(z)
		for _, part := range parts[1:] {
			if n, err := strconv.Atoi(part); err != nil || zoom > 14 || n >= 1<<zoom {
				t.Fatalf("%q does not exist", key)
			}
		}
	})
}

// FuzzFilterMVT: the layer filter cuts a stored tile by a list from the URL. The result holds the asked layers only, in
// their own bytes, and filtering it again changes nothing.
func FuzzFilterMVT(f *testing.F) {
	layer := func(name string) []byte {
		body := protowire.AppendString(protowire.AppendTag(nil, 1, protowire.BytesType), name)
		body = protowire.AppendVarint(protowire.AppendTag(body, 15, protowire.VarintType), 2)
		return protowire.AppendBytes(protowire.AppendTag(nil, 3, protowire.BytesType), body)
	}
	tile := bytes.Join([][]byte{layer("water"), layer("roads"), layer("land")}, nil)
	for _, query := range []string{"layers=water", "layers=roads,%20Water&layer=land", "layers=", "layers=water,secret", "layers=%zz", "x=1", ""} {
		f.Add(tile, query)
	}
	f.Add(layer("water,roads"), "layers=water,roads")
	f.Add(tile[:len(tile)-3], "layers=land")
	f.Add([]byte{0x1a, 0xff, 0xff, 0xff, 0xff, 0x0f}, "layers=land")
	f.Fuzz(func(t *testing.T, raw []byte, query string) {
		layers, err := parseAllowedLayers(query)
		if err != nil {
			return
		}
		if again, err := parseAllowedLayers("layers=" + layers); err != nil || again != layers {
			t.Fatalf("%q is not the one spelling of its layers: %q, %v", layers, again, err)
		}
		out, err := filterMVT(raw, layers)
		if err != nil {
			return
		}
		if len(out) > len(raw) {
			t.Fatal("the filter made the tile larger")
		}
		if again, err := filterMVT(out, layers); err != nil || !bytes.Equal(again, out) {
			t.Fatalf("filtering twice differs: %v", err)
		}
		for rest := out; len(rest) > 0; {
			number, _, n := protowire.ConsumeField(rest)
			if number == 3 {
				_, _, tag := protowire.ConsumeTag(rest)
				body, _ := protowire.ConsumeBytes(rest[tag:n])
				name, err := tileLayerName(body)
				if err != nil || !strings.Contains(","+layers+",", ","+name+",") {
					t.Fatalf("%q was not asked for: %v", name, err)
				}
			}
			rest = rest[n:]
		}
	})
}
