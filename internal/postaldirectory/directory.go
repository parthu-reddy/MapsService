// Package postaldirectory exposes the selected acquired office directory for
// local development. Directory membership never invents a polygon or admission.
package postaldirectory

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"os"
	"path/filepath"
	"regexp"

	"mapsservice.local/maps/internal/ingestion"
)

var ErrUnavailable = errors.New("POSTAL_DIRECTORY_UNAVAILABLE")
var digest = regexp.MustCompile(`^[a-f0-9]{64}$`)

type Config struct {
	Path string `json:"path"`
	SHA  string `json:"sha256"`
}
type Directory struct {
	Config                   Config
	info                     os.FileInfo
	offices                  map[string][]json.RawMessage
	Rows, InvalidCoordinates int
}

func Valid(c Config) bool {
	return filepath.IsAbs(c.Path) && filepath.Clean(c.Path) == c.Path && digest.MatchString(c.SHA)
}
func (d *Directory) Check(ctx context.Context) error {
	if ctx.Err() != nil {
		return ctx.Err()
	}
	if d == nil {
		return ErrUnavailable
	}
	now, e := os.Lstat(d.Config.Path)
	if e != nil || !now.Mode().IsRegular() || !os.SameFile(now, d.info) || now.Size() != d.info.Size() || !now.ModTime().Equal(d.info.ModTime()) {
		return ErrUnavailable
	}
	return nil
}
func Open(ctx context.Context, c Config) (*Directory, error) {
	if !Valid(c) {
		return nil, ErrUnavailable
	}
	resolved, e := filepath.EvalSymlinks(c.Path)
	if e != nil || resolved != c.Path {
		return nil, ErrUnavailable
	}
	f, e := os.Open(c.Path)
	if e != nil {
		return nil, ErrUnavailable
	}
	defer f.Close()
	info, e := f.Stat()
	if e != nil || !info.Mode().IsRegular() || info.Size() < 1 || info.Size() > 32<<20 {
		return nil, ErrUnavailable
	}
	h := sha256.New()
	if _, e = io.Copy(h, f); e != nil || hex.EncodeToString(h.Sum(nil)) != c.SHA {
		return nil, ErrUnavailable
	}
	if _, e = f.Seek(0, io.SeekStart); e != nil {
		return nil, ErrUnavailable
	}
	d := &Directory{Config: c, info: info, offices: map[string][]json.RawMessage{}}
	d.Rows, e = ingestion.VisitPostalDirectory(ctx, f, func(n int, row []string) error {
		o, err := ingestion.PostalOfficeFromRow(n, row)
		if err != nil {
			var issue *ingestion.Issue
			if !errors.As(err, &issue) || issue.Code != "INVALID_COORDINATE" {
				return ErrUnavailable
			}
			copyRow := append([]string{}, row...)
			copyRow[9], copyRow[10] = "NA", "NA"
			o, err = ingestion.PostalOfficeFromRow(n, copyRow)
			if err != nil {
				return ErrUnavailable
			}
			d.InvalidCoordinates++
		}
		if len(d.offices[o.PostalCode]) >= 256 {
			return ErrUnavailable
		}
		raw, err := json.Marshal(o)
		if err != nil {
			return ErrUnavailable
		}
		d.offices[o.PostalCode] = append(d.offices[o.PostalCode], raw)
		return nil
	})
	if e != nil || d.Rows < 1 || d.Check(ctx) != nil {
		return nil, ErrUnavailable
	}
	if _, e = f.Seek(0, io.SeekStart); e != nil {
		return nil, ErrUnavailable
	}
	h.Reset()
	if _, e = io.Copy(h, f); e != nil || hex.EncodeToString(h.Sum(nil)) != c.SHA || d.Check(ctx) != nil {
		return nil, ErrUnavailable
	}
	return d, nil
}
func (d *Directory) Offices(ctx context.Context, code string) ([]json.RawMessage, error) {
	if e := d.Check(ctx); e != nil {
		return nil, e
	}
	rows := d.offices[code]
	out := make([]json.RawMessage, len(rows))
	for i, row := range rows {
		out[i] = append(json.RawMessage{}, row...)
	}
	return out, nil
}
func (d *Directory) Codes() int { return len(d.offices) }
