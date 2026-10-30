package nativelease

import (
	"fmt"
	"io"
	"os"
	"path/filepath"
	"runtime"
	"strconv"
	"strings"
)

// Done closes only after the exact foreground child has been reaped and the
// parent's leases closed. Exit success and native readiness are separate.
func (p *Process) Done() <-chan struct{} { return p.done }

// OwnsTCPPort checks Linux procfs socket inodes against this exact live child's
// descriptors. Reachability alone cannot identify a process. This deliberately
// makes no cross-VM/container or daemon/descendant ownership claim.
func (p *Process) OwnsTCPPort(port uint16) error {
	if runtime.GOOS != "linux" || port == 0 {
		return ErrIntegrity
	}
	select {
	case <-p.done:
		return ErrExit
	default:
	}
	inodes := map[string]bool{}
	for _, name := range []string{"/proc/net/tcp", "/proc/net/tcp6"} {
		f, err := os.Open(name)
		if err != nil {
			return ErrIntegrity
		}
		raw, err := io.ReadAll(io.LimitReader(f, (4<<20)+1))
		_ = f.Close()
		if err != nil || len(raw) > 4<<20 {
			return ErrIntegrity
		}
		for _, line := range strings.Split(string(raw), "\n") {
			f := strings.Fields(line)
			if len(f) > 9 && f[3] == "0A" && strings.HasSuffix(f[1], fmt.Sprintf(":%04X", port)) {
				inodes["socket:["+f[9]+"]"] = true
			}
		}
	}
	fdRoot := "/proc/" + strconv.Itoa(p.cmd.Process.Pid) + "/fd"
	entries, err := os.ReadDir(fdRoot)
	if err != nil || len(entries) > 4096 {
		return ErrIntegrity
	}
	for _, entry := range entries {
		target, err := os.Readlink(filepath.Join(fdRoot, entry.Name()))
		if err == nil && inodes[target] {
			select {
			case <-p.done:
				return ErrExit
			default:
				return nil
			}
		}
	}
	return ErrBusy
}
