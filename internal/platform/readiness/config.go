package readiness

import (
	"encoding/json"
	"io"
	"os"
	"strings"
	"time"
)

// Configured sets up process-owned probes for current identity, database, and release.
// When unconfigured, missing checks fail closed to Unavailable.
func Configured(kind string) (*Monitor, func()) {
	insecure := os.Getenv("MAPS_LOCAL_INSECURE_DEPENDENCIES") == "true"
	releaseCheck := Unavailable
	rel := os.Getenv("MAPS_DOMAIN_RELEASE")
	if rel == "" {
		rel = os.Getenv("MAPS_REQUIRED_RELEASE")
	}
	if rel == "" {
		rel = os.Getenv("MAPS_POSTAL_RELEASE_ID")
	}
	if rel == "" {
		rel = os.Getenv("MAPS_SYNTHETIC_ROUTING_RELEASE")
	}
	if rel == "" {
		rel = os.Getenv("MAPS_SYNTHETIC_POSTAL_RELEASE")
	}
	relFile := os.Getenv("MAPS_DOMAIN_RELEASE_FILE")
	if relFile == "" {
		relFile = os.Getenv("MAPS_RELEASE_FILE")
	}
	if rel == "" && relFile == "" {
		if areasPath := os.Getenv("MAPS_PRIVATE_AREAS_CONFIG"); areasPath != "" {
			if raw, err := os.ReadFile(areasPath); err == nil {
				var parsed struct {
					CoverageRelease string `json:"coverage_release"`
				}
				if json.Unmarshal(raw, &parsed) == nil && parsed.CoverageRelease != "" {
					rel = parsed.CoverageRelease
				}
			}
		}
	}
	if rel != "" || relFile != "" {
		releaseCheck = DomainRelease(rel, relFile)
	}
	checks := []Check{{Name: "domain_release", Run: releaseCheck}}
	closeDB := func() {}
	if kind == "edge" {
		identityCheck := Unavailable
		if javaConfigPath := os.Getenv("MAPS_JAVA_IDENTITY_CONFIG"); javaConfigPath != "" {
			if raw, err := os.ReadFile(javaConfigPath); err == nil {
				var parsed struct {
					Identity struct {
						URL             string `json:"url"`
						Audience        string `json:"audience"`
						CAFile          string `json:"ca_file"`
						CertificateFile string `json:"certificate_file"`
						KeyFile         string `json:"key_file"`
					} `json:"identity"`
				}
				if json.Unmarshal(raw, &parsed) == nil && parsed.Identity.URL != "" {
					if probe, err := IdentityService(parsed.Identity.URL, parsed.Identity.CAFile, parsed.Identity.CertificateFile, parsed.Identity.KeyFile, parsed.Identity.Audience, insecure); err == nil {
						identityCheck = probe
					}
				}
			}
		} else if identityURL := os.Getenv("MAPS_IDENTITY_READINESS_URL"); identityURL != "" {
			if probe, err := Service(identityURL, "identity", insecure); err == nil {
				identityCheck = probe
			}
		}
		checks = append(checks, Check{Name: "identity", Run: identityCheck})
		for _, service := range []string{"spatial", "routing"} {
			serviceURL := os.Getenv("MAPS_" + strings.ToUpper(service) + "_READINESS_URL")
			if serviceURL != "" {
				check, err := Service(serviceURL, service, insecure)
				if err != nil {
					check = Unavailable
				}
				checks = append(checks, Check{Name: service, Run: check})
			}
		}
		dbDSN := ""
		if dsn, err := secretFile(os.Getenv("MAPS_DATABASE_DSN_FILE")); err == nil {
			dbDSN = dsn
		} else if javaConfigPath := os.Getenv("MAPS_JAVA_IDENTITY_CONFIG"); javaConfigPath != "" {
			if raw, err := os.ReadFile(javaConfigPath); err == nil {
				var parsed struct {
					RelayDSNFile string `json:"relay_dsn_file"`
				}
				if json.Unmarshal(raw, &parsed) == nil && parsed.RelayDSNFile != "" {
					if dsn, err := secretFile(parsed.RelayDSNFile); err == nil {
						dbDSN = dsn
					}
				}
			}
		} else if areasConfigPath := os.Getenv("MAPS_PRIVATE_AREAS_CONFIG"); areasConfigPath != "" {
			if raw, err := os.ReadFile(areasConfigPath); err == nil {
				var parsed struct {
					DatabaseFile string `json:"database_file"`
				}
				if json.Unmarshal(raw, &parsed) == nil && parsed.DatabaseFile != "" {
					if dsn, err := secretFile(parsed.DatabaseFile); err == nil {
						dbDSN = dsn
					}
				}
			}
		}
		if dbDSN != "" {
			if probe, close, err := Database(dbDSN, insecure); err == nil {
				checks = append(checks, Check{Name: "database", Run: probe})
				closeDB = close
			}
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
	f, err := os.Open(path)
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
