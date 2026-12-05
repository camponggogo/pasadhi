package main

import (
	"context"
	"crypto/mlkem"
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func keyPair(t *testing.T) *mlkem.DecapsulationKey768 {
	t.Helper()
	key, err := mlkem.GenerateKey768()
	if err != nil {
		t.Fatal(err)
	}
	return key
}

func TestEnvelopeOnBothPQCLinks(t *testing.T) {
	roots, issue := testPKI(t)
	workerID, coordinatorID, clientID := "worker:disk", "coordinator:disk", "client:disk"
	workerCert, coordinatorCert, clientCert := issue(workerID), issue(coordinatorID), issue(clientID)
	workerPriv, coordinatorPriv, clientPriv := keyPair(t), keyPair(t), keyPair(t)
	workerKeys := &envelopeKeys{workerID, workerPriv, map[string]*mlkem.EncapsulationKey768{
		coordinatorID: coordinatorPriv.EncapsulationKey()}}
	coordinatorKeys := &envelopeKeys{coordinatorID, coordinatorPriv, map[string]*mlkem.EncapsulationKey768{
		workerID: workerPriv.EncapsulationKey(), clientID: clientPriv.EncapsulationKey()}}
	clientKeys := &envelopeKeys{clientID, clientPriv, map[string]*mlkem.EncapsulationKey768{
		coordinatorID: coordinatorPriv.EncapsulationKey()}}
	local := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		fmt.Fprint(w, `{"offered":{"cpu_cores":1}}`)
	}))
	defer local.Close()
	workerMux := http.NewServeMux()
	workerMux.Handle("/v1/resource", workerHandler(local.URL))
	workerMux.Handle("/v1/compute", computeWorker(local.URL, func() bool { return true }))
	worker := startTLS(t, policy(workerCert, roots, []string{coordinatorID}, true), envelopeServer(workerKeys, workerMux))
	workerSource, err := selectPeer(peer{workerID, worker.URL}, "worker", "/v1/resource", coordinatorCert, roots)
	if err != nil {
		t.Fatal(err)
	}
	workerSource, err = wrapSource(workerSource, coordinatorKeys)
	if err != nil {
		t.Fatal(err)
	}
	mux := http.NewServeMux()
	mux.Handle("/v1/fleet", fleetHandler([]source{workerSource}, coordinatorID, true))
	queue := newPrimeQueue([]source{workerSource})
	defer close(queue.inbox)
	mux.Handle("/v1/jobs", queue)
	mux.Handle("/v1/jobs/", queue)
	coordinator := startTLS(t, policy(coordinatorCert, roots, []string{clientID}, true), envelopeServer(coordinatorKeys, mux))
	client, err := selectPeer(peer{coordinatorID, coordinator.URL}, "coordinator", "/v1/fleet", clientCert, roots)
	if err != nil {
		t.Fatal(err)
	}
	plainTLS := outbound(policy(clientCert, roots, []string{coordinatorID}, false))
	if _, err := getJSON(context.Background(), plainTLS, client.endpoint, 4096); err == nil {
		t.Fatal("TLS-only traffic bypassed required envelope")
	}
	client, err = wrapSource(client, clientKeys)
	if err != nil {
		t.Fatal(err)
	}
	report, err := getJSON(context.Background(), client.client, client.endpoint, 4096)
	if err != nil || !strings.Contains(string(report), `"online":true`) {
		t.Fatalf("wrapped fleet failed: %s %v", report, err)
	}
	job, err := requestJSON(context.Background(), client.client, coordinator.URL+"/v1/jobs", []byte(`{"limit":10}`), 4096)
	if err != nil || !strings.Contains(string(job), "queued") {
		t.Fatalf("wrapped job failed: %s %v", job, err)
	}
	var reportJob jobReport
	if err := json.Unmarshal(job, &reportJob); err != nil {
		t.Fatal(err)
	}
	for deadline := time.Now().Add(3 * time.Second); reportJob.State != "done"; time.Sleep(10 * time.Millisecond) {
		if time.Now().After(deadline) || reportJob.State == "failed" {
			t.Fatalf("wrapped job did not finish: %+v", reportJob)
		}
		data, err := getJSON(context.Background(), client.client, coordinator.URL+"/v1/jobs/"+reportJob.ID, 4096)
		if err != nil || json.Unmarshal(data, &reportJob) != nil {
			t.Fatalf("wrapped result failed: %s %v", data, err)
		}
	}
	if reportJob.Sum != 17 {
		t.Fatalf("unexpected wrapped result: %+v", reportJob)
	}
	nonce := strings.Repeat("a", 32)
	stamp := fmt.Sprint(time.Now().Unix())
	path := "/v1/jobs"
	sealed, err := wrapPayload(coordinatorPriv.EncapsulationKey(), []byte(`{"limit":17}`),
		envelopeAAD(clientID, coordinatorID, http.MethodPost, path, nonce+":"+stamp, 0))
	if err != nil {
		t.Fatal(err)
	}
	for _, expected := range []int{http.StatusOK, http.StatusConflict} {
		req, err := http.NewRequest(http.MethodPost, coordinator.URL+path, strings.NewReader(string(sealed)))
		if err != nil {
			t.Fatal(err)
		}
		req.Header.Set("Content-Type", envelopeContentType)
		req.Header.Set(envelopeIDHeader, nonce)
		req.Header.Set(envelopeTimeHeader, stamp)
		response, err := plainTLS.Do(req)
		if err != nil {
			t.Fatal(err)
		}
		response.Body.Close()
		if response.StatusCode != expected {
			t.Fatalf("status %d, expected %d", response.StatusCode, expected)
		}
	}
}
