// PASADHI's opt-in cluster transport.
package main

import (
	"bytes"
	"context"
	"crypto/tls"
	"crypto/x509"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"regexp"
	"runtime/debug"
	"strings"
	"sync"
	"time"
)

const telemetryLimit = 64 << 10

type peer struct {
	ID  string `json:"id"`
	URL string `json:"url"`
}

type config struct {
	ID              string            `json:"id"`
	Listen          string            `json:"listen"`
	Cert            string            `json:"cert"`
	Key             string            `json:"key"`
	CA              string            `json:"ca"`
	AllowedPeers    []string          `json:"allowed_peers"`
	Workers         []peer            `json:"workers"`
	Coordinator     peer              `json:"coordinator"`
	Local           string            `json:"local"`
	Compute         bool              `json:"compute"`
	ShareConfig     string            `json:"share_config"`
	EnvelopePrivate string            `json:"envelope_private"`
	EnvelopePeers   map[string]string `json:"envelope_peers"`
}

var jobLimit = flag.Int("job-limit", 0, "enqueue the fixed sum-primes job with this upper limit")
var jobStatus = flag.String("job-status", "", "read one job owned by this client")

var validID = regexp.MustCompile(`^(worker|coordinator|client):[a-z0-9][a-z0-9_-]{0,62}$`)

func roleID(id, role string) bool {
	return validID.MatchString(id) && strings.HasPrefix(id, role+":")
}

func identity(cert *x509.Certificate) string {
	if cert == nil || len(cert.URIs) != 1 {
		return ""
	}
	const prefix = "urn:pasadhi:"
	value := cert.URIs[0].String()
	id := strings.TrimPrefix(value, prefix)
	if id == value || !validID.MatchString(id) {
		return ""
	}
	return id
}

func policy(cert tls.Certificate, roots *x509.CertPool, allowed []string, server bool) *tls.Config {
	ids := make(map[string]bool, len(allowed))
	for _, id := range allowed {
		ids[id] = true
	}
	cfg := &tls.Config{
		MinVersion: tls.VersionTLS13, MaxVersion: tls.VersionTLS13,
		CurvePreferences:       []tls.CurveID{tls.X25519MLKEM768},
		SessionTicketsDisabled: true,
		Certificates:           []tls.Certificate{cert},
		VerifyConnection: func(state tls.ConnectionState) error {
			if state.Version != tls.VersionTLS13 || state.CurveID != tls.X25519MLKEM768 || state.DidResume {
				return errors.New("PASADHI requires a fresh TLS 1.3 X25519MLKEM768 handshake")
			}
			if len(state.VerifiedChains) == 0 || len(state.PeerCertificates) == 0 ||
				!ids[identity(state.PeerCertificates[0])] {
				return errors.New("PASADHI peer identity not allowed")
			}
			return nil
		},
	}
	if server {
		cfg.ClientAuth, cfg.ClientCAs = tls.RequireAndVerifyClientCert, roots
	} else {
		cfg.RootCAs = roots
	}
	return cfg
}

func baseURL(raw, scheme string) (*url.URL, error) {
	u, err := url.Parse(raw)
	if err != nil || u.Scheme != scheme || u.Hostname() == "" || u.User != nil || u.Opaque != "" ||
		u.RawQuery != "" || u.ForceQuery || u.Fragment != "" || (u.Path != "" && u.Path != "/") {
		return nil, fmt.Errorf("expected a %s base URL without credentials, query or path", scheme)
	}
	u.Path, u.RawPath = "", ""
	return u, nil
}

func outbound(tlsConfig *tls.Config) *http.Client {
	return &http.Client{
		Timeout: 4 * time.Second,
		CheckRedirect: func(*http.Request, []*http.Request) error {
			return errors.New("redirects are disabled")
		},
		Transport: &http.Transport{
			TLSClientConfig: tlsConfig, TLSHandshakeTimeout: 3 * time.Second,
			MaxResponseHeaderBytes: 16 << 10, IdleConnTimeout: 20 * time.Second,
		},
	}
}

func getJSON(ctx context.Context, client *http.Client, endpoint string, limit int64) (json.RawMessage, error) {
	return requestJSON(ctx, client, endpoint, nil, limit)
}

func requestJSON(ctx context.Context, client *http.Client, endpoint string, payload []byte, limit int64) (json.RawMessage, error) {
	method := http.MethodGet
	if payload != nil {
		method = http.MethodPost
	}
	request, err := http.NewRequestWithContext(ctx, method, endpoint, bytes.NewReader(payload))
	if err != nil {
		return nil, err
	}
	if payload != nil {
		request.Header.Set("Content-Type", "application/json")
	}
	response, err := client.Do(request)
	if err != nil {
		return nil, err
	}
	defer response.Body.Close()
	if response.StatusCode != http.StatusOK {
		return nil, fmt.Errorf("peer returned HTTP %d", response.StatusCode)
	}
	body, err := io.ReadAll(io.LimitReader(response.Body, limit+1))
	if err != nil {
		return nil, err
	}
	var object map[string]json.RawMessage
	if int64(len(body)) > limit || json.Unmarshal(body, &object) != nil || object == nil {
		return nil, errors.New("invalid or oversized peer JSON")
	}
	return body, nil
}

type source struct {
	id       string
	endpoint string
	client   *http.Client
}

func selectPeer(item peer, role, path string, cert tls.Certificate, roots *x509.CertPool) (source, error) {
	if !roleID(item.ID, role) {
		return source{}, fmt.Errorf("expected %s certificate identity", role)
	}
	u, err := baseURL(item.URL, "https")
	if err != nil {
		return source{}, err
	}
	return source{item.ID, u.String() + path, outbound(policy(cert, roots, []string{item.ID}, false))}, nil
}

func exactRoute(w http.ResponseWriter, r *http.Request, path string) bool {
	if r.Method != http.MethodGet || r.URL.RequestURI() != path {
		http.NotFound(w, r)
		return false
	}
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "no-store")
	return true
}

func workerHandler(endpoint string) http.Handler {
	client := outbound(nil)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if !exactRoute(w, r, "/v1/resource") {
			return
		}
		body, err := getJSON(r.Context(), client, endpoint, telemetryLimit)
		if err != nil {
			w.WriteHeader(http.StatusBadGateway)
			io.WriteString(w, `{"error":"local telemetry unavailable"}`)
			return
		}
		w.Write(body)
	})
}

type workerReport struct {
	ID       string          `json:"id"`
	Online   bool            `json:"online"`
	Resource json.RawMessage `json:"resource,omitempty"`
}

func coordinatorHandler(workers []source) http.Handler {
	return fleetHandler(workers, "", false)
}

func fleetHandler(workers []source, coordinator string, compute bool) http.Handler {
	gate := make(chan struct{}, 1)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if !exactRoute(w, r, "/v1/fleet") {
			return
		}
		select {
		case gate <- struct{}{}:
			defer func() { <-gate }()
		default:
			w.WriteHeader(http.StatusServiceUnavailable)
			io.WriteString(w, `{"error":"fleet query in progress"}`)
			return
		}
		reports := make([]workerReport, len(workers))
		var pending sync.WaitGroup
		for i, node := range workers {
			pending.Add(1)
			go func() {
				defer pending.Done()
				body, err := getJSON(r.Context(), node.client, node.endpoint, telemetryLimit)
				reports[i] = workerReport{node.id, err == nil, body}
			}()
		}
		pending.Wait()
		json.NewEncoder(w).Encode(struct {
			Schema      string         `json:"schema"`
			Coordinator string         `json:"coordinator"`
			Compute     bool           `json:"compute"`
			Workers     []workerReport `json:"workers"`
		}{"pasadhi.pqc.fleet.v1", coordinator, compute, reports})
	})
}

func gateway(mode string, cfg config) error {
	if !roleID(cfg.ID, mode) {
		return errors.New("configured identity must match the selected role")
	}
	cert, err := tls.LoadX509KeyPair(cfg.Cert, cfg.Key)
	if err != nil {
		return err
	}
	if identity(cert.Leaf) != cfg.ID {
		return errors.New("local certificate URI SAN does not match configured identity")
	}
	pem, err := os.ReadFile(cfg.CA)
	if err != nil {
		return err
	}
	roots := x509.NewCertPool()
	if !roots.AppendCertsFromPEM(pem) {
		return errors.New("no CA certificates found")
	}
	envelopes, err := loadEnvelope(cfg)
	if err != nil {
		return err
	}
	if mode == "client" {
		path := "/v1/fleet"
		var payload []byte
		if *jobLimit != 0 {
			if !cfg.Compute || *jobLimit < 2 || *jobLimit > maxPrime || *jobStatus != "" {
				return errors.New("compute disabled or invalid prime limit")
			}
			path = "/v1/jobs"
			payload, _ = json.Marshal(jobInput{*jobLimit})
		} else if *jobStatus != "" {
			if !cfg.Compute || !validJobID.MatchString(*jobStatus) {
				return errors.New("compute disabled or invalid job ID")
			}
			path = "/v1/jobs/" + *jobStatus
		}
		target, err := selectPeer(cfg.Coordinator, "coordinator", path, cert, roots)
		if err != nil {
			return err
		}
		target, err = wrapSource(target, envelopes)
		if err != nil {
			return err
		}
		report, err := requestJSON(context.Background(), target.client, target.endpoint, payload, 17*telemetryLimit)
		if err == nil {
			if !cfg.Compute && path == "/v1/fleet" {
				var fleet map[string]json.RawMessage
				if json.Unmarshal(report, &fleet) == nil {
					fleet["compute"] = json.RawMessage("false")
					report, _ = json.Marshal(fleet)
				}
			}
			fmt.Println(string(report))
		}
		return err
	}
	host, port, err := net.SplitHostPort(cfg.Listen)
	if err != nil || host == "" || port == "" || net.ParseIP(host) == nil || net.ParseIP(host).IsUnspecified() {
		return errors.New("listen must be an explicit IP address and TCP port")
	}
	want := "coordinator"
	if mode == "coordinator" {
		want = "client"
	}
	if len(cfg.AllowedPeers) == 0 || len(cfg.AllowedPeers) > 128 {
		return errors.New("configure 1 to 128 explicitly authorized peer identities")
	}
	for _, id := range cfg.AllowedPeers {
		if !roleID(id, want) {
			return fmt.Errorf("inbound peers must have role %s", want)
		}
		if envelopes != nil && envelopes.peers[id] == nil {
			return errors.New("missing envelope public key for " + id)
		}
	}
	var handler http.Handler
	if mode == "worker" {
		u, err := baseURL(cfg.Local, "http")
		if err != nil || u.Hostname() != "127.0.0.1" || u.Port() == "" {
			return errors.New("local upstream must be http://127.0.0.1 with an explicit port")
		}
		local := u.String() + "/api/node/resources"
		handler = workerHandler(local)
		if cfg.Compute {
			if !filepath.IsAbs(cfg.ShareConfig) {
				return errors.New("worker compute requires an absolute share_config path")
			}
			mux := http.NewServeMux()
			mux.Handle("/v1/resource", handler)
			mux.Handle("/v1/compute", computeWorker(local, func() bool { return shareEnabled(cfg.ShareConfig, time.Now()) }))
			handler = mux
		}
	} else {
		if len(cfg.Workers) == 0 || len(cfg.Workers) > 16 {
			return errors.New("configure 1 to 16 worker entries")
		}
		workers := make([]source, 0, len(cfg.Workers))
		seen := map[string]bool{}
		for _, item := range cfg.Workers {
			if seen[item.ID] {
				return errors.New("duplicate worker identity")
			}
			seen[item.ID] = true
			node, err := selectPeer(item, "worker", "/v1/resource", cert, roots)
			if err != nil {
				return err
			}
			node, err = wrapSource(node, envelopes)
			if err != nil {
				return err
			}
			workers = append(workers, node)
		}
		handler = fleetHandler(workers, cfg.ID, cfg.Compute)
		if cfg.Compute {
			queue := newPrimeQueue(workers)
			mux := http.NewServeMux()
			mux.Handle("/v1/fleet", handler)
			mux.Handle("/v1/jobs", queue)
			mux.Handle("/v1/jobs/", queue)
			handler = mux
		}
	}
	server := &http.Server{
		Addr: cfg.Listen, Handler: envelopeServer(envelopes, handler),
		TLSConfig:         policy(cert, roots, cfg.AllowedPeers, true),
		ReadHeaderTimeout: 4 * time.Second, WriteTimeout: 12 * time.Second,
		ReadTimeout: 6 * time.Second, IdleTimeout: 20 * time.Second, MaxHeaderBytes: 16 << 10,
	}
	return server.ListenAndServeTLS("", "")
}

func main() {
	// Apply tuned GC target from PASADHI Language Benchmark v1.0 (GOGC=50 cuts
	// steady-state Go queue peak working set by ~23.6% while preserving p95).
	if os.Getenv("GOGC") == "" {
		debug.SetGCPercent(50)
	}
	mode := flag.String("role", "", "worker, coordinator, or client")
	path := flag.String("config", "", "path to JSON configuration")
	flag.Parse()
	if *vaultMode != "" {
		if err := runVault(*vaultMode, *vaultKey, *vaultInput, *vaultOutput); err != nil {
			log.Fatal(err)
		}
		return
	}
	if (*mode != "worker" && *mode != "coordinator" && *mode != "client") || *path == "" {
		flag.Usage()
		os.Exit(2)
	}
	file, err := os.Open(*path)
	if err != nil {
		log.Fatal(err)
	}
	decoder := json.NewDecoder(io.LimitReader(file, telemetryLimit))
	decoder.DisallowUnknownFields()
	var cfg config
	err = decoder.Decode(&cfg)
	if err == nil && decoder.Decode(new(any)) != io.EOF {
		err = errors.New("unexpected data after configuration")
	}
	file.Close()
	if err != nil {
		log.Fatal(err)
	}
	if err := gateway(*mode, cfg); err != nil {
		log.Fatal(err)
	}
}
