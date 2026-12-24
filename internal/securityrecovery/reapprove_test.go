package securityrecovery

import (
	"crypto/ed25519"
	"crypto/sha512"
	"encoding/base64"
	"encoding/binary"
	"encoding/json"
	"encoding/pem"
	"errors"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/recoveryfence"
)

func packed(parts ...[]byte) []byte {
	var out []byte
	for _, p := range parts {
		out = append(binary.BigEndian.AppendUint32(out, uint32(len(p))), p...)
	}
	return out
}

type signer struct {
	public  string
	private ed25519.PrivateKey
	blob    []byte
}

func newSigner(t *testing.T) signer {
	t.Helper()
	public, private, err := ed25519.GenerateKey(nil)
	if err != nil {
		t.Fatal(err)
	}
	blob := packed([]byte("ssh-ed25519"), public)
	return signer{"ssh-ed25519 " + base64.StdEncoding.EncodeToString(blob) + " approver", private, blob}
}

func (s signer) sign(message string) string {
	sum := sha512.Sum512([]byte(message))
	body := append([]byte("SSHSIG"), packed([]byte(approvalNamespace), nil, []byte("sha512"), sum[:])...)
	raw := append([]byte("SSHSIG\x00\x00\x00\x01"), packed(s.blob, []byte(approvalNamespace), nil, []byte("sha512"), packed([]byte("ssh-ed25519"), ed25519.Sign(s.private, body)))...)
	return string(pem.EncodeToMemory(&pem.Block{Type: "SSH SIGNATURE", Bytes: raw}))
}

func TestSignatureMadeBySSHKeygen(t *testing.T) {
	read := func(name string) string {
		raw, err := os.ReadFile(filepath.Join("testdata", name))
		if err != nil {
			t.Fatal(err)
		}
		return string(raw)
	}
	approver, message := read("approver.pub"), []byte("signed by ssh-keygen")
	if !signedBy(approver, message, read("message.sig")) {
		t.Fatal("ssh-keygen's own signature refused")
	}
	for name, accepted := range map[string]bool{
		"other message": signedBy(approver, []byte("signed by ssh-keygen "), read("message.sig")),
		"other key":     signedBy(newSigner(t).public, message, read("message.sig")),
		"other purpose": signedBy(approver, message, read("other-purpose.sig")),
		"no approver":   signedBy("", message, read("message.sig")),
		"trailing data": signedBy(approver, message, read("message.sig")+read("message.sig")),
		"unsigned":      signedBy(approver, message, ""),
		"cut signature": signedBy(approver, message, string(pem.EncodeToMemory(&pem.Block{Type: "SSH SIGNATURE", Bytes: []byte("SSHSIG\x00\x00\x00\x01\x00\x00\xff\xff")}))),
	} {
		if accepted {
			t.Error("accepted:", name)
		}
	}
}

func TestApprovalIsBoundedAndComplete(t *testing.T) {
	s := newSigner(t)
	load := func(change func(map[string]any)) (*Approval, error) {
		now := time.Now().UTC()
		value := map[string]any{"schema_version": 1, "created_at": now, "expires_at": now.Add(time.Hour), "scopes": []string{"areas", "roads", "controls", "jobs"},
			"ledgers": map[string]any{}, "accounts": []any{}, "items": []any{}}
		change(value)
		statement, _ := json.Marshal(value)
		raw, _ := json.Marshal(map[string]string{"statement": string(statement), "signature": s.sign(string(statement))})
		path := filepath.Join(t.TempDir(), "approval.json")
		if err := os.WriteFile(path, raw, 0o600); err != nil {
			t.Fatal(err)
		}
		return LoadApproval(path, s.public)
	}
	a, err := load(func(map[string]any) {})
	if err != nil || !a.names(recoveryfence.Jobs) || len(a.digest) != 64 {
		t.Fatal(err)
	}
	item := map[string]any{"schema": "spatial", "id": "x", "kind": "area", "revision": 1, "by": map[string]string{"issuer": "i", "subject": "s"}, "decision": "keep"}
	for name, change := range map[string]func(map[string]any){
		"longer than a day":     func(v map[string]any) { v["expires_at"] = time.Now().Add(25 * time.Hour) },
		"no scope":              func(v map[string]any) { v["scopes"] = []string{} },
		"unknown scope":         func(v map[string]any) { v["scopes"] = []string{"everything"} },
		"scope twice":           func(v map[string]any) { v["scopes"] = []string{"areas", "areas"} },
		"jobs without the rest": func(v map[string]any) { v["scopes"] = []string{"areas", "jobs"} },
		"unknown field":         func(v map[string]any) { v["force"] = true },
		"undecided item": func(v map[string]any) {
			undecided := map[string]any{}
			for k, x := range item {
				undecided[k] = x
			}
			undecided["decision"] = ""
			v["items"] = []any{undecided}
		},
		"another schema version": func(v map[string]any) { v["schema_version"] = 2 },
	} {
		if _, err := load(change); !errors.Is(err, ErrApproval) {
			t.Error(name, err)
		}
	}
	if _, err := load(func(v map[string]any) { v["items"] = []any{item} }); err != nil {
		t.Fatal("a decided item", err)
	}
	if _, err := LoadApproval(filepath.Join(t.TempDir(), "none"), s.public); !errors.Is(err, ErrApproval) {
		t.Fatal(err)
	}
	if strings.Contains(ErrApproval.Error(), "ssh-ed25519") {
		t.Fatal("key in error text")
	}
}
