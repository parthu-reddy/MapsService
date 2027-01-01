package businessplaces

import (
	"context"
	"encoding/json"
	"time"

	"github.com/jackc/pgx/v5"
)

// State says how far the copy is.
type State struct {
	Number   int64     // the last change that is in it
	Revision int64     // another one after every change of the copy itself
	Heard    time.Time // when it was last known to be right
	Whole    time.Time // when it was last compared with the whole list
	Refused  *time.Time
}

// Store is the copy that all edges share.
type Store interface {
	// Claim lets one edge ask the platform: false when another one asked less than wait ago.
	Claim(ctx context.Context, now time.Time, wait time.Duration) (State, bool, error)
	State(ctx context.Context) (State, error)
	// All reads the places and the state of one moment.
	All(ctx context.Context) ([]Place, State, error)
	// Change puts one page of changes in, unless the copy has moved on from that number meanwhile.
	Change(ctx context.Context, from int64, put []Place, gone []string, upTo int64, now time.Time) error
	// Replace puts a whole list in place of the copy when fits agrees with the number of places that are there now.
	Replace(ctx context.Context, places []Place, upTo int64, now time.Time, fits func(old int) bool) (bool, error)
}

// Postgres keeps the copy in spatial.business_places.
type Postgres struct {
	DB interface {
		Begin(context.Context) (pgx.Tx, error)
	}
}

const stateColumns = `last_number,revision,heard_at,whole_at,refused_at`

func scanState(row pgx.Row) (s State, err error) {
	err = row.Scan(&s.Number, &s.Revision, &s.Heard, &s.Whole, &s.Refused)
	return s, err
}

func (p Postgres) in(ctx context.Context, work func(pgx.Tx) error) error {
	tx, err := p.DB.Begin(ctx)
	if err != nil {
		return err
	}
	defer func() {
		cleanup, cancel := context.WithTimeout(context.Background(), 2*time.Second)
		defer cancel()
		_ = tx.Rollback(cleanup)
	}()
	// Above the pool's 750 ms: the nightly list is one transaction.
	if _, err = tx.Exec(ctx, `SET LOCAL statement_timeout='5s'`); err != nil {
		return err
	}
	if err = work(tx); err != nil {
		return err
	}
	return tx.Commit(ctx)
}

func (p Postgres) Claim(ctx context.Context, now time.Time, wait time.Duration) (state State, mine bool, err error) {
	err = p.in(ctx, func(tx pgx.Tx) error {
		tag, e := tx.Exec(ctx, `UPDATE spatial.business_places_state SET asked_at=$1 WHERE asked_at<=$2 OR asked_at>$1`, now, now.Add(-wait))
		if e != nil {
			return e
		}
		mine = tag.RowsAffected() == 1
		state, e = scanState(tx.QueryRow(ctx, `SELECT `+stateColumns+` FROM spatial.business_places_state`))
		return e
	})
	return state, mine, err
}

func (p Postgres) State(ctx context.Context) (state State, err error) {
	err = p.in(ctx, func(tx pgx.Tx) error {
		state, err = scanState(tx.QueryRow(ctx, `SELECT `+stateColumns+` FROM spatial.business_places_state`))
		return err
	})
	return state, err
}

func (p Postgres) All(ctx context.Context) (places []Place, state State, err error) {
	err = p.in(ctx, func(tx pgx.Tx) error {
		if _, e := tx.Exec(ctx, `SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY`); e != nil {
			return e
		}
		var e error
		if state, e = scanState(tx.QueryRow(ctx, `SELECT `+stateColumns+` FROM spatial.business_places_state`)); e != nil {
			return e
		}
		rows, e := tx.Query(ctx, `SELECT place_id::text,kind,name,categories,lon,lat,time_zone,hours,coalesce(open_place_id,'') FROM spatial.business_places ORDER BY place_id`)
		if e != nil {
			return e
		}
		places, e = pgx.CollectRows(rows, func(row pgx.CollectableRow) (one Place, e error) {
			var hours []byte
			if e = row.Scan(&one.ID, &one.Kind, &one.Name, &one.Categories, &one.Point[0], &one.Point[1], &one.TimeZone, &hours, &one.OpenPlaceID); e == nil {
				e = json.Unmarshal(hours, &one.Hours)
			}
			return one, e
		})
		return e
	})
	return places, state, err
}

const batch = 500

func write(ctx context.Context, tx pgx.Tx, places []Place) error {
	for len(places) > 0 {
		part := places[:min(batch, len(places))]
		places = places[len(part):]
		work := &pgx.Batch{}
		for _, one := range part {
			work.Queue(`INSERT INTO spatial.business_places(place_id,kind,name,categories,lon,lat,time_zone,hours,open_place_id) VALUES($1,$2,$3,$4,$5,$6,$7,$8,nullif($9,''))
				ON CONFLICT(place_id) DO UPDATE SET kind=excluded.kind,name=excluded.name,categories=excluded.categories,lon=excluded.lon,lat=excluded.lat,time_zone=excluded.time_zone,hours=excluded.hours,open_place_id=excluded.open_place_id`,
				one.ID, one.Kind, one.Name, one.Categories, one.Point[0], one.Point[1], one.TimeZone, one.hoursJSON(), one.OpenPlaceID)
		}
		if err := tx.SendBatch(ctx, work).Close(); err != nil {
			return err
		}
	}
	return nil
}

// Change takes the changes after a number. While a whole list is refused the copy may hold places that are long gone, and
// changes to the others do not make it younger: after a day it is hidden, and then the list is taken.
func (p Postgres) Change(ctx context.Context, from int64, put []Place, gone []string, upTo int64, now time.Time) error {
	return p.in(ctx, func(tx pgx.Tx) error {
		tag, err := tx.Exec(ctx, `UPDATE spatial.business_places_state SET last_number=$2,heard_at=CASE WHEN refused_at IS NULL THEN $3 ELSE heard_at END,revision=revision+$4 WHERE last_number=$1`, from, upTo, now, min(1, len(put)+len(gone)))
		if err != nil || tag.RowsAffected() == 0 {
			return err
		}
		if _, err = tx.Exec(ctx, `DELETE FROM spatial.business_places WHERE place_id=ANY($1::uuid[])`, gone); err != nil {
			return err
		}
		return write(ctx, tx, put)
	})
}

func (p Postgres) Replace(ctx context.Context, places []Place, upTo int64, now time.Time, fits func(int) bool) (taken bool, err error) {
	err = p.in(ctx, func(tx pgx.Tx) error {
		if _, e := scanState(tx.QueryRow(ctx, `SELECT `+stateColumns+` FROM spatial.business_places_state FOR UPDATE`)); e != nil {
			return e
		}
		var old int
		if e := tx.QueryRow(ctx, `SELECT count(*) FROM spatial.business_places`).Scan(&old); e != nil {
			return e
		}
		if taken = fits(old); !taken {
			_, e := tx.Exec(ctx, `UPDATE spatial.business_places_state SET refused_at=$1`, now)
			return e
		}
		if _, e := tx.Exec(ctx, `DELETE FROM spatial.business_places`); e != nil {
			return e
		}
		if e := write(ctx, tx, places); e != nil {
			return e
		}
		_, e := tx.Exec(ctx, `UPDATE spatial.business_places_state SET last_number=$1,heard_at=$2,whole_at=$2,refused_at=NULL,revision=revision+1`, upTo, now)
		return e
	})
	return taken, err
}
