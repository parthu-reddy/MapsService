package readiness

import (
	"io"
	"os"
	"strings"
	"syscall"
	"time"
)

// Configured never equates dependency success with a usable/admitted release.
// The future domain owners must supply actual release and identity checks. There
// is deliberately no READY=true switch or manifest-file shortcut in this scaffold.
func Configured(kind string) (*Monitor, func()) {
	insecure := os.Getenv("MAPS_LOCAL_INSECURE_DEPENDENCIES") == "true"
	checks := []Check{{Name: "domain_release", Run: Unavailable}}
	closeDB := func() {}
	if kind == "edge" {
		checks = append(checks, Check{Name: "identity", Run: Unavailable})
		for _, service := range []string{"spatial", "routing"} {
			check, err := Service(os.Getenv("MAPS_"+strings.ToUpper(service)+"_READINESS_URL"), service, insecure)
			if err != nil {
				check = Unavailable
			}
			checks = append(checks, Check{Name: service, Run: check})
		}
	} else {
		check := Unavailable
		if dsn, err := secretFile(os.Getenv("MAPS_DATABASE_DSN_FILE")); err == nil {
			if probe, close, err := Database(dsn, insecure); err == nil {
				check, closeDB = probe, close
			}
		}
		checks = append(checks, Check{Name: "database", Run: check})
		if kind == "routing" {
			check := Unavailable
			if password, err := secretFile(os.Getenv("MAPS_CACHE_PASSWORD_FILE")); err == nil {
				// TLS cache configuration belongs to the deployment connection contract;
				// this explicit local option only supports the private development network.
				if probe, err := Cache(os.Getenv("MAPS_CACHE_ADDRESS"), os.Getenv("MAPS_CACHE_USER"), password, nil, insecure); err == nil {
					check = probe
				}
			}
			checks = append(checks, Check{Name: "cache", Run: check})
		}
	}
	m, err := New(checks, time.Second, time.Second, 3*time.Second)
	if err != nil {
		panic("invalid built-in readiness schedule")
	}
	return m, closeDB
}

func secretFile(path string) (string, error) {
	// Open without waiting for a writer if a misconfigured mount is a FIFO.
	// Verify the opened descriptor so replaced paths cannot bypass the check.
	f, err := os.OpenFile(path, os.O_RDONLY|syscall.O_NONBLOCK, 0)
	if err != nil {
		return "", ErrUnavailable
	}
	defer f.Close()
	info, err := f.Stat()
	if err != nil || !info.Mode().IsRegular() {
		return "", ErrUnavailable
	}
	raw, err := io.ReadAll(io.LimitReader(f, 8193))
	value := strings.TrimSuffix(string(raw), "\n")
	if err != nil || len(raw) > 8192 || value == "" {
		return "", ErrUnavailable
	}
	return value, nil
}
