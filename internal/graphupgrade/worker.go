package graphupgrade

import (
	"context"
	"encoding/json"
	"regexp"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/catalogue"
	"mapsservice.local/maps/internal/platform/digest"
)

// RebindingPlan connects a catalogue job to the owning actual graph queue.
// It creates/runs the review queue; explicit road decisions and catalogue/source
// admission remain separate. No catalogue field chooses a graph or subject.
type RebindingPlan struct {
	Upgrade      Store
	Actor        access.Identity
	Plan         Plan
	BundleSHA256 string
	QueueID      string
}

func (p RebindingPlan) SHA256() (string, error) {
	if validate(p.Plan) != nil || p.Upgrade.Target == nil || !regexp.MustCompile(`^[a-f0-9]{64}$`).MatchString(p.BundleSHA256) {
		return "", ErrInput
	}
	if p.QueueID != "" && !uuid.MatchString(p.QueueID) {
		return "", ErrInput
	}
	raw, _ := json.Marshal([]any{"catalogue-rebinding-plan-v1", p.BundleSHA256, p.QueueID, p.Plan, p.Upgrade.Target.Hash(), p.Upgrade.SourceProfile, p.Upgrade.TargetProfile})
	return digest.Hex(raw), nil
}

func (p RebindingPlan) Execute(ctx context.Context, job catalogue.Job, view catalogue.Preview) (catalogue.WorkOutput, error) {
	plan, e := p.SHA256()
	if e != nil {
		return catalogue.WorkOutput{}, e
	}
	if job.Kind != "rebinding" || view.SHA256 != p.BundleSHA256 {
		return catalogue.WorkOutput{}, catalogue.ErrGate
	}
	key := "catalogue-" + job.ID
	queue := p.QueueID
	if queue == "" {
		r, e := p.Upgrade.Enqueue(ctx, p.Actor, key, p.Plan)
		if e != nil {
			return catalogue.WorkOutput{}, e
		}
		queue = r.ResourceID
	}
	j, e := p.Upgrade.Read(ctx, p.Actor, queue)
	if e != nil {
		return catalogue.WorkOutput{}, e
	}
	if j.State == "queued" {
		if _, e = p.Upgrade.Step(ctx, p.Actor, j.ID, key+"-start", j.Revision, j.Generation, "start"); e != nil {
			return catalogue.WorkOutput{}, e
		}
		j, e = p.Upgrade.Read(ctx, p.Actor, j.ID)
		if e != nil {
			return catalogue.WorkOutput{}, e
		}
	}
	if j.State != "running" && j.State != "complete" {
		return catalogue.WorkOutput{}, ErrState
	}
	if j.Source != p.Plan.Source || j.Target != p.Plan.Target || j.Catalog != p.Upgrade.Target.Hash() {
		return catalogue.WorkOutput{}, ErrState
	}
	if len(j.Items) != len(p.Plan.Items) {
		return catalogue.WorkOutput{}, ErrState
	}
	refs := map[string]int64{}
	for _, ref := range p.Plan.Items {
		refs[ref.ID] = ref.Revision
	}
	for _, item := range j.Items {
		if refs[item.ID] != item.SourceRevision {
			return catalogue.WorkOutput{}, ErrState
		}
	}
	proof := catalogueQueueProof(j)
	raw, _ := json.Marshal([]any{"catalogue-rebinding-output-v1", plan, job.ID, job.Generation, j.ID, proof})
	return catalogue.WorkOutput{PlanSHA256: plan, EvidenceSHA256: digest.Hex(raw), Reviews: []catalogue.ReviewRef{{ID: j.ID, ProofSHA256: proof}}}, nil
}

// Keep the review identity identical before/after explicit queue decisions.
// Decision state and revision are independently pinned by WithReviewed.
func catalogueQueueProof(j Job) string {
	type sourcePin struct {
		ID, Kind, SHA256 string
		Revision         int64
	}
	pins := []sourcePin{}
	for _, item := range j.Items {
		pins = append(pins, sourcePin{item.ID, item.Kind, item.SourceSHA256, item.SourceRevision})
	}
	raw, _ := json.Marshal([]any{"graph-upgrade-proof-v1", j.ID, j.Source, j.Target, j.Catalog, pins})
	return digest.Hex(raw)
}
