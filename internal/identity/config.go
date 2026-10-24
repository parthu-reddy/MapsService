// Package identity owns browser login and opaque, server-held sessions. Resource
// permissions are a separate application concern; provider role claims are ignored.
package identity

import (
	"encoding/json"
	"errors"
	"io"
	"net"
	"net/url"
	"os"
	"strings"
)

type Config struct {
	Issuer           string `json:"issuer"`
	ClientID         string `json:"client_id"`
	ClientSecretFile string `json:"client_secret_file"`
	PublicOrigin     string `json:"public_origin"`
	BasePath         string `json:"base_path"`
	KeyPolicyFile    string `json:"key_policy_file"`
	// Only an explicitly isolated provider may use HTTP on a literal loopback IP.
	AllowLoopbackProviderHTTP bool `json:"allow_loopback_provider_http"`
}

// KeyPolicy is operator-owned, read afresh before login/each protected read.
// Missing/corrupt policy closes authentication without affecting public maps.
// Subject identity is always the exact configured issuer plus opaque subject.
type KeyPolicy struct {
	RevokedSigningKeys []string `json:"revoked_signing_keys"`
	PrivilegedSubjects []string `json:"privileged_subjects"`
}

func readJSON(path string, value any) error {
	f, err := os.Open(path)
	if err != nil {
		return errors.New("identity configuration unavailable")
	}
	defer f.Close()
	d := json.NewDecoder(io.LimitReader(f, 65537))
	d.DisallowUnknownFields()
	if err = d.Decode(value); err != nil {
		return errors.New("invalid identity configuration")
	}
	if d.Decode(new(any)) != io.EOF {
		return errors.New("invalid identity configuration")
	}
	return nil
}

func LoadConfig(path string) (Config, error) {
	var c Config
	if err := readJSON(path, &c); err != nil {
		return c, err
	}
	return c, c.validate()
}

func (c Config) validate() error {
	bad := errors.New("invalid identity configuration")
	origin, err := url.Parse(c.PublicOrigin)
	if err != nil || origin.Scheme != "https" || origin.Host == "" || origin.User != nil || origin.Path != "" || origin.RawQuery != "" || origin.Fragment != "" {
		return bad
	}
	issuer, err := url.Parse(c.Issuer)
	if err != nil || issuer.Host == "" || issuer.User != nil || issuer.RawQuery != "" || issuer.Fragment != "" {
		return bad
	}
	if issuer.Scheme != "https" && !(c.AllowLoopbackProviderHTTP && issuer.Scheme == "http" && net.ParseIP(issuer.Hostname()).IsLoopback()) {
		return bad
	}
	if c.ClientID == "" || len(c.ClientID) > 256 || c.ClientSecretFile == "" || c.KeyPolicyFile == "" {
		return bad
	}
	if !strings.HasPrefix(c.BasePath, "/") || !strings.HasSuffix(c.BasePath, "/") {
		return bad
	}
	if c.BasePath != "/" && strings.Contains(c.BasePath, "//") {
		return bad
	}
	for _, p := range strings.Split(strings.Trim(c.BasePath, "/"), "/") {
		for _, ch := range p {
			if !(ch >= 'a' && ch <= 'z' || ch >= 'A' && ch <= 'Z' || ch >= '0' && ch <= '9' || ch == '-' || ch == '_') {
				return bad
			}
		}
	}
	return nil
}

func (c Config) policy() (KeyPolicy, error) {
	var p KeyPolicy
	err := readJSON(c.KeyPolicyFile, &p)
	return p, err
}

func contains(values []string, value string) bool {
	for _, v := range values {
		if v == value {
			return true
		}
	}
	return false
}
