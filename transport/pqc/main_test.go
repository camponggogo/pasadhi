package main

import (
	"context"
	"crypto/ed25519"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"encoding/json"
	"fmt"
	"math/big"
	"net"
	"net/http"
	"net/http/httptest"
	"net/url"
	"testing"
	"time"
)

func testPKI(t *testing.T) (*x509.CertPool, func(string) tls.Certificate) {
	t.Helper()
	pub, key, err := ed25519.GenerateKey(rand.Reader)
	if err != nil {
		t.Fatal(err)
	}
	ca := &x509.Certificate{
		SerialNumber: big.NewInt(1), IsCA: true, BasicConstraintsValid: true,
		KeyUsage: x509.KeyUsageCertSign, NotBefore: time.Now().Add(-time.Minute), NotAfter: time.Now().Add(time.Hour),
	}
	create := func(template, issuer *x509.Certificate, public ed25519.PublicKey, signer ed25519.PrivateKey) (*x509.Certificate, []byte) {
		t.Helper()
		der, err := x509.CreateCertificate(rand.Reader, template, issuer, public, signer)
		if err != nil {
			t.Fatal(err)
		}
		parsed, err := x509.ParseCertificate(der)
		if err != nil {
			t.Fatal(err)
		}
		return parsed, der
	}
	issuer, _ := create(ca, ca, pub, key)
	roots := x509.NewCertPool()
	roots.AddCert(issuer)
	serial := int64(1)
	return roots, func(id string) tls.Certificate {
		serial++
		pub, leafKey, err := ed25519.GenerateKey(rand.Reader)
		if err != nil {
			t.Fatal(err)
		}
		uri, _ := url.Parse("urn:pasadhi:" + id)
		template := &x509.Certificate{
			SerialNumber: big.NewInt(serial), URIs: []*url.URL{uri},
			IPAddresses: []net.IP{net.IPv4(127, 0, 0, 1)}, KeyUsage: x509.KeyUsageDigitalSignature,
			ExtKeyUsage: []x509.ExtKeyUsage{x509.ExtKeyUsageServerAuth, x509.ExtKeyUsageClientAuth},
			NotBefore:   ca.NotBefore, NotAfter: ca.NotAfter,
		}
		leaf, der := create(template, issuer, pub, key)
		return tls.Certificate{Certificate: [][]byte{der}, PrivateKey: leafKey, Leaf: leaf}
	}
}

func startTLS(t *testing.T, cfg *tls.Config, handler http.Handler) *httptest.Server {
	t.Helper()
	server := httptest.NewUnstartedServer(handler)
	server.TLS = cfg
	server.StartTLS()
	t.Cleanup(server.Close)
	return server
}

func TestHybridFleetAndRejectDowngrade(t *testing.T) {
	roots, issue := testPKI(t)
	worker, coordinator, client := issue("worker:w1"), issue("coordinator:c1"), issue("client:a")
	local := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/api/node/resources" {
			t.Error("unexpected path")
		}
		fmt.Fprint(w, `{"cpu":4}`)
	}))
	defer local.Close()
	node := startTLS(t, policy(worker, roots, []string{"coordinator:c1"}, true),
		workerHandler(local.URL+"/api/node/resources"))
	target, err := selectPeer(peer{"worker:w1", node.URL}, "worker", "/v1/resource", coordinator, roots)
	if err != nil {
		t.Fatal(err)
	}
	manager := startTLS(t, policy(coordinator, roots, []string{"client:a"}, true),
		coordinatorHandler([]source{target}))
	cfg := policy(client, roots, []string{"coordinator:c1"}, false)
	report, err := getJSON(context.Background(), outbound(cfg), manager.URL+"/v1/fleet", telemetryLimit)
	var result struct{ Workers []workerReport }
	if err != nil || json.Unmarshal(report, &result) != nil || len(result.Workers) != 1 ||
		!result.Workers[0].Online || string(result.Workers[0].Resource) != `{"cpu":4}` {
		t.Fatalf("fleet query failed: %s %v", report, err)
	}
	for name, change := range map[string]func(*tls.Config){
		"classical":  func(cfg *tls.Config) { cfg.CurvePreferences = []tls.CurveID{tls.X25519} },
		"TLS 1.2":    func(cfg *tls.Config) { cfg.MaxVersion, cfg.MinVersion = tls.VersionTLS12, tls.VersionTLS12 },
		"no cert":    func(cfg *tls.Config) { cfg.Certificates = nil },
		"wrong role": func(cfg *tls.Config) { cfg.Certificates = []tls.Certificate{worker} },
		"wrong server identity": func(cfg *tls.Config) {
			cfg.VerifyConnection = policy(client, roots, []string{"coordinator:c2"}, false).VerifyConnection
		},
	} {
		t.Run(name, func(t *testing.T) {
			rejected := cfg.Clone()
			change(rejected)
			if _, err := getJSON(context.Background(), outbound(rejected), manager.URL+"/v1/fleet", telemetryLimit); err == nil {
				t.Fatal("handshake unexpectedly accepted")
			}
		})
	}
	if _, err := getJSON(context.Background(), outbound(cfg), manager.URL+"/api/admin/clients", telemetryLimit); err == nil {
		t.Fatal("gateway exposed an unsupported endpoint")
	}
}
