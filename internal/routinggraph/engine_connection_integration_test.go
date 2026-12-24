//go:build integration

package routinggraph

import (
	"bytes"
	"io"
	"net/http"
	"os"
	"slices"
	"strings"
	"sync"
	"testing"
	"time"
)

// The real pool client against the pinned engine, started by
// execution/maps-priority/p14-t007-oracle/valhalla_request_history.py --client.
func engineURL(t *testing.T, name string) string {
	t.Helper()
	value := os.Getenv(name)
	if value == "" {
		t.Skip("owned local engine only")
	}
	return value
}

func locate(client *http.Client, url string, body []byte) (int, []byte, time.Duration, error) {
	started := time.Now()
	response, err := client.Post(url+"/locate", "application/json", bytes.NewReader(body))
	if err != nil {
		return 0, nil, 0, err
	}
	defer response.Body.Close()
	raw, err := io.ReadAll(response.Body)
	return response.StatusCode, raw, time.Since(started), err
}

func locateBody() []byte {
	return []byte(`{"verbose":true,"costing":"auto","locations":[` + strings.TrimSuffix(strings.Repeat(`{"lon":77.594169,"lat":12.9709516,"radius":300},`, 2), ",") + `]}`)
}

// Every answer must arrive whole across many connection changes, with both slots busy.
func TestRecyclingAgainstTheRealEngineLosesNothingAndCostsNoTime(t *testing.T) {
	url := engineURL(t, "MAPS_VALHALLA_URL")
	const each = 3000
	run := func(name string, client *http.Client) {
		status, want, _, err := locate(client, url, locateBody())
		if err != nil || status != 200 {
			t.Fatalf("%s: status %d %v", name, status, err)
		}
		var mu sync.Mutex
		var took []time.Duration
		var wg sync.WaitGroup
		failed := 0
		for range CountryEngineSlots {
			wg.Go(func() {
				for range each {
					status, raw, elapsed, err := locate(client, url, locateBody())
					mu.Lock()
					took = append(took, elapsed)
					if err != nil || status != 200 || !bytes.Equal(raw, want) {
						if failed++; failed < 4 {
							t.Errorf("%s: status %d, %d of %d bytes, %v", name, status, len(raw), len(want), err)
						}
					}
					mu.Unlock()
				}
			})
		}
		wg.Wait()
		slices.Sort(took)
		t.Logf("%s: %d answers of %d bytes, %d failed; p50 %s p99 %s p99.9 %s max %s", name, len(took), len(want), failed, took[len(took)/2], took[len(took)*99/100], took[len(took)*999/1000], took[len(took)-1])
	}
	run("kept open", &http.Client{Transport: poolTransport(CountryEngineSlots), Timeout: 5 * time.Second})
	run("recycled", engineClient(poolTransport(CountryEngineSlots), 5*time.Second))
}

// An engine whose timeout is 0 s times out whatever is in flight when the second changes and other traffic wakes its
// server loop: the answer is a 504, which callers see as an unavailable engine, and the engine keeps serving.
func TestTheRealEnginesTimeoutAnswers504AndKeepsServing(t *testing.T) {
	url := engineURL(t, "MAPS_VALHALLA_TIMEOUT_URL")
	client := engineClient(poolTransport(CountryEngineSlots), 5*time.Second)
	var mu sync.Mutex
	var wg sync.WaitGroup
	timedOut, served, recovered, other := 0, 0, 0, 0
	for range CountryEngineSlots {
		wg.Go(func() {
			after := false
			for deadline := time.Now().Add(20 * time.Second); time.Now().Before(deadline); {
				status, raw, _, err := locate(client, url, locateBody())
				mu.Lock()
				switch {
				case err == nil && status == 200:
					served++
					if after {
						recovered++
					}
					after = false
				case err == nil && status == http.StatusGatewayTimeout:
					if e := engineFailure(status, raw); e != ErrUnavailable {
						t.Errorf("504 became %v", e)
					}
					timedOut++
					after = true
				default:
					if other++; other < 4 {
						t.Errorf("status %d, %d bytes, %v", status, len(raw), err)
					}
				}
				mu.Unlock()
			}
		})
	}
	wg.Wait()
	t.Logf("served %d, timed out %d, served right after a timeout %d, other %d", served, timedOut, recovered, other)
	if timedOut == 0 || recovered == 0 {
		t.Fatal("the timeout was not observed, or nothing was served after it")
	}
}
