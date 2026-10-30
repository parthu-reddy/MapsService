//go:build darwin && cgo

package buildwatch

/*
#cgo LDFLAGS: -framework CoreServices -framework CoreFoundation
*/
import "C"
