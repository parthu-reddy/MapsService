package postal

import (
	"bufio"
	"context"
	"crypto/tls"
	"crypto/x509"
	"fmt"
	"io"
	"net"
	"net/http/httptest"
	"strconv"
	"strings"
	"testing"
)

func readRESPCommand(r *bufio.Reader) error {
	line, e := r.ReadString('\n')
	if e != nil {
		return e
	}
	n, e := strconv.Atoi(strings.TrimSpace(strings.TrimPrefix(line, "*")))
	if e != nil || n > 10 {
		return fmt.Errorf("array")
	}
	for i := 0; i < n; i++ {
		line, e = r.ReadString('\n')
		if e != nil {
			return e
		}
		size, e := strconv.Atoi(strings.TrimSpace(strings.TrimPrefix(line, "$")))
		if e != nil || size > 2*OutputLimit {
			return fmt.Errorf("bulk")
		}
		if _, e = io.CopyN(io.Discard, r, int64(size+2)); e != nil {
			return e
		}
	}
	return nil
}
func TestCacheTransportBoundsAndVerifiedTLS(t *testing.T) {
	certServer := httptest.NewTLSServer(nil)
	cert := certServer.Certificate()
	config := certServer.TLS.Clone()
	certServer.Close()
	roots := x509.NewCertPool()
	roots.AddCert(cert)
	for _, tc := range []struct {
		name, response string
		fail           bool
	}{
		{"valid", "$2\r\n{}\r\n", false}, {"miss", "$-1\r\n", false}, {"oversize", "$2097153\r\n", true}, {"negative", "$-2\r\n", true}, {"truncated", "$4\r\n{", true}, {"wrongtype", "+OK\r\n", true}, {"badnewline", "$2\r\n{}xx", true},
	} {
		t.Run(tc.name, func(t *testing.T) {
			listener, e := net.Listen("tcp", "127.0.0.1:0")
			if e != nil {
				t.Fatal(e)
			}
			defer listener.Close()
			secured := tls.NewListener(listener, config)
			done := make(chan struct{})
			go func() {
				defer close(done)
				conn, e := secured.Accept()
				if e != nil {
					return
				}
				defer conn.Close()
				r := bufio.NewReader(conn)
				if readRESPCommand(r) != nil {
					return
				}
				fmt.Fprint(conn, "+OK\r\n")
				if readRESPCommand(r) != nil {
					return
				}
				fmt.Fprint(conn, tc.response)
			}()
			c, e := NewRedisCache(listener.Addr().String(), "", "password", &tls.Config{RootCAs: roots, ServerName: cert.DNSNames[0]}, false)
			if e != nil {
				t.Fatal(e)
			}
			body, e := c.Get(context.Background(), "postal:v1:owned")
			if (e != nil) != tc.fail {
				t.Fatalf("body %q error %v", body, e)
			}
			if tc.name == "valid" && string(body) != "{}" {
				t.Fatal("TLS body")
			}
			<-done
		})
	}
}
