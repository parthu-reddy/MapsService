package spatial

import (
	"mapsservice.local/maps/internal/postal"
	"net/http"
)

func Handler() http.Handler                              { return HandlerWithPostal(nil) }
func HandlerWithPostal(store *postal.Store) http.Handler { return postal.Handler(store) }
