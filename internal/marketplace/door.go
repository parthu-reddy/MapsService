package marketplace

import (
	"context"
	"crypto/tls"
	"crypto/x509"
	"errors"
	"net"
	"net/http"
	"net/url"
	"time"

	"mapsservice.local/maps/internal/platform/hop"
	"mapsservice.local/maps/internal/platform/runtimefile"
)

// ErrConfiguration names no file and no address.
var ErrConfiguration = errors.New("SERVICES_DOOR_CONFIGURATION")

// Files are the edge's own certificate, which the door asks for, and the authority that signed the door's.
type Files struct{ CA, Certificate, Key string }

// Door is the one connection to the Food Delivery platform. Everything goes through it with the edge's certificate.
type Door struct {
	base string
	http *http.Client
}

// NewDoor opens no connection yet: a door that is closed must not keep the map from starting.
func NewDoor(address string, files Files) (*Door, error) {
	u, err := url.Parse(address)
	if err != nil || u.Scheme != "https" || u.Hostname() == "" || u.Path != "" || u.User != nil || u.RawQuery != "" || u.Fragment != "" {
		return nil, ErrConfiguration
	}
	ca, err := runtimefile.Read(files.CA, 65536, false)
	roots := x509.NewCertPool()
	if err != nil || !roots.AppendCertsFromPEM(ca) {
		return nil, ErrConfiguration
	}
	certificate, err := runtimefile.Read(files.Certificate, 65536, false)
	if err != nil {
		return nil, ErrConfiguration
	}
	key, err := runtimefile.Read(files.Key, 16384, true)
	if err != nil {
		return nil, ErrConfiguration
	}
	pair, err := tls.X509KeyPair(certificate, key)
	clear(key)
	if err != nil {
		return nil, ErrConfiguration
	}
	transport, err := hop.New(&http.Transport{
		TLSClientConfig:     &tls.Config{RootCAs: roots, Certificates: []tls.Certificate{pair}, MinVersion: tls.VersionTLS12},
		DialContext:         (&net.Dialer{Timeout: 300 * time.Millisecond, KeepAlive: 30 * time.Second}).DialContext,
		TLSHandshakeTimeout: time.Second,
		MaxConnsPerHost:     32, MaxIdleConns: 32, MaxIdleConnsPerHost: 32, IdleConnTimeout: 45 * time.Second, // the door closes after 60
		DisableCompression: true,
	}, hop.ServicesDoor, hop.Logged(hop.ServicesDoor))
	if err != nil {
		return nil, ErrConfiguration
	}
	return &Door{base: address, http: &http.Client{Transport: transport, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}}, nil
}

// Get asks for something that belongs to nobody, for the Maps server itself. The caller's context bounds it.
func (d *Door) Get(ctx context.Context, pathAndQuery string) (*http.Response, error) {
	r, err := http.NewRequestWithContext(ctx, http.MethodGet, d.base+pathAndQuery, nil)
	if err != nil {
		return nil, ErrConfiguration
	}
	r.Header.Set("Accept", "application/json")
	return d.http.Do(r)
}

func (d *Door) Close() { d.http.CloseIdleConnections() }
