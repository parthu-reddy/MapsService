//go:build !darwin || !cgo

package buildwatch

import (
	"context"
	"errors"
)

func observe(context.Context, string, func(string)) error {
	return errors.New("native build watcher requires macOS with cgo")
}
