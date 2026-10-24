package metadata

import (
	"context"
	"mapsservice.local/maps/internal/access"
	"time"
)

// RecordEditor is implemented by the owning domain; it grants no cross-service
// writes. Templates are a separate, optional capability.
type RecordEditor interface {
	CreateRecord(context.Context, access.Identity, string, Document) (access.Receipt, error)
	ReplaceRecord(context.Context, access.Identity, string, string, int64, Document, string) (access.Receipt, error)
	GetRevision(context.Context, access.Identity, string, int64) (Snapshot, error)
	ListRecords(context.Context, access.Identity, string, string) (Page, error)
	History(context.Context, access.Identity, string, int64, int) (History, error)
	Publish(context.Context, access.Identity, string, string, int64, string) (access.Receipt, error)
	Withdraw(context.Context, access.Identity, string, string, int64, string) (access.Receipt, error)
	PublicRecord(context.Context, string, time.Time) (Snapshot, error)
}
type TemplateEditor interface {
	ListTemplates(context.Context, access.Identity, string) (Page, error)
	ReadTemplate(context.Context, access.Identity, string, int64) (Template, error)
	CreateTemplate(context.Context, access.Identity, string, Template) (access.Receipt, error)
	ReviseTemplate(context.Context, access.Identity, string, string, int64, Template, bool) (access.Receipt, error)
}
type areaEditor struct{ SpatialStore }

func (s areaEditor) CreateRecord(c context.Context, p access.Identity, k string, d Document) (access.Receipt, error) {
	return s.CreateAreaRecord(c, p, k, d)
}
func (s areaEditor) ReplaceRecord(c context.Context, p access.Identity, id, k string, r int64, d Document, reason string) (access.Receipt, error) {
	return s.ReplaceAreaRecord(c, p, id, k, r, d, reason)
}
func (s areaEditor) ListRecords(c context.Context, p access.Identity, id, after string) (Page, error) {
	return s.ListArea(c, p, id, after)
}
