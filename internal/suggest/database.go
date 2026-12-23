package suggest

import (
	"context"
	"encoding/json"
	"strconv"

	"github.com/jackc/pgx/v5"
)

const fetchRows = 5000

const adminNames = `SELECT place_id, coalesce(name->'name:en', name->'name') FROM placex
WHERE name IS NOT NULL AND rank_address BETWEEN 5 AND 25`

// A place without address lines of its own, such as most POIs, takes its parent
// and the parent's lines. The lines are ordered so that the nearest comes first.
const placeCursor = `DECLARE suggest_places NO SCROLL CURSOR FOR
SELECT p.osm_type::text, p.osm_id, p.class, p.type, hstore_to_json(p.name)::text, p.importance, p.rank_search,
  ST_X(p.centroid), ST_Y(p.centroid), a.ids, a.ranks
FROM placex p
CROSS JOIN LATERAL (
  SELECT array_agg(l.address_place_id ORDER BY l.distance, l.address_place_id) AS ids,
    array_agg(l.cached_rank_address ORDER BY l.distance, l.address_place_id) AS ranks
  FROM (SELECT EXISTS (SELECT 1 FROM place_addressline o WHERE o.place_id = p.place_id AND o.isaddress) AS own) s
  CROSS JOIN LATERAL (
    SELECT address_place_id, cached_rank_address, distance FROM place_addressline
    WHERE isaddress AND place_id = CASE WHEN s.own THEN p.place_id ELSE p.parent_place_id END
    UNION ALL
    SELECT place_id, rank_address, 0 FROM placex WHERE NOT s.own AND place_id = p.parent_place_id
  ) l
) a
WHERE p.name IS NOT NULL AND p.linked_place_id IS NULL AND p.indexed_status = 0 AND p.country_code = 'in' AND p.rank_search <= 30`

// scannedPlace is one row of placeCursor.
type scannedPlace struct {
	osmType     string
	osmID       int64
	class, kind string
	names       string // JSON object
	importance  *float64
	rankSearch  int16
	lon, lat    float64
	lines       []int64 // address place ids, nearest first
	ranks       []int16 // their cached_rank_address
}

// projectPlace turns a scanned row into an index row. admin holds the names of
// the places an address line can point to.
func projectPlace(p scannedPlace, admin map[int64]string) (Row, error) {
	r := Row{OSMID: p.osmID, Category: p.class + ":" + p.kind, Lon: p.lon, Lat: p.lat}
	switch p.osmType {
	case "N":
		r.OSMType = "node"
	case "W":
		r.OSMType = "way"
	case "R":
		r.OSMType = "relation"
	default:
		return Row{}, ErrInvalid
	}
	if json.Unmarshal([]byte(p.names), &r.Names) != nil || len(p.lines) != len(p.ranks) {
		return Row{}, ErrInvalid
	}
	if p.importance != nil {
		r.Importance = *p.importance
	} else {
		// Nominatim's own stand-in when a place has no importance.
		r.Importance = 0.40001 - float64(p.rankSearch)/75
	}
	// locality, city, district standing in for a city, state
	var names [4]string
	var ranks [4]int16
	for i, id := range p.lines {
		rank, name := p.ranks[i], admin[id]
		band := -1
		switch {
		case rank >= 17 && rank <= 25:
			band = 0
		case rank >= 13 && rank <= 16:
			band = 1
		case rank >= 10 && rank <= 12:
			band = 2
		case rank >= 5 && rank <= 9:
			band = 3
		}
		if band >= 0 && name != "" && rank > ranks[band] {
			names[band], ranks[band] = name, rank
		}
	}
	city := names[1]
	if city == "" {
		city = names[2]
	}
	r.Context = []string{names[0], city, names[3]}
	return r, nil
}

// DatabaseRows returns the rows of a restored Nominatim database, read through
// tx, in the form Build takes them.
func DatabaseRows(ctx context.Context, tx pgx.Tx) func(yield func(Row) error) error {
	return func(yield func(Row) error) error {
		admin := map[int64]string{}
		var id int64
		var name *string
		rows, e := tx.Query(ctx, adminNames)
		if e != nil {
			return e
		}
		if _, e = pgx.ForEachRow(rows, []any{&id, &name}, func() error {
			if name != nil {
				admin[id] = *name
			}
			return nil
		}); e != nil {
			return e
		}
		if _, e = tx.Exec(ctx, placeCursor); e != nil {
			return e
		}
		for {
			// FETCH is not cached as a prepared statement.
			rows, e := tx.Query(ctx, "FETCH FORWARD "+strconv.Itoa(fetchRows)+" FROM suggest_places", pgx.QueryExecModeExec)
			if e != nil {
				return e
			}
			var p scannedPlace
			tag, e := pgx.ForEachRow(rows, []any{&p.osmType, &p.osmID, &p.class, &p.kind, &p.names, &p.importance, &p.rankSearch, &p.lon, &p.lat, &p.lines, &p.ranks}, func() error {
				row, e := projectPlace(p, admin)
				if e != nil {
					return e
				}
				return yield(row)
			})
			if e != nil {
				return e
			}
			if tag.RowsAffected() < fetchRows {
				break
			}
		}
		_, e = tx.Exec(ctx, "CLOSE suggest_places")
		return e
	}
}
