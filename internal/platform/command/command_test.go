package command

import (
	"context"
	"errors"
	"io"
	"os"
	"os/exec"
	"strings"
	"syscall"
	"testing"
	"time"
)

// The test binary itself is the tool: Main ends the process, so it runs in a second one.
func TestMain(m *testing.M) {
	if os.Getenv("COMMAND_UNDER_TEST") == "" {
		os.Exit(m.Run())
	}
	Main(func(ctx context.Context, args []string, out, logs io.Writer) int {
		if args[0] == "wait" {
			_, _ = io.WriteString(out, "ready")
			select {
			case <-ctx.Done():
				return 7
			case <-time.After(20 * time.Second):
				return 1
			}
		}
		_, _ = io.WriteString(out, strings.Join(args, " "))
		_, _ = io.WriteString(logs, "a log line")
		return 3
	})
}

func tool(args ...string) *exec.Cmd {
	c := exec.Command(os.Args[0], args...)
	c.Env = append(os.Environ(), "COMMAND_UNDER_TEST=1")
	return c
}

func TestTheExitCodeAndBothStreamsReachTheCaller(t *testing.T) {
	out, err := tool("one", "two").Output()
	var exit *exec.ExitError
	if !errors.As(err, &exit) || exit.ExitCode() != 3 || string(out) != "one two" || string(exit.Stderr) != "a log line" {
		t.Fatal(string(out), err)
	}
}

func TestATerminationEndsTheToolByItsOwnHand(t *testing.T) {
	c := tool("wait")
	out, err := c.StdoutPipe()
	if err != nil || c.Start() != nil {
		t.Fatal(err)
	}
	if _, err = io.ReadFull(out, make([]byte, 5)); err != nil {
		t.Fatal(err)
	}
	_ = c.Process.Signal(syscall.SIGTERM)
	var exit *exec.ExitError
	if err = c.Wait(); !errors.As(err, &exit) || exit.ExitCode() != 7 {
		t.Fatal(err)
	}
}
