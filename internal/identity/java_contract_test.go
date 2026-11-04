package identity

import (
	"context"
	"encoding/json"
	"errors"
	"mapsservice.local/maps/internal/access"
	"os"
	"testing"
)

// Compiled and invoked by the Java TLS transport test. Storage ports are mocked
// there; both the Java producer and this Go decoder/transport are production code.
func TestJavaProducerContract(t *testing.T) {
	path := os.Getenv("MAPS_JAVA_CONTRACT_FIXTURE")
	if path == "" {
		t.Skip("requires owned live Java TLS fixture")
	}
	raw, err := os.ReadFile(path)
	if err != nil {
		t.Fatal("owned fixture unavailable")
	}
	var fixture struct {
		Client     JavaClientConfig `json:"client"`
		Credential string           `json:"credential"`
		Subject    string           `json:"subject"`
		Session    string           `json:"session"`
		Active     bool             `json:"active"`
	}
	if json.Unmarshal(raw, &fixture) != nil {
		t.Fatal("owned fixture invalid")
	}
	client, err := NewJavaClient(fixture.Client)
	if err != nil {
		t.Fatal("client configuration refused")
	}
	defer client.Close()
	decision, err := client.validate(context.Background(), fixture.Credential)
	if !fixture.Active {
		if !errors.Is(err, access.ErrUnauthenticated) {
			t.Fatal("Java inactivity was not refused")
		}
		return
	}
	if err != nil || decision.subject != fixture.Subject || decision.sessionID != fixture.Session {
		t.Fatal("Java producer/Go consumer contract mismatch")
	}
}
