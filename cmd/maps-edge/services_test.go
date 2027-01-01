package main

import (
	"net/http"
	"net/http/httptest"
	"testing"

	"mapsservice.local/maps/internal/identity"
)

func TestTheMapRunsWithoutAServicesDoorAndRefusesAWrongOne(t *testing.T) {
	next := http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) { w.WriteHeader(http.StatusTeapot) })
	handler, places, closeDoor, err := withServices("", &identity.JavaAdapter{}, identity.JavaAdapterConfig{}, nil, next)
	if err != nil || places != nil {
		t.Fatalf("no address means no services: places %v, error %v", places, err)
	}
	defer closeDoor()
	for path, want := range map[string]int{"/api/v1/anything": http.StatusTeapot, "/api/v1/marketplace/map-places": http.StatusNotFound} {
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, httptest.NewRequest(http.MethodGet, path, nil))
		if w.Code != want {
			t.Errorf("%s answers %d, want %d", path, w.Code, want)
		}
	}
	// A setting that is there but wrong stops the start, so that nobody believes that services are open.
	for _, address := range []string{"http://door.test", "https://door.test:9444"} {
		if _, _, _, err := withServices(address, &identity.JavaAdapter{}, identity.JavaAdapterConfig{}, nil, next); err == nil {
			t.Errorf("%s without its files must be refused", address)
		}
	}
}
