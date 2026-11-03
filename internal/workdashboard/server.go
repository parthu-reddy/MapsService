package workdashboard

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"log/slog"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"sync"
	"time"
)

type Server struct {
	Root, Web string
	Freshness http.Handler
	mu        sync.Mutex
	snapshot  *Snapshot
	stamp     string
}

func (s *Server) current() (*Snapshot, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	// Stat only the small declared source set. No repository walk or artifact scan.
	files := []string{"docs/implementation-plan/PLAN-TRACKER.json", "execution/STATE.json", "execution/CHECKPOINT.json", "docs/implementation-plan/SCENARIO-COVERAGE.json", "docs/implementation-plan/SCENARIOS-FOUNDATION.json", "docs/implementation-plan/SCENARIOS-DOMAINS.json", "docs/implementation-plan/SCENARIOS-CROSSCUTTING.json"}
	if s.snapshot != nil {
		files = files[:0]
		for name := range s.snapshot.Inputs {
			files = append(files, name)
		}
		sort.Strings(files)
	}
	var stamp strings.Builder
	for _, name := range files {
		info, err := os.Stat(filepath.Join(s.Root, name))
		if err != nil {
			return nil, err
		}
		fmt.Fprintf(&stamp, "%s:%d:%d;", name, info.Size(), info.ModTime().UnixNano())
	}
	if s.snapshot != nil && s.stamp == stamp.String() {
		return s.snapshot, nil
	}
	data, err := Load(s.Root)
	if err != nil {
		return nil, err
	}
	s.snapshot, s.stamp = data, stamp.String()
	return data, nil
}

func correlation() string { var b [12]byte; _, _ = rand.Read(b[:]); return hex.EncodeToString(b[:]) }

func (s *Server) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	started := time.Now()
	id := correlation()
	w.Header().Set("X-Request-ID", id)
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	w.Header().Set("Referrer-Policy", "no-referrer")
	w.Header().Set("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'self'")
	host, _, err := net.SplitHostPort(r.Host)
	if err != nil {
		host = r.Host
	}
	if host != "127.0.0.1" && host != "localhost" && host != "[::1]" {
		http.Error(w, "Loopback host required", http.StatusForbidden)
		return
	}
	if r.Method != "GET" && r.Method != "HEAD" {
		w.Header().Set("Allow", "GET, HEAD")
		http.Error(w, "Read-only dashboard", 405)
		return
	}
	fail := func(stage string) {
		slog.Error("dashboard_failed", "operation", "work_dashboard", "stage", stage, "request_id", id, "elapsed_seconds", time.Since(started).Seconds(), "error_kind", "source_unavailable")
		http.Error(w, "Dashboard source unavailable. See correlated local log.", 503)
	}
	if (r.URL.Path == "/freshness" || r.URL.Path == "/api/freshness") && s.Freshness != nil {
		s.Freshness.ServeHTTP(w, r)
		return
	}
	switch r.URL.Path {
	case "/favicon.ico":
		w.WriteHeader(http.StatusNoContent)
	case "/api/snapshot":
		data, e := s.current()
		if e != nil {
			fail("snapshot")
			return
		}
		w.Header().Set("Content-Type", "application/json")
		_ = json.NewEncoder(w).Encode(data)
	case "/api/activity":
		w.Header().Set("Content-Type", "application/json")
		_ = json.NewEncoder(w).Encode(s.Activity(r.Context()))
	case "/source":
		data, e := s.current()
		if e != nil {
			fail("source_index")
			return
		}
		name := r.URL.Query().Get("path")
		if !sourceAllowed(data, name) {
			http.NotFound(w, r)
			return
		}
		p, e := SafePath(s.Root, name)
		if e != nil {
			http.NotFound(w, r)
			return
		}
		info, e := os.Stat(p)
		if e != nil || !info.Mode().IsRegular() || info.Size() > 16<<20 {
			http.NotFound(w, r)
			return
		}
		w.Header().Set("Content-Type", "text/plain; charset=utf-8")
		http.ServeFile(w, r, p)
	case "/healthz":
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"status":"ready","service":"maps-work-dashboard"}`))
	default:
		name := strings.TrimPrefix(r.URL.Path, "/")
		if name == "" {
			name = "index.html"
		}
		if name != "index.html" && name != "main.js" && name != "style.css" {
			http.NotFound(w, r)
			return
		}
		p, e := SafePath(s.Web, name)
		if e != nil {
			http.NotFound(w, r)
			return
		}
		http.ServeFile(w, r, p)
	}
}

func sourceAllowed(s *Snapshot, name string) bool {
	if name == "" || (!strings.HasSuffix(name, ".md") && !strings.HasSuffix(name, ".json")) {
		return false
	}
	if (name == engineeringReviewFile || name == sourceDeviceFile) && s.Inputs[name] != "" {
		return true
	}
	if name == "docs/development/PHONE-TESTING.md" && len(s.SourceDevice) > 0 {
		return true
	}
	if contains(evidencePaths(s.SourceDevice), name) {
		return true
	}
	for _, w := range s.Work {
		if name == w.Plan || contains(w.EvidencePaths, name) {
			return true
		}
	}
	for _, u := range s.Units {
		directory := str(u["directory"])
		for _, file := range []string{"plan.md", "checklist.md", "validation.md", "implementation.md", "HumanResponsibility/human-responsibility.md", "HumanResponsibility/checklist.md"} {
			if name == directory+"/"+file {
				return true
			}
		}
	}
	for _, h := range s.Human {
		if name == str(h["path"]) || name == str(h["checklist_path"]) {
			return true
		}
	}
	for _, sc := range s.Scenarios {
		if name == str(sc["recorded_evidence"]) {
			return true
		}
	}
	for _, latest := range s.Latest {
		if contains(evidencePaths(latest), name) {
			return true
		}
	}
	for _, gate := range s.Gates {
		if contains(evidencePaths(gate), name) {
			return true
		}
	}
	return false
}

type Process struct {
	PID     int    `json:"pid"`
	Parent  int    `json:"parent_pid"`
	CPU     string `json:"cpu_percent"`
	RSS     string `json:"rss_kib"`
	Elapsed string `json:"elapsed"`
	Started string `json:"started"`
	Name    string `json:"name"`
}

// parseProcesses deliberately uses comm, never process arguments or environment.
func parseProcesses(raw string) map[int]Process {
	out := map[int]Process{}
	for _, line := range strings.Split(raw, "\n") {
		f := strings.Fields(line)
		if len(f) < 11 {
			continue
		}
		pid, e := strconv.Atoi(f[0])
		if e != nil {
			continue
		}
		parent, _ := strconv.Atoi(f[1])
		out[pid] = Process{pid, parent, f[2], f[3], f[4], strings.Join(f[5:10], " "), filepath.Base(strings.Join(f[10:], " "))}
	}
	return out
}

func (s *Server) Activity(parent context.Context) Object {
	ctx, cancel := context.WithTimeout(parent, 4*time.Second)
	defer cancel()
	result := Object{"observed_at": time.Now().UTC().Format(time.RFC3339), "sessions": []Object{}, "jobs": []Object{}, "processes": []Process{}, "session_source": "Codex app snapshot; refresh through an agent export. This is not a live app connection.", "process_status": "unavailable"}
	var sessions Object
	if read(s.Root, ".tools/work-dashboard/sessions.json", &sessions, map[string]string{}) == nil {
		result["sessions"] = sessions["sessions"]
		result["sessions_observed_at"] = sessions["observed_at"]
		result["session_coverage"] = sessions["coverage"]
	}
	raw, err := exec.CommandContext(ctx, "ps", "-axo", "pid=,ppid=,%cpu=,rss=,etime=,lstart=,comm=").Output()
	processes := parseProcesses(string(raw))
	if err == nil {
		result["process_status"] = "observed"
	}
	jobs := []Object{}
	known := map[int]bool{}
	entries, _ := os.ReadDir(filepath.Join(s.Root, ".tools/work-dashboard/jobs"))
	for _, entry := range entries {
		if len(jobs) >= 200 {
			break
		}
		if entry.IsDir() || !strings.HasSuffix(entry.Name(), ".json") {
			continue
		}
		var job Object
		if read(s.Root, ".tools/work-dashboard/jobs/"+entry.Name(), &job, map[string]string{}) != nil {
			continue
		}
		pid, _ := job["pid"].(float64)
		p, live := processes[int(pid)]
		beat, beatError := time.Parse(time.RFC3339Nano, str(job["heartbeat_at"]))
		fresh := beatError == nil && time.Since(beat) >= -time.Second && time.Since(beat) < 15*time.Second && str(job["instance"]) != ""
		if fresh && str(job["state"]) == "running" {
			job["observed_state"] = "running_reported_by_supervisor"
			if live {
				job["process"] = p
				known[p.PID] = true
			}
			job["ownership"] = "explicit session registration and fresh instance heartbeat"
		} else if str(job["state"]) == "running" {
			job["observed_state"] = "stale_heartbeat"
		} else {
			job["observed_state"] = job["state"]
		}
		jobs = append(jobs, job)
	}
	result["jobs"] = jobs
	if err != nil {
		return result
	}
	// cwd is read once for the local process set. Only checkout-owned cwd rows
	// are projected; other projects and all command arguments stay excluded.
	if raw, err := exec.CommandContext(ctx, "lsof", "-n", "-a", "-d", "cwd", "-Fpn").Output(); err == nil {
		pid := 0
		owned := map[int]bool{}
		for _, line := range strings.Split(string(raw), "\n") {
			if strings.HasPrefix(line, "p") {
				pid, _ = strconv.Atoi(line[1:])
			}
			if strings.HasPrefix(line, "n") {
				cwd := strings.TrimPrefix(line, "n")
				if cwd == s.Root || strings.HasPrefix(cwd, s.Root+string(filepath.Separator)) {
					owned[pid] = true
				}
			}
		}
		observed := []Process{}
		for pid := range owned {
			if p, ok := processes[pid]; ok && !known[pid] {
				observed = append(observed, p)
			}
		}
		sortProcesses(observed)
		result["processes"] = observed
	} else {
		result["process_status"] = "partial_cwd_unavailable"
	}
	return result
}

func sortProcesses(p []Process) { // stable small insertion sort avoids mutable shared state.
	for i := 1; i < len(p); i++ {
		for j := i; j > 0 && p[j].PID < p[j-1].PID; j-- {
			p[j], p[j-1] = p[j-1], p[j]
		}
	}
}
