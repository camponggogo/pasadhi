package main

import (
	"bytes"
	"crypto/mlkem"
	"os"
	"path/filepath"
	"testing"
)

func TestVaultRejectsTamperingAndNeverOverwrites(t *testing.T) {
	key, err := mlkem.GenerateKey768()
	if err != nil {
		t.Fatal(err)
	}
	data := bytes.Repeat([]byte("PASADHI"), vaultChunk/2)
	var encrypted, decoded bytes.Buffer
	if err := vaultSeal(&encrypted, bytes.NewReader(data), key.EncapsulationKey().Bytes()); err != nil {
		t.Fatal(err)
	}
	artifact := encrypted.Bytes()
	if err := vaultOpen(&decoded, bytes.NewReader(artifact), key.Bytes()); err != nil || !bytes.Equal(decoded.Bytes(), data) {
		t.Fatalf("vault round-trip failed: %v", err)
	}
	changed := bytes.Clone(artifact)
	changed[len(changed)/2] ^= 1
	for _, invalid := range [][]byte{changed, artifact[:len(artifact)-1], append(bytes.Clone(artifact), 0)} {
		if err := vaultOpen(&bytes.Buffer{}, bytes.NewReader(invalid), key.Bytes()); err == nil {
			t.Fatal("altered or incomplete vault accepted")
		}
	}
	dir := t.TempDir()
	prefix := filepath.Join(dir, "key")
	if err := runVault("init", prefix, "", ""); err != nil {
		t.Fatal(err)
	}
	plain := filepath.Join(dir, "input")
	sealed := filepath.Join(dir, "report.psdi")
	restored := filepath.Join(dir, "restored")
	if err := os.WriteFile(plain, data, 0600); err != nil {
		t.Fatal(err)
	}
	if err := runVault("seal", prefix+".public", plain, filepath.Join(dir, "report.pv")); err == nil {
		t.Fatal("seal accepted a non-PSDX output filename")
	}
	if err := runVault("seal", prefix+".public", plain, sealed); err != nil {
		t.Fatal(err)
	}
	if err := runVault("open", prefix+".private", sealed, restored); err != nil {
		t.Fatal(err)
	}
	if result, err := os.ReadFile(restored); err != nil || !bytes.Equal(result, data) {
		t.Fatalf("PSDX round-trip failed: %v", err)
	}
	legacy := filepath.Join(dir, "source.pv")
	if err := os.Rename(sealed, legacy); err != nil {
		t.Fatal(err)
	}
	if err := runVault("open", prefix+".private", legacy, filepath.Join(dir, "legacy-restored")); err != nil {
		t.Fatalf("legacy file could not be reopened: %v", err)
	}
	if err := runVault("open", prefix+".private", legacy, plain); err == nil {
		t.Fatal("existing output overwritten")
	}
}
