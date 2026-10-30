//go:build darwin && cgo

package buildwatch

/*
#include <stdlib.h>
int maps_watch_builds(const char *root);
void maps_stop_build_watch(void);
*/
import "C"
import (
	"context"
	"errors"
	"sync"
	"unsafe"
)

var callbackMu sync.Mutex
var callback func(string)

//export maps_build_event
func maps_build_event(path *C.char) {
	callbackMu.Lock()
	f := callback
	callbackMu.Unlock()
	if f != nil {
		f(C.GoString(path))
	}
}
func observe(ctx context.Context, root string, notify func(string)) error {
	callbackMu.Lock()
	callback = notify
	callbackMu.Unlock()
	defer func() { callbackMu.Lock(); callback = nil; callbackMu.Unlock() }()
	path := C.CString(root)
	defer C.free(unsafe.Pointer(path))
	stopped := make(chan struct{})
	go func() {
		select {
		case <-ctx.Done():
			C.maps_stop_build_watch()
		case <-stopped:
		}
	}()
	code := C.maps_watch_builds(path)
	close(stopped)
	if code != 0 {
		return errors.New("native filesystem observation unavailable")
	}
	return nil
}
