package routinggraph

import (
	"bytes"
	"context"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"sync/atomic"
	"testing"
	"time"
)

// replica answers every request with status and its name, echoing the body, and counts what it served.
func replica(t *testing.T, name string, status int, served *atomic.Int32) string {
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		served.Add(1)
		body, _ := io.ReadAll(r.Body)
		w.WriteHeader(status)
		_, _ = w.Write([]byte(name + ":" + r.Host + ":" + string(body)))
	}))
	t.Cleanup(s.Close)
	return s.Listener.Addr().String()
}

// refused is an address nothing listens on, as a removed replica is.
func refused(t *testing.T) string {
	l, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	address := l.Addr().String()
	_ = l.Close()
	return address
}

func ask(t *testing.T, first string, others []string) (int, string, error) {
	client := engineClient(&http.Transport{}, time.Second)
	client.Transport.(*rotating).replicas = func(context.Context, string) []string { return others }
	req, err := http.NewRequest("POST", "http://"+first+"/route", bytes.NewReader([]byte("q")))
	if err != nil {
		t.Fatal(err)
	}
	response, err := client.Do(req)
	if err != nil {
		return 0, "", err
	}
	defer response.Body.Close()
	body, _ := io.ReadAll(response.Body)
	return response.StatusCode, string(body), nil
}

// A replica being removed answers 503 until it is killed (scale_down_check, 20 Dec 2026): the other one is asked.
func TestAStoppingReplicaIsReplacedByAnother(t *testing.T) {
	var stopping, healthy atomic.Int32
	first := replica(t, "stopping", 503, &stopping)
	second := replica(t, "healthy", 200, &healthy)
	status, body, err := ask(t, first, []string{first, second})
	if err != nil || status != 200 || body != "healthy:"+first+":q" {
		t.Fatalf("want the healthy replica with the same host and body, got %d %q %v", status, body, err)
	}
}

func TestARemovedReplicaIsReplacedByAnother(t *testing.T) {
	var healthy atomic.Int32
	first := refused(t)
	second := replica(t, "healthy", 200, &healthy)
	if status, _, err := ask(t, first, []string{first, second}); err != nil || status != 200 {
		t.Fatalf("want the healthy replica, got %d %v", status, err)
	}
}

func TestWithoutAnotherReplicaTheAnswerIsKept(t *testing.T) {
	var only atomic.Int32
	first := replica(t, "only", 503, &only)
	status, body, err := ask(t, first, []string{first})
	if err != nil || status != 503 || body != "only:"+first+":q" || only.Load() != 1 {
		t.Fatalf("one replica must be asked once and its answer returned, got %d %q %v (%d calls)", status, body, err, only.Load())
	}
}

func TestOtherAnswersAreNotRetried(t *testing.T) {
	for _, code := range []int{200, 400, 500} {
		var served, other atomic.Int32
		first := replica(t, "first", code, &served)
		second := replica(t, "second", 200, &other)
		if status, _, err := ask(t, first, []string{first, second}); err != nil || status != code || other.Load() != 0 {
			t.Fatalf("%d must be returned as it is, got %d %v (%d retries)", code, status, err, other.Load())
		}
	}
}

func TestEveryReplicaStoppingStillAnswers(t *testing.T) {
	var a, b atomic.Int32
	first := replica(t, "a", 503, &a)
	second := replica(t, "b", 503, &b)
	if status, _, err := ask(t, first, []string{first, second}); err != nil || status != 503 {
		t.Fatalf("want 503, got %d %v", status, err)
	}
}

func TestReplicaAddressesResolveTheEngineName(t *testing.T) {
	found := resolveReplicas(context.Background(), "localhost:8002")
	if len(found) == 0 {
		t.Fatal("localhost must resolve")
	}
	for _, address := range found {
		host, port, err := net.SplitHostPort(address)
		if err != nil || port != "8002" || net.ParseIP(host) == nil {
			t.Fatalf("want ip:8002, got %q", address)
		}
	}
}
