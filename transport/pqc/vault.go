package main

import (
	"crypto/aes"
	"crypto/cipher"
	"crypto/hkdf"
	"crypto/mlkem"
	"crypto/sha256"
	"encoding/binary"
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"
)

const vaultMagic = "PASADHI-VAULT\x01"
const vaultChunk = 1024 * 1024

var vaultMode = flag.String("vault", "", "local vault operation: init, seal, open, pack or unpack")
var vaultKey = flag.String("key", "", "public key for seal; private key for open; path prefix for init")
var vaultInput = flag.String("input", "", "input file for seal or open")
var vaultOutput = flag.String("output", "", "new .psdi file for seal; new plaintext file for open")

func vaultAEAD(secret []byte) (cipher.AEAD, error) {
	key, err := hkdf.Key(sha256.New, secret, nil, "PASADHI vault v1 AES-256-GCM", 32)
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

func vaultReadKey(path string, size int) ([]byte, error) {
	f, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer f.Close()
	info, err := f.Stat()
	if err != nil || !info.Mode().IsRegular() || info.Size() != int64(size) {
		return nil, errors.New("wrong vault key type or size")
	}
	return io.ReadAll(io.LimitReader(f, int64(size+1)))
}

// vaultWrite publishes a complete file and never overwrites an existing one.
func vaultWrite(path string, write func(io.Writer) error) error {
	temp, err := os.CreateTemp(filepath.Dir(path), ".pasadhi-vault-")
	if err != nil {
		return err
	}
	defer os.Remove(temp.Name())
	defer temp.Close()
	if err := write(temp); err != nil {
		return err
	}
	if err := temp.Sync(); err != nil {
		return err
	}
	if err := temp.Close(); err != nil {
		return err
	}
	return os.Link(temp.Name(), path)
}

func vaultInit(prefix string) error {
	key, err := mlkem.GenerateKey768()
	if err != nil {
		return err
	}
	private, public := prefix+".private", prefix+".public"
	writeBytes := func(path string, data []byte) error {
		defer clear(data)
		return vaultWrite(path, func(out io.Writer) error {
			_, err := out.Write(data)
			return err
		})
	}
	if err := writeBytes(private, key.Bytes()); err != nil {
		return err
	}
	if err := writeBytes(public, key.EncapsulationKey().Bytes()); err != nil {
		os.Remove(private)
		return err
	}
	return nil
}

func associated(header []byte, index uint64, length uint32) []byte {
	hash := sha256.Sum256(header)
	result := append(hash[:], make([]byte, 12)...)
	binary.BigEndian.PutUint64(result[32:], index)
	binary.BigEndian.PutUint32(result[40:], length)
	return result
}

func vaultSeal(out io.Writer, in io.Reader, encoded []byte) error {
	pub, err := mlkem.NewEncapsulationKey768(encoded)
	if err != nil {
		return err
	}
	secret, ciphertext := pub.Encapsulate()
	defer clear(secret)
	aead, err := vaultAEAD(secret)
	if err != nil {
		return err
	}
	header := append([]byte(vaultMagic), ciphertext...)
	if _, err := out.Write(header); err != nil {
		return err
	}
	buf := make([]byte, vaultChunk)
	defer clear(buf)
	var size [4]byte
	for index := uint64(0); index < 1<<32; index++ {
		n, err := io.ReadFull(in, buf)
		if err != nil && err != io.EOF && err != io.ErrUnexpectedEOF {
			return err
		}
		binary.BigEndian.PutUint32(size[:], uint32(n))
		if _, err := out.Write(size[:]); err != nil {
			return err
		}
		if _, err := out.Write(aead.Seal(nil, nil, buf[:n], associated(header, index, uint32(n)))); err != nil {
			return err
		}
		if n == 0 {
			return nil
		}
	}
	return errors.New("vault exceeds record limit")
}

func vaultOpen(out io.Writer, in io.Reader, encoded []byte) error {
	private, err := mlkem.NewDecapsulationKey768(encoded)
	if err != nil {
		return err
	}
	header := make([]byte, len(vaultMagic)+mlkem.CiphertextSize768)
	if _, err := io.ReadFull(in, header); err != nil || string(header[:len(vaultMagic)]) != vaultMagic {
		return errors.New("invalid vault header")
	}
	secret, err := private.Decapsulate(header[len(vaultMagic):])
	if err != nil {
		return err
	}
	defer clear(secret)
	aead, err := vaultAEAD(secret)
	if err != nil {
		return err
	}
	var size [4]byte
	for index := uint64(0); index < 1<<32; index++ {
		if _, err := io.ReadFull(in, size[:]); err != nil {
			return errors.New("incomplete vault")
		}
		length := binary.BigEndian.Uint32(size[:])
		if length > vaultChunk {
			return errors.New("invalid vault record size")
		}
		record := make([]byte, int(length)+aead.Overhead())
		if _, err := io.ReadFull(in, record); err != nil {
			return errors.New("incomplete vault record")
		}
		data, err := aead.Open(record[:0], nil, record, associated(header, index, length))
		if err != nil {
			return errors.New("vault authentication failed")
		}
		if length == 0 {
			if n, err := in.Read(size[:1]); n != 0 || err != io.EOF {
				return errors.New("unexpected bytes after vault")
			}
			return nil
		}
		_, err = out.Write(data)
		clear(data)
		if err != nil {
			return err
		}
	}
	return errors.New("vault exceeds record limit")
}

func runVault(mode, keyPath, input, output string) error {
	if keyPath == "" {
		return errors.New("vault requires -key")
	}
	if mode == "memory-read" || mode == "memory-write" {
		return memoryVault(mode, keyPath, input)
	}
	if mode == "init" {
		return vaultInit(keyPath)
	}
	if mode == "pack" || mode == "unpack" {
		return runDirectoryVault(mode, keyPath, input, output)
	}
	var transform func(io.Writer, io.Reader, []byte) error
	var size int
	switch mode {
	case "seal":
		transform, size = vaultSeal, mlkem.EncapsulationKeySize768
	case "open":
		transform, size = vaultOpen, mlkem.SeedSize
	default:
		return fmt.Errorf("unsupported vault operation: %s", mode)
	}
	if input == "" || output == "" {
		return errors.New("vault conversion requires -input and -output")
	}
	if mode == "seal" && !strings.EqualFold(filepath.Ext(output), ".psdi") {
		return errors.New("vault seal requires a .psdi output filename")
	}
	key, err := vaultReadKey(keyPath, size)
	if err != nil {
		return err
	}
	defer clear(key)
	stream, err := os.Open(input)
	if err != nil {
		return err
	}
	defer stream.Close()
	if info, err := stream.Stat(); err != nil || !info.Mode().IsRegular() {
		return errors.New("vault input must be a regular file")
	}
	return vaultWrite(output, func(out io.Writer) error { return transform(out, stream, key) })
}
