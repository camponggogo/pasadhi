package main

import (
	"bytes"
	"os"
	"path/filepath"
	"testing"
)

func TestDirectoryVaultConcealsNamesAndRejectsDamagedContainer(t *testing.T) {
	dir := t.TempDir()
	key := filepath.Join(dir, "key")
	if err := runVault("init", key, "", ""); err != nil {
		t.Fatal(err)
	}
	source := filepath.Join(dir, "source")
	nested := filepath.Join(source, "private-subfolder")
	if err := os.MkdirAll(nested, 0700); err != nil {
		t.Fatal(err)
	}
	payload := bytes.Repeat([]byte("confidential thread"), vaultChunk/9)
	if err := os.WriteFile(filepath.Join(nested, "restricted.txt"), payload, 0600); err != nil {
		t.Fatal(err)
	}
	container := filepath.Join(dir, "folder.psdi")
	if err := runVault("pack", key+".public", source, container); err != nil {
		t.Fatal(err)
	}
	ciphertext, err := os.ReadFile(container)
	if err != nil {
		t.Fatal(err)
	}
	for _, secret := range []string{"private-subfolder", "restricted.txt", "confidential thread", directoryMagic} {
		if bytes.Contains(ciphertext, []byte(secret)) {
			t.Fatal("plaintext metadata or data in PSDX")
		}
	}
	legacyName := filepath.Join(dir, "legacy.psdx")
	if err := os.WriteFile(legacyName, ciphertext, 0600); err != nil {
		t.Fatal(err)
	}
	if err := runVault("pack", key+".public", source, filepath.Join(dir, "new.psdx")); err == nil {
		t.Fatal("packer accepted the retired output suffix")
	}
	target := filepath.Join(dir, "restore")
	if err := runVault("unpack", key+".private", legacyName, target); err != nil {
		t.Fatal(err)
	}
	result, err := os.ReadFile(filepath.Join(target, "private-subfolder", "restricted.txt"))
	if err != nil || !bytes.Equal(result, payload) {
		t.Fatalf("directory PSDX restore failed: %v", err)
	}
	if err := runVault("unpack", key+".private", container, target); err == nil {
		t.Fatal("restore accepted an existing destination")
	}
	corrupt := filepath.Join(dir, "corrupt.psdi")
	if err := os.WriteFile(corrupt, ciphertext[:len(ciphertext)-5], 0600); err != nil {
		t.Fatal(err)
	}
	failedTarget := filepath.Join(dir, "failed")
	if err := runVault("unpack", key+".private", corrupt, failedTarget); err == nil {
		t.Fatal("truncated PSDX accepted")
	}
	if _, err := os.Stat(failedTarget); !os.IsNotExist(err) {
		t.Fatal("unauthenticated directory published")
	}
}
