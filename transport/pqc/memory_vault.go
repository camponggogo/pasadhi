package main

import (
	"bytes"
	"crypto/mlkem"
	"errors"
	"io"
	"os"
	"path/filepath"
)

const maxMemory = 1024 * 1024

type memoryBuffer struct{ bytes.Buffer }

func (b *memoryBuffer) Write(data []byte) (int, error) {
	if len(data) > maxMemory-b.Len() {
		return 0, errors.New("private memory exceeds size limit")
	}
	return b.Buffer.Write(data)
}

func memoryVault(mode, keyPath, path string) error {
	if keyPath == "" || path == "" {
		return errors.New("private memory requires a key and archive")
	}
	if mode == "memory-read" {
		in, err := os.Open(path)
		if err != nil {
			return err
		}
		defer in.Close()
		key, err := vaultReadKey(keyPath, mlkem.SeedSize)
		if err != nil {
			return err
		}
		defer clear(key)
		var plaintext memoryBuffer
		defer func() { clear(plaintext.Bytes()) }()
		if err := vaultOpen(&plaintext, in, key); err != nil {
			return err
		}
		_, err = os.Stdout.Write(plaintext.Bytes())
		return err
	}
	data, err := io.ReadAll(io.LimitReader(os.Stdin, maxMemory+1))
	if err != nil {
		return err
	}
	defer clear(data)
	if len(data) > maxMemory {
		return errors.New("private memory exceeds size limit")
	}
	key, err := vaultReadKey(keyPath, mlkem.EncapsulationKeySize768)
	if err != nil {
		return err
	}
	defer clear(key)
	temp, err := os.CreateTemp(filepath.Dir(path), ".memory-ciphertext-")
	if err != nil {
		return err
	}
	defer os.Remove(temp.Name())
	defer temp.Close()
	if err := vaultSeal(temp, bytes.NewReader(data), key); err != nil {
		return err
	}
	if err := temp.Sync(); err != nil {
		return err
	}
	if err := temp.Close(); err != nil {
		return err
	}
	return os.Rename(temp.Name(), path)
}
