package main

import (
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"
)

func TestPrimeQueueTLSAndWorkerSharing(t *testing.T) {
	roots, issue := testPKI(t)
	coordinator, alice, bob := issue("coordinator:main"), issue("client:alice"), issue("client:bob")
	var workers []source
	for i, cpu := range []int{1, 2, 0} {
		id := fmt.Sprintf("worker:w%d", i)
		local := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			fmt.Fprintf(w, `{"offered":{"cpu_cores":%d}}`, cpu)
		}))
		t.Cleanup(local.Close)
		mux := http.NewServeMux()
		mux.Handle("/v1/resource", workerHandler(local.URL))
		mux.Handle("/v1/compute", computeWorker(local.URL, func() bool { return cpu > 0 }))
		node := startTLS(t, policy(issue(id), roots, []string{"coordinator:main"}, true), mux)
		peer, err := selectPeer(peer{id, node.URL}, "worker", "/v1/resource", coordinator, roots)
		if err != nil {
			t.Fatal(err)
		}
		workers = append(workers, peer)
	}
	queue := newPrimeQueue(workers)
	t.Cleanup(func() { close(queue.inbox) })
	server := startTLS(t, policy(coordinator, roots, []string{"client:alice", "client:bob"}, true), queue)
	makeClient := func(certID string) *http.Client {
		cert := alice
		if certID == "bob" {
			cert = bob
		}
		return outbound(policy(cert, roots, []string{"coordinator:main"}, false))
	}
	ctx := context.Background()
	client := makeClient("alice")
	if _, err := requestJSON(ctx, client, server.URL+"/v1/jobs", []byte(`{"limit":100001}`), 4096); err == nil {
		t.Fatal("oversized job accepted")
	}
	body, err := requestJSON(ctx, client, server.URL+"/v1/jobs", []byte(`{"limit":10000}`), 4096)
	var queued jobReport
	if err != nil || json.Unmarshal(body, &queued) != nil || !validJobID.MatchString(queued.ID) {
		t.Fatalf("queue submission failed: %s %v", body, err)
	}
	path := server.URL + "/v1/jobs/" + queued.ID
	if _, err := getJSON(ctx, makeClient("bob"), path, 4096); err == nil {
		t.Fatal("another client read Alice's job")
	}
	if _, err := requestJSON(ctx, client, server.URL+"/api/admin", []byte(`{}`), 4096); err == nil {
		t.Fatal("unrecognized API accepted")
	}
	for until := time.Now().Add(5 * time.Second); time.Now().Before(until); time.Sleep(20 * time.Millisecond) {
		body, err := getJSON(ctx, client, path, 4096)
		var result jobReport
		if err != nil || json.Unmarshal(body, &result) != nil {
			t.Fatalf("status failed: %s %v", body, err)
		}
		if result.State == "failed" {
			t.Fatal(result.Error)
		}
		if result.State == "done" {
			if result.Sum != 5736396 || len(result.Workers) != 2 ||
				result.Workers[0] != "worker:w0" || result.Workers[1] != "worker:w1" {
				t.Fatalf("unexpected result: %+v", result)
			}
			return
		}
	}
	t.Fatal("job never finished")
}

func TestComputePrimeRangeFallbackAndRustDelegation(t *testing.T) {
	sum, ok := computePrimeRange(context.Background(), 2, 10000)
	if !ok || sum != 5736396 {
		t.Fatalf("unexpected prime sum: %d ok=%v", sum, ok)
	}
	// Missing/nonexistent PASADHI_CORE_BINARY must safely fall back to Go compute.
	t.Setenv("PASADHI_CORE_BINARY", "/nonexistent/pasadhi-core")
	sum2, ok2 := computePrimeRange(context.Background(), 2, 100)
	if !ok2 || sum2 != 1060 {
		t.Fatalf("fallback failed: %d ok=%v", sum2, ok2)
	}
}
