package strictjson

import (
	"strings"
	"testing"
)

// A request document of ordinary size: twenty stops and their options.
var request = []byte(`{"a":1,"b":[` + strings.TrimSuffix(strings.Repeat(`{"lon":77.5945627,"lat":12.9715987},`, 20), ",") + `],"c":{"profile":"car","language":"en"}}`)

func BenchmarkDecode(b *testing.B) {
	for b.Loop() {
		if err := Decode(request, new(document), Rules{Bytes: 65536, Depth: 8}); err != nil {
			b.Fatal(err)
		}
	}
}

// Unlike time, the number of allocations does not depend on the machine. The limit is about 15 % above today's.
func TestDecodeKeepsItsAllocations(t *testing.T) {
	if n := testing.AllocsPerRun(100, func() {
		if err := Decode(request, new(document), Rules{Bytes: 65536, Depth: 8}); err != nil {
			t.Fatal(err)
		}
	}); n > 450 {
		t.Fatalf("%.0f allocations", n)
	}
}
