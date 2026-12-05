package main

import (
	"bytes"
	"crypto/aes"
	"crypto/cipher"
	"crypto/hkdf"
	"crypto/mlkem"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"strconv"
	"strings"
	"sync"
	"time"
)

const envelopeContentType = "application/vnd.pasadhi.envelope.v1"
const envelopeIDHeader = "X-Pasadhi-Envelope-ID"
const envelopeTimeHeader = "X-Pasadhi-Envelope-Time"
const maxEnvelopeBody = 2 * 1024 * 1024

type envelopeKeys struct {
	id      string
	private *mlkem.DecapsulationKey768
	peers   map[string]*mlkem.EncapsulationKey768
}

func loadEnvelope(cfg config) (*envelopeKeys, error) {
	if cfg.EnvelopePrivate == "" && len(cfg.EnvelopePeers) == 0 {
		return nil, nil
	}
	if cfg.EnvelopePrivate == "" || len(cfg.EnvelopePeers) == 0 {
		return nil, errors.New("envelope requires a private key and explicit peer public keys")
	}
	raw, err := vaultReadKey(cfg.EnvelopePrivate, mlkem.SeedSize)
	if err != nil {
		return nil, err
	}
	defer clear(raw)
	private, err := mlkem.NewDecapsulationKey768(raw)
	if err != nil {
		return nil, err
	}
	keys := &envelopeKeys{cfg.ID, private, make(map[string]*mlkem.EncapsulationKey768)}
	for id, path := range cfg.EnvelopePeers {
		if !validID.MatchString(id) || id == cfg.ID {
			return nil, errors.New("invalid envelope peer identity")
		}
		raw, err := vaultReadKey(path, mlkem.EncapsulationKeySize768)
		if err != nil {
			return nil, err
		}
		pub, err := mlkem.NewEncapsulationKey768(raw)
		if err != nil {
			return nil, err
		}
		keys.peers[id] = pub
	}
	return keys, nil
}

func envelopeCipher(secret, encapsulated []byte) (cipher.AEAD, error) {
	salt := sha256.Sum256(encapsulated)
	key, err := hkdf.Key(sha256.New, secret, salt[:], "PASADHI payload envelope v1", 32)
	if err != nil {
		return nil, err
	}
	defer clear(key)
	block, err := aes.NewCipher(key)
	if err != nil {
		return nil, err
	}
	return cipher.NewGCMWithRandomNonce(block)
}

func wrapPayload(public *mlkem.EncapsulationKey768, body, aad []byte) ([]byte, error) {
	secret, capsule := public.Encapsulate()
	defer clear(secret)
	aead, err := envelopeCipher(secret, capsule)
	if err != nil {
		return nil, err
	}
	return aead.Seal(capsule, nil, body, aad), nil
}

func unwrapPayload(private *mlkem.DecapsulationKey768, sealed, aad []byte) ([]byte, error) {
	if len(sealed) < mlkem.CiphertextSize768 {
		return nil, errors.New("invalid envelope")
	}
	capsule := sealed[:mlkem.CiphertextSize768]
	secret, err := private.Decapsulate(capsule)
	if err != nil {
		return nil, err
	}
	defer clear(secret)
	aead, err := envelopeCipher(secret, capsule)
	if err != nil {
		return nil, err
	}
	return aead.Open(nil, nil, sealed[mlkem.CiphertextSize768:], aad)
}

func envelopeAAD(sender, recipient, method, path, nonce string, status int) []byte {
	return []byte(strings.Join([]string{
		"pasadhi.envelope.v1", sender, recipient, method, path, nonce, strconv.Itoa(status),
	}, "\x00"))
}

func readEnvelopeBody(body io.ReadCloser, limit int64) ([]byte, error) {
	defer body.Close()
	data, err := io.ReadAll(io.LimitReader(body, limit+1))
	if err != nil || int64(len(data)) > limit {
		return nil, errors.New("missing or oversized envelope body")
	}
	return data, nil
}

type envelopeTransport struct {
	base http.RoundTripper
	keys *envelopeKeys
	peer string
}

func (transport envelopeTransport) RoundTrip(req *http.Request) (*http.Response, error) {
	keys, peer := transport.keys, transport.peer
	idBytes := make([]byte, 16)
	rand.Read(idBytes)
	id := hex.EncodeToString(idBytes)
	stamp := strconv.FormatInt(time.Now().Unix(), 10)
	transaction := id + ":" + stamp
	request := req.Clone(req.Context())
	request.Header.Set(envelopeIDHeader, id)
	request.Header.Set(envelopeTimeHeader, stamp)
	// Wrap even an empty request so an envelope-enabled server can detect a
	// client without the peer key before serving data.
	var plaintext []byte
	var err error
	if req.Body != nil {
		plaintext, err = readEnvelopeBody(req.Body, 4096)
		if err != nil {
			return nil, err
		}
	}
	path := req.URL.RequestURI()
	sealed, err := wrapPayload(keys.peers[peer], plaintext, envelopeAAD(keys.id, peer, req.Method, path, transaction, 0))
	if err != nil {
		return nil, err
	}
	request.Body = io.NopCloser(bytes.NewReader(sealed))
	request.GetBody = nil
	request.ContentLength = int64(len(sealed))
	request.Header.Set("Content-Type", envelopeContentType)
	response, err := transport.base.RoundTrip(request)
	if err != nil {
		return nil, err
	}
	if response.Header.Get("Content-Type") != envelopeContentType || response.Header.Get(envelopeIDHeader) != id {
		response.Body.Close()
		return nil, errors.New("peer refused the required payload envelope")
	}
	sealed, err = readEnvelopeBody(response.Body, maxEnvelopeBody)
	if err != nil {
		return nil, err
	}
	plaintext, err = unwrapPayload(keys.private, sealed, envelopeAAD(peer, keys.id, req.Method, path, transaction, response.StatusCode))
	if err != nil {
		return nil, errors.New("invalid response envelope")
	}
	response.Body = io.NopCloser(bytes.NewReader(plaintext))
	response.ContentLength = int64(len(plaintext))
	response.Header.Set("Content-Type", "application/json")
	response.Header.Set("Content-Length", strconv.Itoa(len(plaintext)))
	return response, nil
}

func wrapSource(endpoint source, keys *envelopeKeys) (source, error) {
	if keys != nil {
		if keys.peers[endpoint.id] == nil {
			return source{}, errors.New("missing envelope public key for " + endpoint.id)
		}
		endpoint.client.Transport = envelopeTransport{endpoint.client.Transport, keys, endpoint.id}
	}
	return endpoint, nil
}

func envelopeServer(keys *envelopeKeys, next http.Handler) http.Handler {
	if keys == nil {
		return next
	}
	var replayLock sync.Mutex
	recent := make(map[string]int64)
	take := func(peer, id string, now, expires int64) bool {
		replayLock.Lock()
		defer replayLock.Unlock()
		for key, until := range recent {
			if now > until {
				delete(recent, key)
			}
		}
		key := peer + "/" + id
		if _, seen := recent[key]; seen || len(recent) >= 2048 {
			return false
		}
		recent[key] = expires
		return true
	}
	return http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
		if req.TLS == nil || len(req.TLS.PeerCertificates) == 0 {
			http.Error(w, "peer certificate required", http.StatusForbidden)
			return
		}
		peer := identity(req.TLS.PeerCertificates[0])
		pub := keys.peers[peer]
		id := req.Header.Get(envelopeIDHeader)
		stamp := req.Header.Get(envelopeTimeHeader)
		sent, parseErr := strconv.ParseInt(stamp, 10, 64)
		now := time.Now().Unix()
		if pub == nil || !validJobID.MatchString(id) || req.Header.Get("Content-Type") != envelopeContentType ||
			parseErr != nil || sent < now-120 || sent > now+120 {
			http.Error(w, "payload envelope required", http.StatusForbidden)
			return
		}
		sealed, err := readEnvelopeBody(req.Body, 8192)
		if err != nil {
			http.Error(w, "invalid envelope", http.StatusBadRequest)
			return
		}
		path := req.URL.RequestURI()
		transaction := id + ":" + stamp
		plaintext, err := unwrapPayload(keys.private, sealed, envelopeAAD(peer, keys.id, req.Method, path, transaction, 0))
		if err != nil || (req.Method == http.MethodGet && len(plaintext) != 0) {
			http.Error(w, "invalid envelope", http.StatusBadRequest)
			return
		}
		if req.Method != http.MethodGet && !take(peer, id, now, sent+120) {
			http.Error(w, "duplicate request or envelope capacity exhausted", http.StatusConflict)
			return
		}
		req.Body = io.NopCloser(bytes.NewReader(plaintext))
		req.ContentLength = int64(len(plaintext))
		req.Header.Set("Content-Type", "application/json")
		captured := httptest.NewRecorder()
		next.ServeHTTP(captured, req)
		if captured.Body.Len() > maxEnvelopeBody-4096 {
			http.Error(w, "response exceeds envelope limit", http.StatusInternalServerError)
			return
		}
		out, err := wrapPayload(pub, captured.Body.Bytes(), envelopeAAD(keys.id, peer, req.Method, path, transaction, captured.Code))
		if err != nil {
			http.Error(w, "could not seal response", http.StatusInternalServerError)
			return
		}
		w.Header().Set("Content-Type", envelopeContentType)
		w.Header().Set(envelopeIDHeader, id)
		w.Header().Set("Cache-Control", "no-store")
		w.WriteHeader(captured.Code)
		w.Write(out)
	})
}
