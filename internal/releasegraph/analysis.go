package releasegraph

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"

	"mapsservice.local/maps/internal/releasepool"
)

// Only the owning analysis handler can supply capabilities. Verify its immutable
// context before exposing successful bytes through this graph's public pin.
func (a *Adapter) checkAnalysis(ctx context.Context) error {
	if a.analysis == nil || a.closed.Load() || ctx.Err() != nil {
		return releasepool.ErrUnavailable
	}
	req := httptest.NewRequest(http.MethodGet, "http://release.invalid/api/v1/routes/analyses/capabilities", nil).WithContext(ctx)
	out := &buffer{header: make(http.Header), limit: 64 << 10}
	a.analysis.ServeHTTP(out, req)
	var caps struct {
		Graph      string `json:"graph_release"`
		Gate       string `json:"profile_gate"`
		Coverage   string `json:"coverage_snapshot"`
		Scope      string `json:"scope"`
		Production bool   `json:"production_admitted"`
		Features   map[string]struct {
			Available bool   `json:"available"`
			Reason    string `json:"reason"`
		} `json:"features"`
		Controls *struct {
			Catalogue string `json:"catalog_sha256"`
			Compiler  string `json:"compiler_sha256"`
		} `json:"typed_controls"`
	}
	if out.status != http.StatusOK || out.overflow || json.Unmarshal(out.body.Bytes(), &caps) != nil || caps.Graph != a.context.GraphRelease || caps.Gate != a.context.ProfileGate || caps.Coverage != a.context.CoverageSnapshot || caps.Scope != "inactive_owned_synthetic_analyses" || caps.Production || a.closed.Load() || ctx.Err() != nil {
		return releasepool.ErrUnavailable
	}
	if a.context.ControlCatalogue != "" {
		if caps.Controls == nil || caps.Controls.Catalogue != a.context.ControlCatalogue || caps.Controls.Compiler != a.context.ControlCompiler {
			return releasepool.ErrUnavailable
		}
	} else if caps.Controls != nil {
		return releasepool.ErrUnavailable
	}
	for _, name := range []string{"matrix", "isochrones", "match", "optimise"} {
		if !caps.Features[name].Available {
			if a.context.ControlCatalogue != "" && (name == "isochrones" || name == "match") && caps.Features[name].Reason == "CONTROL_POLICY_UNSUPPORTED" {
				continue
			}
			return releasepool.ErrUnavailable
		}
	}
	return nil
}
