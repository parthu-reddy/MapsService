//go:build integration

package nativelease

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"io"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"testing"
	"time"

	"mapsservice.local/maps/internal/routinggraph"
)

// This is a real foreground Valhalla service in the existing pinned image and
// tiny immutable G1 graph. It does not certify other engines/container hosting.
func TestNativeValhallaInheritedReadersAndDrain(t *testing.T) {
	if os.Getenv("MAPS_NATIVE_READER_FIXTURE") != "owned-disposable" {
		t.Skip("owned pinned Valhalla fixture required")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 40*time.Second)
	defer cancel()
	s, _, _ := fixture(t)
	root, err := os.OpenRoot("/data")
	if err != nil {
		t.Fatal(err)
	}
	defer root.Close()
	manifest, err := routinggraph.Verify(ctx, root)
	if err != nil {
		t.Fatal(err)
	}
	files := []string{}
	before := map[string]string{}
	err = filepath.WalkDir("/data", func(name string, entry os.DirEntry, e error) error {
		if e != nil {
			return e
		}
		if entry.IsDir() {
			return nil
		}
		if len(files) >= MaxProcessFiles {
			return ErrIntegrity
		}
		b, e := os.ReadFile(name)
		if e != nil {
			return e
		}
		sum := sha256.Sum256(b)
		before[name] = hex.EncodeToString(sum[:])
		files = append(files, name)
		return nil
	})
	if err != nil || len(files) != 8 {
		t.Fatal("expected exact retained tiny graph file closure", err, len(files))
	}
	executable, err := exec.LookPath("valhalla_service")
	if err != nil {
		t.Fatal(err)
	}
	executable, err = filepath.EvalSymlinks(executable)
	if err != nil {
		t.Fatal(err)
	}
	cmd := exec.Command(executable, "/data/valhalla.json", "1")
	cmd.Stdout, cmd.Stderr = io.Discard, io.Discard
	p, err := s.Start(ctx, cmd, files)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() {
		stopCtx, stopCancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer stopCancel()
		if e := p.Stop(stopCtx); e != nil {
			// If the engine ignores TERM, bounded Stop kills it but still returns
			// refusal. A second bounded call verifies the actual reap.
			reapCtx, reapCancel := context.WithTimeout(context.Background(), 5*time.Second)
			defer reapCancel()
			if e = p.Stop(reapCtx); e != nil {
				t.Error("owned engine teardown", e)
			}
		}
	})
	pool, err := routinggraph.New(ctx, root, "http://127.0.0.1:8002")
	if err != nil {
		t.Fatal(err)
	}
	defer pool.Close()
	l, err := pool.Pin("")
	if err != nil {
		t.Fatal(err)
	}
	deadline := time.Now().Add(15 * time.Second)
	for {
		if _, err = l.Check(ctx); err == nil {
			break
		}
		if time.Now().After(deadline) {
			t.Fatal("native readiness deadline", err)
		}
		time.Sleep(50 * time.Millisecond)
	}
	route, err := l.RouteAuto(ctx, []routinggraph.Point{{Lon: 77.592, Lat: 12.97}, {Lon: 77.608, Lat: 12.97}})
	if err != nil || route.GraphRelease != manifest.Release || route.Distance < 1700 || route.Distance > 1800 {
		t.Fatal("independent tiny source route", err, route.Distance)
	}
	for i, name := range files {
		// Inspect the actual child's descriptors after native startup and route.
		// The parent-held guard alone cannot prove the engine retained them.
		key, _, e := objectKey(name)
		if e != nil {
			t.Fatal(e)
		}
		guard, e := s.root.Stat(key)
		if e != nil {
			t.Fatal(e)
		}
		fd := "/proc/" + strconv.Itoa(p.cmd.Process.Pid) + "/fd/" + strconv.Itoa(3+i)
		child, e := os.Stat(fd)
		if e != nil || !os.SameFile(guard, child) {
			t.Fatal("actual native engine dropped inherited lease", i, e)
		}
		if e = s.Retire(ctx, name, func(context.Context) error { t.Error("live native reader reached action"); return nil }); e != ErrBusy {
			t.Fatal("native reader failed exclusive fence", e)
		}
	}
	t.Logf("Actual pinned Valhalla retains all%dphysical reader descriptors after native readiness and source route", len(files))
	stopStarted := time.Now()
	// The original immutable native recipe declares28s drain +1s shutdown.
	// Exercise it under the existing30s APIcap, not an unrelated5s golden.
	stopCtx, stopCancel := context.WithTimeout(ctx, 30*time.Second)
	err = p.Stop(stopCtx)
	stopCancel()
	if err != nil {
		t.Fatal("actual native drain did not complete under30second declared cap", err)
	}
	if _, err = os.Stat("/proc/" + strconv.Itoa(p.cmd.Process.Pid)); !os.IsNotExist(err) {
		t.Fatal("native child was not reaped", err)
	}
	client := &http.Client{Timeout: time.Second}
	if response, e := client.Get("http://127.0.0.1:8002/status"); e == nil {
		_ = response.Body.Close()
		t.Fatal("native listener survived successful drain")
	}
	for _, name := range files {
		if err = s.Retire(ctx, name, func(context.Context) error { return nil }); err != nil {
			t.Fatal("reaped engine retained a physical reader", err)
		}
		b, e := os.ReadFile(name)
		if e != nil {
			t.Fatal(e)
		}
		sum := sha256.Sum256(b)
		if hex.EncodeToString(sum[:]) != before[name] {
			t.Fatal("native drain changed input bytes")
		}
	}
	fmt.Printf("NativeReaderProof files=%d inherited_fds=%d route_metres=%.3f stopped_and_reaped=true listener_absent=true payloads_unchanged=true drain_ms=%d\n", len(files), len(files), route.Distance, time.Since(stopStarted).Milliseconds())
}
