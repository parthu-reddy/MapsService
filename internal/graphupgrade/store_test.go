package graphupgrade

import (
	"fmt"
	"testing"
)

func TestPlanBoundsAndDuplicateSubjects(t *testing.T) {
	for _, n := range []int{0, 127, 128, 129} {
		p := Plan{}
		for i := 0; i < n; i++ {
			p.Items = append(p.Items, Ref{fmt.Sprintf("00000000-0000-4000-8000-%012d", i), 1})
		}
		e := validate(p)
		if (e == nil) != (n > 0 && n <= 128) {
			t.Fatal(n, e)
		}
	}
	for _, items := range [][]Ref{{{"bad", 1}}, {{"00000000-0000-4000-8000-000000000001", 0}}, {{"00000000-0000-4000-8000-000000000001", 1}, {"00000000-0000-4000-8000-000000000001", 2}}} {
		if validate(Plan{Items: items}) == nil {
			t.Fatal("invalid plan")
		}
	}
}
