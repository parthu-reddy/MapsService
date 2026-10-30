package main

import (
	"net/http/httptest"
	"testing"
)

func TestProofGrammarRejectsBeforeNativeDatabase(t *testing.T) {
	for _, path := range []string{"/", "/proof?query=PRIVATE-canary", "/proof?"} {
		request := httptest.NewRequest("GET", path, nil)
		out := httptest.NewRecorder()
		handler().ServeHTTP(out, request)
		if out.Code != 404 || out.Header().Get("X-Request-ID") != "" {
			t.Fatal("grammar attempted native proof", path, out.Code)
		}
	}
	request := httptest.NewRequest("POST", "/proof", nil)
	out := httptest.NewRecorder()
	handler().ServeHTTP(out, request)
	if out.Code != 404 {
		t.Fatal(out.Code)
	}
}
