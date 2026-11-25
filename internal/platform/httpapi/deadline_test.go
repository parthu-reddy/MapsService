package httpapi

import (
	"context"
	"errors"
	"go/ast"
	"go/parser"
	"go/token"
	"io"
	"io/fs"
	"net/http"
	"net/http/httptest"
	"path/filepath"
	"sort"
	"strings"
	"testing"
	"time"
)

// The deadline is set once, when processing starts, and a later Start does not
// extend it. Before Start, first bounds it (none when first <= 0).
func TestMovingDeadlineStartsOnce(t *testing.T) {
	// Nothing here takes the lock before the timer fires, so -race sees an
	// unlocked store of the timer that the callback reads.
	for range 5 {
		d, cancel := NewMovingDeadline(context.Background(), time.Millisecond)
		<-d.Done()
		cancel()
	}
	d, cancel := NewMovingDeadline(context.Background(), 0)
	if _, ok := d.Deadline(); ok {
		t.Fatal("no deadline is set before Start")
	}
	cancel()
	d, cancel = NewMovingDeadline(context.Background(), 50*time.Millisecond)
	defer cancel()
	if at, ok := d.Deadline(); !ok || time.Until(at) > 50*time.Millisecond {
		t.Fatal("first must be reported as the deadline")
	}
	<-d.Done()
	if !errors.Is(d.Err(), context.DeadlineExceeded) {
		t.Fatal(d.Err())
	}
	d, cancel = NewMovingDeadline(context.Background(), 0)
	d.Start(40 * time.Millisecond)
	started := time.Now()
	time.Sleep(20 * time.Millisecond)
	d.Start(time.Hour)
	<-d.Done()
	if !errors.Is(d.Err(), context.DeadlineExceeded) || time.Since(started) > time.Second {
		t.Fatal("a second Start extended the deadline", d.Err())
	}
	cancel()
	d, cancel = NewMovingDeadline(context.Background(), time.Hour)
	cancel()
	if !errors.Is(d.Err(), context.Canceled) {
		t.Fatal("cancel did not end the request", d.Err())
	}
	// A cancelled or earlier parent is seen at once: a dropped connection is 499
	// in the handler that checks Err right after its failed body read.
	for range 100 {
		parent, stop := context.WithCancel(context.Background())
		d, cancel = NewMovingDeadline(parent, time.Hour)
		stop()
		if !errors.Is(d.Err(), context.Canceled) {
			t.Fatal("parent cancellation not seen synchronously", d.Err())
		}
		cancel()
	}
	parent, stop := context.WithTimeout(context.Background(), time.Minute)
	defer stop()
	d, cancel = NewMovingDeadline(parent, 0)
	defer cancel()
	d.Start(time.Hour)
	if at, ok := d.Deadline(); !ok || time.Until(at) > time.Minute {
		t.Fatal("the earlier parent deadline was lost")
	}
}

// slowBody yields one byte per gap.
type slowBody struct {
	left int
	gap  time.Duration
}

func (b *slowBody) Read(p []byte) (int, error) {
	if b.left == 0 {
		return 0, io.EOF
	}
	time.Sleep(b.gap)
	b.left--
	p[0] = 'x'
	return 1, nil
}
func (*slowBody) Close() error { return nil }

// ProcessingBudget does not count the upload: a body slower than the budget
// still gets the whole budget afterwards, and processing beyond it ends.
func TestProcessingBudgetRunsFromTheEndOfTheBody(t *testing.T) {
	const budget = 150 * time.Millisecond
	r := httptest.NewRequest("POST", "/", nil)
	r.Body, r.ContentLength = &slowBody{left: 6, gap: 50 * time.Millisecond}, -1 // 300 ms, twice the budget
	r, cancel := ProcessingBudget(r, budget)
	defer cancel()
	if _, err := io.ReadAll(r.Body); err != nil || r.Context().Err() != nil {
		t.Fatalf("read=%v ctx=%v: the upload was counted against the budget", err, r.Context().Err())
	}
	ended := time.Now()
	<-r.Context().Done()
	if waited := time.Since(ended); !errors.Is(r.Context().Err(), context.DeadlineExceeded) || waited < budget-20*time.Millisecond {
		t.Fatalf("err=%v after %v, want DeadlineExceeded after about %v from the end of the body", r.Context().Err(), waited, budget)
	}

	bodyless := httptest.NewRequest("GET", "/", http.NoBody)
	bodyless, cancel = ProcessingBudget(bodyless, budget)
	defer cancel()
	if deadline, ok := bodyless.Context().Deadline(); !ok || time.Until(deadline) > budget {
		t.Fatal("a bodyless request must have its budget from now")
	}
}

// A handler that reads its body after taking a fixed timeout on the request
// context counts the client's upload against its own budget: a slow valid
// upload becomes 504. Found on the real chain (6 MB area create at 1 MB/s,
// AREA_TIMEOUT at 3.3 s). This fails when any product handler does so.
func TestNoHandlerTimesItsUploadWithAFixedTimeout(t *testing.T) {
	root := filepath.Join("..", "..", "..")
	var violations []string
	timeouts := 0
	for _, dir := range []string{"internal", "cmd"} {
		err := filepath.WalkDir(filepath.Join(root, dir), func(path string, d fs.DirEntry, err error) error {
			if err != nil || d.IsDir() || !strings.HasSuffix(path, ".go") || strings.HasSuffix(path, "_test.go") {
				return err
			}
			fset := token.NewFileSet()
			file, err := parser.ParseFile(fset, path, nil, 0)
			if err != nil {
				return err
			}
			ast.Inspect(file, func(n ast.Node) bool {
				var body *ast.BlockStmt
				switch fn := n.(type) {
				case *ast.FuncDecl:
					body = fn.Body
				case *ast.FuncLit:
					body = fn.Body
				}
				if body == nil {
					return true
				}
				var fixed []token.Pos
				lastRead := token.NoPos
				ast.Inspect(body, func(m ast.Node) bool {
					if lit, ok := m.(*ast.FuncLit); ok && lit != n {
						return false // checked as its own function
					}
					call, ok := m.(*ast.CallExpr)
					if !ok {
						return true
					}
					sel, _ := call.Fun.(*ast.SelectorExpr)
					name := ""
					if sel != nil {
						name = sel.Sel.Name
					} else if id, ok := call.Fun.(*ast.Ident); ok {
						name = id.Name
					}
					if sel != nil && (name == "WithTimeout" || name == "WithDeadline") && len(call.Args) > 0 {
						if parent, ok := call.Args[0].(*ast.CallExpr); ok {
							if ps, ok := parent.Fun.(*ast.SelectorExpr); ok && ps.Sel.Name == "Context" {
								if x, ok := ps.X.(*ast.Ident); ok && x.Name == "r" {
									fixed = append(fixed, call.Pos())
									timeouts++
								}
							}
						}
					}
					for _, arg := range call.Args {
						reads := false
						if s, ok := arg.(*ast.SelectorExpr); ok && s.Sel.Name == "Body" {
							if x, ok := s.X.(*ast.Ident); ok && x.Name == "r" {
								reads = true
							}
						}
						if x, ok := arg.(*ast.Ident); ok && x.Name == "r" && strings.HasPrefix(name, "Decode") {
							reads = true
						}
						if reads && call.Pos() > lastRead {
							lastRead = call.Pos()
						}
					}
					return true
				})
				for _, pos := range fixed {
					if lastRead != token.NoPos && pos < lastRead {
						rel, _ := filepath.Rel(root, fset.Position(pos).Filename)
						violations = append(violations, filepath.ToSlash(rel))
					}
				}
				return true
			})
			return nil
		})
		if err != nil {
			t.Fatal(err)
		}
	}
	if timeouts == 0 {
		t.Fatal("no request-context timeouts found; the check no longer inspects anything")
	}
	sort.Strings(violations)
	if len(violations) > 0 {
		t.Fatalf("fixed timeout taken before the body is read (use httpapi.ProcessingBudget): %v", violations)
	}
}
