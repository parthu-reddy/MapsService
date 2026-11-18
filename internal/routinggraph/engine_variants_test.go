package routinggraph

import (
	"context"
	"encoding/json"
	"errors"
	"testing"
)

func TestSealBindsApprovedEngineVariant(t *testing.T) {
	releases := map[string]bool{}
	for _, engine := range []string{EngineImage, AMD64EngineImage} {
		t.Run(engine, func(t *testing.T) {
			root := structural(t)
			manifest, err := SealForEngine(context.Background(), root, engine)
			if err != nil || manifest.Engine != engine || releases[manifest.Release] {
				t.Fatalf("engine variant not bound to a distinct release: %+v %v", manifest, err)
			}
			releases[manifest.Release] = true
			verified, err := Verify(context.Background(), root)
			if err != nil || verified.Release != manifest.Release || verified.Engine != engine {
				t.Fatalf("explicit immutable engine was not preserved: %+v %v", verified, err)
			}
			if engine == EngineImage {
				manifest.Engine = AMD64EngineImage
			} else {
				manifest.Engine = EngineImage
			}
			raw, _ := json.Marshal(manifest)
			if err := root.Chmod("manifest.json", 0o600); err != nil {
				t.Fatal(err)
			}
			if err := root.WriteFile("manifest.json", raw, 0o600); err != nil {
				t.Fatal(err)
			}
			if _, err := Verify(context.Background(), root); !errors.Is(err, ErrInvalid) {
				t.Fatal("changed engine without a new release identity was accepted", err)
			}
		})
	}
}

func TestSealRejectsUnapprovedEngineWithoutWriting(t *testing.T) {
	for _, engine := range []string{"", "ghcr.io/valhalla/valhalla:3.9.1", EngineImage + "-other"} {
		root := structural(t)
		if _, err := SealForEngine(context.Background(), root, engine); !errors.Is(err, ErrInvalid) {
			t.Fatal("unapproved engine was accepted", engine, err)
		}
		if _, err := root.Stat("manifest.json"); err == nil {
			t.Fatal("rejected engine left a sealed candidate")
		}
	}
}
