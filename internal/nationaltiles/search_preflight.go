package nationaltiles

import (
	"context"
	"io"
	"mapsservice.local/maps/internal/platform/digest"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"time"
)

// SearchPreflight measures a proposed inactive import without starting Docker,
// creating an attempt, granting source use, or substituting for RunSearch checks.
type SearchPreflight struct {
	Status            string   `json:"status"`
	PolicySHA         string   `json:"policy_sha256"`
	SourceSHA         string   `json:"source_sha256"`
	RecipeSHA         string   `json:"recipe_sha256"`
	SourceBytes       int64    `json:"source_bytes"`
	HostFreeBytes     int64    `json:"host_free_bytes"`
	RequiredFreeBytes int64    `json:"required_free_bytes"`
	ShortfallBytes    int64    `json:"shortfall_bytes"`
	EngineMemoryBytes int64    `json:"engine_memory_bytes"`
	MemoryBytes       int64    `json:"memory_bytes"`
	CPUs              int      `json:"cpus"`
	DiskBytes         int64    `json:"disk_bytes"`
	ReserveBytes      int64    `json:"minimum_host_free_bytes"`
	TimeoutSeconds    int      `json:"timeout_seconds"`
	Blockers          []string `json:"blockers"`
	ApprovalRequired  bool     `json:"operator_approval_required"`
	Activated         bool     `json:"activated"`
	Production        bool     `json:"production_admitted"`
}

func searchPreflightInputs(ctx context.Context, c Config) (SearchPolicy, error) {
	p, e := DecodeSearchPolicy(c.Policy)
	if e != nil || c.PolicySHA != digest.Hex(c.Policy) {
		return p, ErrPolicy
	}
	profile, e := openFile(c.Profile, false)
	if e != nil {
		return p, e
	}
	defer profile.Close()
	info, e := profile.Stat()
	if e != nil || info.Size() > Limit {
		return p, ErrPolicy
	}
	raw, e := io.ReadAll(io.LimitReader(profile, Limit+1))
	if e != nil || len(raw) > Limit {
		return p, ErrPolicy
	}
	if _, e = DecodeSearchRecipe(raw, p); e != nil {
		return p, e
	}
	if e = verify(ctx, profile, info.Size(), p.RecipeSHA); e != nil {
		return p, e
	}
	if e = mountedIdentity(c.Profile, profile); e != nil {
		return p, e
	}
	source, e := openFile(c.Source, false)
	if e != nil {
		return p, e
	}
	defer source.Close()
	if e = verify(ctx, source, p.SourceBytes, p.SourceSHA); e != nil {
		return p, e
	}
	if e = mountedIdentity(c.Source, source); e != nil {
		return p, e
	}
	if !filepath.IsAbs(c.Output) || filepath.Clean(c.Output) != c.Output || strings.ContainsAny(c.Output+c.Source+c.Profile, ",\n\r") || filepath.Dir(c.Output) == filepath.Dir(c.Source) || filepath.Dir(c.Output) == filepath.Dir(c.Profile) {
		return p, fault("UNSAFE_OUTPUT")
	}
	if _, e = os.Lstat(c.Output); !os.IsNotExist(e) {
		return p, fault("OUTPUT_ALREADY_EXISTS")
	}
	return p, nil
}

func PreflightSearch(parent context.Context, c Config) (SearchPreflight, error) {
	ctx, cancel := context.WithTimeout(parent, 30*time.Second)
	defer cancel()
	p, e := searchPreflightInputs(ctx, c)
	if e != nil {
		return SearchPreflight{}, e
	}
	r := SearchPreflight{Status: "measured_pending_operator_review", PolicySHA: c.PolicySHA, SourceSHA: p.SourceSHA, RecipeSHA: p.RecipeSHA, SourceBytes: p.SourceBytes, MemoryBytes: p.MemoryBytes, CPUs: p.CPUs, DiskBytes: p.DiskBytes, ReserveBytes: p.ReserveBytes, RequiredFreeBytes: p.DiskBytes + p.ReserveBytes, TimeoutSeconds: p.TimeoutSeconds, ApprovalRequired: true, Blockers: []string{}}
	parentDir, e := openFile(filepath.Dir(c.Output), true)
	if e != nil {
		return r, e
	}
	defer parentDir.Close()
	if r.HostFreeBytes, e = available(parentDir); e != nil {
		return r, e
	}
	if r.HostFreeBytes < r.RequiredFreeBytes {
		r.ShortfallBytes = r.RequiredFreeBytes - r.HostFreeBytes
		r.Blockers = append(r.Blockers, "INSUFFICIENT_HOST_CAPACITY")
	}
	if os.Getegid() != 20 {
		r.Blockers = append(r.Blockers, "LOCAL_OUTPUT_GROUP_UNSUPPORTED")
	}
	endpoint, e := inspect(ctx, "context", "inspect", "--format", "{{.Endpoints.docker.Host}}")
	if e != nil || !strings.HasPrefix(strings.TrimSpace(string(endpoint)), "unix://") || os.Getenv("DOCKER_HOST") != "" || os.Getenv("DOCKER_CONTEXT") != "" {
		return r, fault("LOCAL_DOCKER_REQUIRED")
	}
	memory, e := inspect(ctx, "info", "--format", "{{.MemTotal}}")
	r.EngineMemoryBytes, _ = strconv.ParseInt(strings.TrimSpace(string(memory)), 10, 64)
	if e != nil || r.EngineMemoryBytes < p.MemoryBytes+(1<<30) {
		r.Blockers = append(r.Blockers, "INSUFFICIENT_ENGINE_MEMORY")
	}
	if _, e = inspect(ctx, "image", "inspect", "--format", "{{.Id}}", p.Image); e != nil {
		r.Blockers = append(r.Blockers, "PINNED_IMAGE_UNAVAILABLE")
	}
	jobs, e := inspect(ctx, "ps", "--filter", "label=mapsservice.national.job", "--format", "{{.Names}}")
	if e != nil {
		return r, fault("NATIVE_INSPECTION_UNAVAILABLE")
	}
	if len(strings.TrimSpace(string(jobs))) != 0 {
		r.Blockers = append(r.Blockers, "ACTIVE_COUNTRY_BUILDER")
	}
	if len(r.Blockers) != 0 {
		r.Status = "resource_blocked_pending_operator_review"
	}
	return r, nil
}
