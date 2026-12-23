package savedplaces

import (
	"context"
	"errors"

	"mapsservice.local/maps/internal/access"
)

var errPending = errors.New("saved places store: not implemented (P7.2)")

// Store is the spatial ledger's Repository.
type Store struct{ authority access.Store }

func NewStore(authority access.Store) Store { return Store{authority} }

func (s Store) Create(context.Context, access.Identity, string, Input) (access.Receipt, error) {
	return access.Receipt{}, errPending
}
func (s Store) Replace(context.Context, access.Identity, string, string, int64, Input) (access.Receipt, error) {
	return access.Receipt{}, errPending
}
func (s Store) Archive(context.Context, access.Identity, string, string, int64) (access.Receipt, error) {
	return access.Receipt{}, errPending
}
func (s Store) Restore(context.Context, access.Identity, string, string, int64) (access.Receipt, error) {
	return access.Receipt{}, errPending
}
func (s Store) Read(context.Context, access.Identity, string) (Place, string, error) {
	return Place{}, "", errPending
}
func (s Store) List(context.Context, access.Identity, string, int) (Page, string, error) {
	return Page{}, "", errPending
}
