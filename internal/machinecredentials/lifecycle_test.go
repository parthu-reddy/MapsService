package machinecredentials

import (
	"context"
	"errors"
	"strings"
	"testing"
	"time"
)

// Out-of-bounds requests are refused before any database work (nil db).
func TestRotationAndRevocationBoundsRefuseBeforeTheDatabase(t *testing.T) {
	const client = "aaaaaaaa-1111-4111-8111-11111111111b"
	for _, tc := range []struct {
		name              string
		client            string
		lifetime, overlap time.Duration
	}{
		{"client-not-uuid", "client-1", time.Hour, time.Minute},
		{"uppercase-client", strings.ToUpper(client), time.Hour, time.Minute},
		{"lifetime-too-long", client, MaxLifetime + time.Second, time.Minute},
		{"lifetime-too-short", client, MinLifetime - time.Second, 0},
		{"overlap-too-long", client, time.Hour, MaxOverlap + time.Second},
		{"negative-overlap", client, time.Hour, -time.Second},
		{"overlap-not-below-lifetime", client, 2 * time.Minute, 2 * time.Minute},
	} {
		if _, _, err := Rotate(context.Background(), nil, tc.client, tc.lifetime, tc.overlap); !errors.Is(err, ErrInput) {
			t.Fatalf("%s: %v; want ErrInput", tc.name, err)
		}
	}
	for _, h := range []string{"", "abc", strings.Repeat("A", 64), strings.Repeat("a", 63)} {
		if err := Revoke(context.Background(), nil, h); !errors.Is(err, ErrInput) {
			t.Fatalf("revoke %q: %v; want ErrInput", h, err)
		}
	}
}
