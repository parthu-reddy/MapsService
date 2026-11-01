// Package backupobject authenticates bounded operator-owned backup objects.
// It does not grant database admission, key authority or protected-serving recovery.
package backupobject

import (
	"crypto/aes"
	"crypto/cipher"
	"crypto/rand"
	"encoding/binary"
	"errors"
	"io"
)

const Chunk = 1 << 20
const MaxObject = 256 << 20

var ErrObject = errors.New("backup object rejected")

func aead(key []byte, context string) (cipher.AEAD, error) {
	if len(key) != 32 || len(context) < 1 || len(context) > 128 {
		return nil, ErrObject
	}
	b, e := aes.NewCipher(key)
	if e != nil {
		return nil, ErrObject
	}
	return cipher.NewGCMWithRandomNonce(b)
}

func associated(header []byte, context string, index uint64, frame []byte) []byte {
	b := append([]byte(nil), header...)
	b = append(b, byte(len(context)))
	b = append(b, context...)
	b = binary.BigEndian.AppendUint64(b, index)
	return append(b, frame...)
}

func Seal(r io.Reader, w io.Writer, key []byte, context string) error {
	g, e := aead(key, context)
	if e != nil {
		return e
	}
	header := append([]byte("MAPSBK1\x00"), make([]byte, 16)...)
	if _, e = rand.Read(header[8:]); e != nil {
		return ErrObject
	}
	if _, e = w.Write(header); e != nil {
		return ErrObject
	}
	buffer := make([]byte, Chunk)
	total := 0
	for index := uint64(0); ; index++ {
		n, err := io.ReadFull(r, buffer)
		if err != nil && err != io.EOF && err != io.ErrUnexpectedEOF {
			return ErrObject
		}
		total += n
		if total > MaxObject {
			return ErrObject
		}
		frame := binary.BigEndian.AppendUint32(nil, uint32(n))
		frame = append(frame, 0)
		if n == 0 {
			frame[4] = 1
		}
		sealed := g.Seal(nil, nil, buffer[:n], associated(header, context, index, frame))
		if _, e = w.Write(frame); e != nil {
			return ErrObject
		}
		if _, e = w.Write(sealed); e != nil {
			return ErrObject
		}
		if n == 0 {
			return nil
		}
	}
}

func Open(r io.Reader, w io.Writer, key []byte, context string) error {
	g, e := aead(key, context)
	if e != nil {
		return e
	}
	header := make([]byte, 24)
	if _, e = io.ReadFull(r, header); e != nil || string(header[:8]) != "MAPSBK1\x00" {
		return ErrObject
	}
	total := 0
	for index := uint64(0); ; index++ {
		frame := make([]byte, 5)
		if _, e = io.ReadFull(r, frame); e != nil {
			return ErrObject
		}
		n := int(binary.BigEndian.Uint32(frame))
		total += n
		if n > Chunk || total > MaxObject || frame[4] > 1 || (frame[4] == 1) != (n == 0) {
			return ErrObject
		}
		sealed := make([]byte, n+g.Overhead())
		if _, e = io.ReadFull(r, sealed); e != nil {
			return ErrObject
		}
		plain, err := g.Open(nil, nil, sealed, associated(header, context, index, frame))
		if err != nil {
			return ErrObject
		}
		if n == 0 {
			var extra [1]byte
			if _, err = io.ReadFull(r, extra[:]); err != io.EOF {
				return ErrObject
			}
			return nil
		}
		if _, e = w.Write(plain); e != nil {
			return ErrObject
		}
	}
}
