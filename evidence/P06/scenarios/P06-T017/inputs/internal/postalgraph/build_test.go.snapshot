package postalgraph

import (
	"context"
	"testing"
)

func TestBudgetAndArguments(t *testing.T) {
	for _, v := range [][3]int{{CodeLimit - 1, 1, 0}, {CodeLimit, 1, 0}, {1, VertexLimit - 1, 0}, {1, VertexLimit, 0}, {1, 1, PairLimit - 1}, {1, 1, PairLimit}} {
		if budget(v[0], v[1], v[2]) != nil {
			t.Fatal(v)
		}
	}
	for _, v := range [][3]int{{CodeLimit + 1, 1, 0}, {1, VertexLimit + 1, 0}, {1, 1, PairLimit + 1}} {
		if budget(v[0], v[1], v[2]) != Issue("TOO_COMPLEX") {
			t.Fatal(v)
		}
	}
	if _, err := Build(context.Background(), nil, "invalid"); err != Issue("INVALID_ARGUMENT") {
		t.Fatal(err)
	}
}
