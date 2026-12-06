package main

import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"math"
	"net/http"
	"os"
	"os/exec"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"sync"
	"time"
)

const maxPrime = 100000

var validJobID = regexp.MustCompile(`^[a-f0-9]{32}$`)

type jobInput struct {
	Limit int `json:"limit"`
}

type primeRange struct {
	Start int `json:"start"`
	End   int `json:"end"`
}

type primeResult struct {
	Sum int64 `json:"sum"`
}

func decodeJob(w http.ResponseWriter, r *http.Request, target any) bool {
	if r.Header.Get("Content-Type") != "application/json" {
		http.Error(w, "application/json required", http.StatusUnsupportedMediaType)
		return false
	}
	body := http.MaxBytesReader(w, r.Body, 512)
	defer body.Close()
	decoder := json.NewDecoder(body)
	decoder.DisallowUnknownFields()
	if decoder.Decode(target) != nil || decoder.Decode(new(any)) != io.EOF {
		http.Error(w, "invalid job", http.StatusBadRequest)
		return false
	}
	return true
}

func availableCPU(ctx context.Context, node source) float64 {
	body, err := getJSON(ctx, node.client, node.endpoint, telemetryLimit)
	if err != nil {
		return 0
	}
	var sample struct {
		Offered struct {
			CPU float64 `json:"cpu_cores"`
		} `json:"offered"`
	}
	if json.Unmarshal(body, &sample) != nil || sample.Offered.CPU <= 0 {
		return 0
	}
	return math.Min(sample.Offered.CPU, 1024)
}

func shareEnabled(path string, now time.Time) bool {
	file, err := os.Open(path)
	if err != nil {
		return false
	}
	defer file.Close()
	var settings struct {
		Share struct {
			CPU       int  `json:"cpu_pct"`
			RAM       int  `json:"ram_pct"`
			Paused    bool `json:"paused"`
			NightOnly bool `json:"night_only"`
		} `json:"share"`
	}
	if json.NewDecoder(io.LimitReader(file, telemetryLimit)).Decode(&settings) != nil {
		return false
	}
	share := settings.Share
	return share.CPU > 0 && share.CPU <= 90 && share.RAM > 0 && share.RAM <= 80 &&
		!share.Paused && (!share.NightOnly || now.Hour() < 8 || now.Hour() >= 18)
}

func computeWorker(local string, enabled func() bool) http.Handler {
	upstream := source{endpoint: local, client: outbound(nil)}
	gate := make(chan struct{}, 1)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodPost || r.URL.RequestURI() != "/v1/compute" {
			http.NotFound(w, r)
			return
		}
		var part primeRange
		if !decodeJob(w, r, &part) {
			return
		}
		if part.Start < 2 || part.End < part.Start || part.End > maxPrime {
			http.Error(w, "outside the supported range", http.StatusBadRequest)
			return
		}
		select {
		case gate <- struct{}{}:
			defer func() { <-gate }()
		default:
			http.Error(w, "worker busy", http.StatusServiceUnavailable)
			return
		}
		if !enabled() || availableCPU(r.Context(), upstream) == 0 || !enabled() {
			http.Error(w, "worker sharing unavailable", http.StatusServiceUnavailable)
			return
		}
		sum, ok := computePrimeRange(r.Context(), part.Start, part.End)
		if !ok {
			return
		}
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(primeResult{sum})
	})
}

// computePrimeRange delegates worker compute to the Rust pasadhi-core engine
// when PASADHI_CORE_BINARY is configured (Language Benchmark v1.0: lowest peak
// RAM and CPU time), falling back cleanly to in-process Go computation.
func computePrimeRange(ctx context.Context, start, end int) (int64, bool) {
	if coreBin := os.Getenv("PASADHI_CORE_BINARY"); coreBin != "" {
		if info, err := os.Lstat(coreBin); err == nil && info.Mode().IsRegular() {
			cmd := exec.CommandContext(ctx, coreBin, "prime-range", strconv.Itoa(start), strconv.Itoa(end))
			var out bytes.Buffer
			cmd.Stdout = &out
			if err := cmd.Run(); err == nil && out.Len() <= 256 {
				var res primeResult
				if json.Unmarshal(bytes.TrimSpace(out.Bytes()), &res) == nil && res.Sum >= 0 {
					return res.Sum, true
				}
			}
		}
	}
	var sum int64
	for i := start; i <= end; i++ {
		if ctx.Err() != nil {
			return 0, false
		}
		prime := true
		for factor := 2; factor*factor <= i; factor++ {
			if i%factor == 0 {
				prime = false
				break
			}
		}
		if prime {
			sum += int64(i)
		}
	}
	return sum, true
}

type jobReport struct {
	ID      string   `json:"id"`
	State   string   `json:"state"`
	Limit   int      `json:"limit"`
	Sum     int64    `json:"sum,omitempty"`
	Workers []string `json:"workers,omitempty"`
	Error   string   `json:"error,omitempty"`
}

type queueEntry struct {
	report  jobReport
	owner   string
	expires time.Time
}

type primeQueue struct {
	mu      sync.Mutex
	entries map[string]*queueEntry
	inbox   chan *queueEntry
	workers []source
}

func newPrimeQueue(workers []source) *primeQueue {
	q := &primeQueue{entries: make(map[string]*queueEntry), inbox: make(chan *queueEntry, 16), workers: workers}
	go func() {
		for entry := range q.inbox {
			q.mu.Lock()
			entry.report.State = "running"
			limit := entry.report.Limit
			q.mu.Unlock()
			ctx, cancel := context.WithTimeout(context.Background(), 25*time.Second)
			sum, workers, err := distributePrimes(ctx, q.workers, limit)
			cancel()
			q.mu.Lock()
			entry.expires = time.Now().Add(10 * time.Minute)
			if err != nil {
				entry.report.State, entry.report.Error = "failed", err.Error()
			} else {
				entry.report.State, entry.report.Sum, entry.report.Workers = "done", sum, workers
			}
			q.mu.Unlock()
		}
	}()
	return q
}

func (q *primeQueue) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	owner := ""
	if r.TLS != nil && len(r.TLS.PeerCertificates) != 0 {
		owner = identity(r.TLS.PeerCertificates[0])
	}
	if !roleID(owner, "client") {
		http.Error(w, "client identity required", http.StatusForbidden)
		return
	}
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "no-store")
	if r.Method == http.MethodPost && r.URL.RequestURI() == "/v1/jobs" {
		var input jobInput
		if !decodeJob(w, r, &input) {
			return
		}
		if input.Limit < 2 || input.Limit > maxPrime {
			http.Error(w, "invalid limit", http.StatusBadRequest)
			return
		}
		q.mu.Lock()
		defer q.mu.Unlock()
		for id, entry := range q.entries {
			if !entry.expires.IsZero() && time.Now().After(entry.expires) {
				delete(q.entries, id)
			}
		}
		if len(q.entries) >= 64 {
			http.Error(w, "job capacity exhausted", http.StatusServiceUnavailable)
			return
		}
		id := hex.EncodeToString(randBytes())
		entry := &queueEntry{report: jobReport{ID: id, State: "queued", Limit: input.Limit}, owner: owner}
		select {
		case q.inbox <- entry:
			q.entries[id] = entry
			json.NewEncoder(w).Encode(entry.report)
		default:
			http.Error(w, "queue full", http.StatusServiceUnavailable)
		}
		return
	}
	id := strings.TrimPrefix(r.URL.RequestURI(), "/v1/jobs/")
	if r.Method == http.MethodGet && validJobID.MatchString(id) {
		q.mu.Lock()
		entry := q.entries[id]
		if entry != nil && entry.owner == owner && (entry.expires.IsZero() || time.Now().Before(entry.expires)) {
			report := entry.report
			q.mu.Unlock()
			json.NewEncoder(w).Encode(report)
			return
		}
		q.mu.Unlock()
	}
	http.NotFound(w, r)
}

func randBytes() []byte {
	id := make([]byte, 16)
	rand.Read(id)
	return id
}

func distributePrimes(ctx context.Context, workers []source, limit int) (int64, []string, error) {
	type capacity struct {
		node source
		cpu  float64
	}
	available := make([]capacity, len(workers))
	var checking sync.WaitGroup
	for i, node := range workers {
		checking.Add(1)
		go func() {
			defer checking.Done()
			available[i] = capacity{node, availableCPU(ctx, node)}
		}()
	}
	checking.Wait()
	available = slices.DeleteFunc(available, func(item capacity) bool { return item.cpu == 0 })
	if len(available) == 0 {
		return 0, nil, errors.New("no workers are offering CPU")
	}
	if len(available) > limit-1 {
		available = available[:limit-1]
	}
	total := float64(0)
	for _, item := range available {
		total += item.cpu
	}
	type outcome struct {
		id  string
		sum int64
	}
	results := make(chan outcome, len(available))
	start := 2
	for i, item := range available {
		left := len(available) - i - 1
		end := limit
		if left != 0 {
			end = min(limit-left, start+max(1, int(float64(limit-start+1)*item.cpu/total))-1)
		}
		part := primeRange{start, end}
		start, total = end+1, total-item.cpu
		go func() {
			payload, _ := json.Marshal(part)
			for offset := range available {
				node := available[(i+offset)%len(available)].node
				endpoint := strings.TrimSuffix(node.endpoint, "/v1/resource") + "/v1/compute"
				body, err := requestJSON(ctx, node.client, endpoint, payload, 4096)
				var result primeResult
				if err == nil && json.Unmarshal(body, &result) == nil && result.Sum >= 0 &&
					result.Sum <= int64(part.End-part.Start+1)*int64(part.End) {
					results <- outcome{node.id, result.Sum}
					return
				}
			}
			results <- outcome{}
		}()
	}
	var sum int64
	failed := false
	var used []string
	for range available {
		result := <-results
		failed = failed || result.id == ""
		if result.id != "" && !slices.Contains(used, result.id) {
			used = append(used, result.id)
		}
		sum += result.sum
	}
	if failed {
		return 0, nil, errors.New("one or more job parts could not run on a sharing worker")
	}
	slices.Sort(used)
	return sum, used, nil
}
