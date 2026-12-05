package main

import (
	"crypto/mlkem"
	"encoding/binary"
	"errors"
	"io"
	"io/fs"
	"os"
	"path/filepath"
	"strings"
)

const directoryMagic = "PSDX-DIRECTORY\x01"
const maxDirectoryEntries = 1000000
const maxEntryName = 4096

func streamThrough(produce func(io.Writer) error, consume func(io.Reader) error) error {
	reader, writer := io.Pipe()
	done := make(chan error, 1)
	go func() {
		err := produce(writer)
		writer.CloseWithError(err)
		done <- err
	}()
	err := consume(reader)
	reader.CloseWithError(err)
	producerErr := <-done
	if err != nil {
		return err
	}
	return producerErr
}

func validEntryPath(name string) bool {
	if name == "." || !fs.ValidPath(name) || len(name) > maxEntryName ||
		strings.ContainsAny(name, "\\:\x00") || !filepath.IsLocal(filepath.FromSlash(name)) {
		return false
	}
	for _, part := range strings.Split(name, "/") {
		if strings.TrimRight(part, " .") != part {
			return false
		}
	}
	return true
}

func produceDirectory(out io.Writer, root *os.Root) error {
	if _, err := io.WriteString(out, directoryMagic); err != nil {
		return err
	}
	count := 0
	err := fs.WalkDir(root.FS(), ".", func(name string, entry fs.DirEntry, err error) error {
		if err != nil || name == "." {
			return err
		}
		count++
		if !validEntryPath(name) || count > maxDirectoryEntries {
			return errors.New("unsupported PSDX entry path or count")
		}
		info, err := entry.Info()
		if err != nil {
			return err
		}
		var record [11]byte
		switch {
		case info.IsDir():
			record[0] = 1
		case info.Mode().IsRegular():
			record[0] = 2
			binary.BigEndian.PutUint64(record[3:], uint64(info.Size()))
		default:
			return errors.New("PSDX accepts regular files and directories only")
		}
		binary.BigEndian.PutUint16(record[1:], uint16(len(name)))
		if _, err := out.Write(record[:]); err != nil {
			return err
		}
		if _, err := io.WriteString(out, name); err != nil {
			return err
		}
		if record[0] == 1 {
			return nil
		}
		local := filepath.FromSlash(name)
		file, err := root.Open(local)
		if err != nil {
			return err
		}
		defer file.Close()
		opened, err := file.Stat()
		if err != nil || !os.SameFile(info, opened) || !opened.Mode().IsRegular() {
			return errors.New("source entry changed while packing")
		}
		if _, err := io.CopyN(out, file, info.Size()); err != nil {
			return err
		}
		after, err := file.Stat()
		if err != nil || after.Size() != info.Size() || !after.ModTime().Equal(info.ModTime()) {
			return errors.New("source file changed while packing")
		}
		return nil
	})
	if err != nil {
		return err
	}
	_, err = out.Write([]byte{0})
	return err
}

func restoreDirectory(in io.Reader, root *os.Root) error {
	header := make([]byte, len(directoryMagic))
	if _, err := io.ReadFull(in, header); err != nil || string(header) != directoryMagic {
		return errors.New("not a PSDX directory container")
	}
	var record [11]byte
	for count := 0; count <= maxDirectoryEntries; count++ {
		if _, err := io.ReadFull(in, record[:1]); err != nil {
			return errors.New("incomplete PSDX directory")
		}
		if record[0] == 0 {
			if n, err := in.Read(record[:1]); n != 0 || err != io.EOF {
				return errors.New("unexpected or unauthenticated directory trailer")
			}
			return nil
		}
		if count == maxDirectoryEntries || (record[0] != 1 && record[0] != 2) {
			return errors.New("invalid PSDX entry type or count")
		}
		if _, err := io.ReadFull(in, record[1:]); err != nil {
			return err
		}
		length := binary.BigEndian.Uint16(record[1:])
		size := binary.BigEndian.Uint64(record[3:])
		if length == 0 || length > maxEntryName || size > (1<<63)-1 || (record[0] == 1 && size != 0) {
			return errors.New("invalid PSDX entry bounds")
		}
		name := make([]byte, length)
		if _, err := io.ReadFull(in, name); err != nil {
			return err
		}
		if !validEntryPath(string(name)) {
			return errors.New("unsafe PSDX restore path")
		}
		local := filepath.FromSlash(string(name))
		if record[0] == 1 {
			if err := root.Mkdir(local, 0700); err != nil {
				return err
			}
			continue
		}
		file, err := root.OpenFile(local, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
		if err != nil {
			return err
		}
		_, err = io.CopyN(file, in, int64(size))
		if err == nil {
			err = file.Sync()
		}
		closeErr := file.Close()
		if err != nil || closeErr != nil {
			return errors.Join(err, closeErr)
		}
	}
	return errors.New("PSDX entry limit exceeded")
}

func packVault(input, output string, public []byte) error {
	rootName, err := filepath.EvalSymlinks(input)
	if err != nil {
		return err
	}
	rootName, err = filepath.Abs(rootName)
	if err != nil {
		return err
	}
	parent, err := filepath.EvalSymlinks(filepath.Dir(output))
	if err != nil {
		return err
	}
	parent, err = filepath.Abs(parent)
	if err != nil {
		return err
	}
	if rel, err := filepath.Rel(rootName, parent); err == nil && rel != ".." &&
		!strings.HasPrefix(rel, ".."+string(filepath.Separator)) {
		return errors.New("write the PSDX container outside the source directory")
	}
	root, err := os.OpenRoot(rootName)
	if err != nil {
		return err
	}
	defer root.Close()
	return vaultWrite(output, func(out io.Writer) error {
		return streamThrough(func(w io.Writer) error { return produceDirectory(w, root) },
			func(r io.Reader) error { return vaultSeal(out, r, public) })
	})
}

func unpackVault(input, output string, private []byte) error {
	if _, err := os.Lstat(output); !errors.Is(err, os.ErrNotExist) {
		return errors.New("restore destination must be a new directory")
	}
	file, err := os.Open(input)
	if err != nil {
		return err
	}
	defer file.Close()
	if info, err := file.Stat(); err != nil || !info.Mode().IsRegular() {
		return errors.New("PSDX input must be a regular file")
	}
	temp, err := os.MkdirTemp(filepath.Dir(output), ".pasadhi-restore-")
	if err != nil {
		return err
	}
	defer os.RemoveAll(temp)
	root, err := os.OpenRoot(temp)
	if err != nil {
		return err
	}
	restoreErr := streamThrough(func(w io.Writer) error { return vaultOpen(w, file, private) },
		func(r io.Reader) error { return restoreDirectory(r, root) })
	if err := errors.Join(restoreErr, root.Close()); err != nil {
		return err
	}
	if _, err := os.Lstat(output); !errors.Is(err, os.ErrNotExist) {
		return errors.New("restore destination already exists")
	}
	return os.Rename(temp, output)
}

func runDirectoryVault(mode, keyPath, input, output string) error {
	if input == "" || output == "" {
		return errors.New("vault conversion requires -input and -output")
	}
	size := mlkem.SeedSize
	if mode == "pack" {
		if !strings.EqualFold(filepath.Ext(output), ".psdx") {
			return errors.New("vault pack requires a .psdx output filename")
		}
		size = mlkem.EncapsulationKeySize768
	}
	key, err := vaultReadKey(keyPath, size)
	if err != nil {
		return err
	}
	defer clear(key)
	if mode == "pack" {
		return packVault(input, output, key)
	}
	return unpackVault(input, output, key)
}
