// sourceincidence streams original PBF way/node references for source review.
// It creates no graph, import, publication or source-admission record.
package main

import (
	"bytes"
	"compress/zlib"
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"io"
	"os"
	"os/signal"
	"runtime"
	"strconv"
	"syscall"
	"time"

	"google.golang.org/protobuf/encoding/protowire"
	"google.golang.org/protobuf/proto"
	pb "mapsservice.local/maps/internal/nativeosm/pb"
)

var malformed = errors.New("MALFORMED_PBF")

var runID = func() string {
	var id [16]byte
	if _, err := rand.Read(id[:]); err != nil {
		return "unavailable"
	}
	return hex.EncodeToString(id[:])
}()

type result struct {
	Ways      int64                      `json:"original_ways_scanned"`
	Incidence map[string]map[string]bool `json:"incidence"`
	SHA       string                     `json:"source_sha256"`
	Expanded  int64                      `json:"expanded_bytes"`
}

func fields(raw []byte, visit func(protowire.Number, protowire.Type, []byte, uint64) error) error {
	for len(raw) > 0 {
		number, kind, n := protowire.ConsumeTag(raw)
		if n < 0 || number < 1 {
			return malformed
		}
		raw = raw[n:]
		var value []byte
		var integer uint64
		switch kind {
		case protowire.BytesType:
			value, n = protowire.ConsumeBytes(raw)
		case protowire.VarintType:
			integer, n = protowire.ConsumeVarint(raw)
		default:
			n = protowire.ConsumeFieldValue(number, kind, raw)
		}
		if n < 0 || n > len(raw) {
			return malformed
		}
		if err := visit(number, kind, value, integer); err != nil {
			return err
		}
		raw = raw[n:]
	}
	return nil
}

func way(raw []byte, anchors map[int64][]string, out *result) error {
	var identity, ref int64
	matched := map[string]bool{}
	consume := func(delta uint64) error {
		difference := protowire.DecodeZigZag(delta)
		if (difference > 0 && ref > (1<<63-1)-difference) || (difference < 0 && ref < (-1<<63)-difference) {
			return malformed
		}
		ref += difference
		if ref <= 0 {
			return malformed
		}
		for _, seed := range anchors[ref] {
			matched[seed] = true
		}
		return nil
	}
	err := fields(raw, func(number protowire.Number, kind protowire.Type, packed []byte, integer uint64) error {
		switch number {
		case 1:
			if kind != protowire.VarintType || identity != 0 || integer == 0 || integer > 1<<63-1 {
				return malformed
			}
			identity = int64(integer)
		case 8:
			if kind == protowire.VarintType {
				return consume(integer)
			}
			if kind != protowire.BytesType {
				return malformed
			}
			for len(packed) > 0 {
				delta, n := protowire.ConsumeVarint(packed)
				if n < 0 {
					return malformed
				}
				if err := consume(delta); err != nil {
					return err
				}
				packed = packed[n:]
			}
		}
		return nil
	})
	if err != nil || identity == 0 {
		return malformed
	}
	for seed := range matched {
		out.Incidence[seed][strconv.FormatInt(identity, 10)] = true
		if len(out.Incidence[seed]) > 4096 {
			return errors.New("INCIDENCE_BUDGET")
		}
	}
	out.Ways++
	if out.Ways > 40000000 {
		return errors.New("WAY_BUDGET")
	}
	return nil
}

func primitive(ctx context.Context, raw []byte, anchors map[int64][]string, out *result) error {
	return fields(raw, func(number protowire.Number, kind protowire.Type, group []byte, _ uint64) error {
		if number != 2 {
			return nil
		}
		if kind != protowire.BytesType {
			return malformed
		}
		return fields(group, func(number protowire.Number, kind protowire.Type, data []byte, _ uint64) error {
			if number != 3 {
				return nil
			}
			if ctx.Err() != nil {
				return errors.New("CANCELLED_OR_TIME_BUDGET")
			}
			if kind != protowire.BytesType {
				return malformed
			}
			return way(data, anchors, out)
		})
	})
}

func scan(ctx context.Context, input io.Reader, anchors map[int64][]string, visitors ...func(context.Context, []byte, *result) error) (*result, error) {
	hash := sha256.New()
	r := io.TeeReader(io.LimitReader(input, (2<<30)+1), hash)
	out := &result{Incidence: map[string]map[string]bool{}}
	for _, seeds := range anchors {
		for _, seed := range seeds {
			out.Incidence[seed] = map[string]bool{}
		}
	}
	headerSeen := false
	for {
		if ctx.Err() != nil {
			return out, errors.New("CANCELLED_OR_TIME_BUDGET")
		}
		var size [4]byte
		_, err := io.ReadFull(r, size[:])
		if err == io.EOF {
			break
		}
		if err != nil {
			return out, malformed
		}
		n := binary.BigEndian.Uint32(size[:])
		if n == 0 || n > 64<<10 {
			return out, malformed
		}
		header := make([]byte, n)
		if _, err := io.ReadFull(r, header); err != nil {
			return out, malformed
		}
		var h pb.BlobHeader
		if proto.Unmarshal(header, &h) != nil || h.GetDatasize() < 1 || h.GetDatasize() > 32<<20 {
			return out, malformed
		}
		encoded := make([]byte, h.GetDatasize())
		if _, err := io.ReadFull(r, encoded); err != nil {
			return out, malformed
		}
		var blob pb.Blob
		if proto.Unmarshal(encoded, &blob) != nil {
			return out, malformed
		}
		raw := blob.GetRaw()
		if len(blob.GetZlibData()) > 0 {
			if len(raw) > 0 || blob.GetRawSize() < 1 || blob.GetRawSize() > 64<<20 {
				return out, malformed
			}
			decoder, err := zlib.NewReader(bytes.NewReader(blob.GetZlibData()))
			if err != nil {
				return out, malformed
			}
			raw, err = io.ReadAll(io.LimitReader(decoder, int64(blob.GetRawSize())+1))
			_ = decoder.Close()
			if err != nil || len(raw) != int(blob.GetRawSize()) {
				return out, malformed
			}
		} else if len(raw) == 0 || len(raw) > 64<<20 {
			return out, malformed
		}
		out.Expanded += int64(len(raw))
		if out.Expanded > 64<<30 {
			return out, errors.New("EXPANSION_BUDGET")
		}
		switch h.GetType() {
		case "OSMHeader":
			if headerSeen {
				return out, malformed
			}
			headerSeen = true
		case "OSMData":
			if !headerSeen {
				return out, malformed
			}
			visit := func(data []byte) error { return primitive(ctx, data, anchors, out) }
			if len(visitors) > 0 {
				visit = func(data []byte) error { return visitors[0](ctx, data, out) }
			}
			if err := visit(raw); err != nil {
				return out, err
			}
		default:
			return out, malformed
		}
	}
	if !headerSeen {
		return out, malformed
	}
	out.SHA = hex.EncodeToString(hash.Sum(nil))
	return out, nil
}

func execute() int {
	started := time.Now()
	flags := flag.NewFlagSet("sourceincidence", flag.ContinueOnError)
	flags.SetOutput(io.Discard)
	var path, expected, anchorPath string
	var region bool
	flags.StringVar(&path, "source", "", "read-only original PBF")
	flags.StringVar(&expected, "source-sha256", "", "exact source digest")
	flags.StringVar(&anchorPath, "anchors", "", "bounded original node-to-seed map")
	flags.BoolVar(&region, "island-components", false, "bounded source component review in the recorded Andaman window")
	fail := func(code string) int {
		_ = json.NewEncoder(os.Stdout).Encode(map[string]any{"operation": "source_way_incidence", "stage": "scan", "run_id": runID, "status": "failed", "error_kind": code, "elapsed_seconds": time.Since(started).Seconds()})
		return 1
	}
	if flags.Parse(os.Args[1:]) != nil || flags.NArg() != 0 || len(expected) != 64 {
		return fail("INVALID_ARGUMENT")
	}
	if region {
		return executeRegion(path, expected, started)
	}
	anchorFile, err := os.Open(anchorPath)
	if err != nil {
		return fail("ANCHORS_UNAVAILABLE")
	}
	defer anchorFile.Close()
	var serialized map[string][]string
	decoder := json.NewDecoder(io.LimitReader(anchorFile, 2<<20))
	if decoder.Decode(&serialized) != nil || len(serialized) == 0 || len(serialized) > 20000 {
		return fail("INVALID_ANCHORS")
	}
	anchors := map[int64][]string{}
	for key, seeds := range serialized {
		id, err := strconv.ParseInt(key, 10, 64)
		if err != nil || id <= 0 || len(seeds) == 0 || len(seeds) > 128 {
			return fail("INVALID_ANCHORS")
		}
		for _, seed := range seeds {
			if value, err := strconv.ParseInt(seed, 10, 64); err != nil || value <= 0 {
				return fail("INVALID_ANCHORS")
			}
		}
		anchors[id] = seeds
	}
	info, err := os.Lstat(path)
	if err != nil || !info.Mode().IsRegular() || info.Size() > 2<<30 {
		return fail("SOURCE_UNAVAILABLE")
	}
	file, err := os.Open(path)
	if err != nil {
		return fail("SOURCE_UNAVAILABLE")
	}
	defer file.Close()
	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer cancel()
	ctx, cancelTime := context.WithTimeout(ctx, 90*time.Second)
	defer cancelTime()
	result, err := scan(ctx, file, anchors)
	if err != nil {
		return fail(err.Error())
	}
	after, err := file.Stat()
	if err != nil || !os.SameFile(info, after) || info.Size() != after.Size() || !info.ModTime().Equal(after.ModTime()) || result.SHA != expected {
		return fail("SOURCE_CHANGED")
	}
	var usage syscall.Rusage
	_ = syscall.Getrusage(syscall.RUSAGE_SELF, &usage)
	peak := usage.Maxrss
	if runtime.GOOS != "darwin" {
		peak *= 1024
	}
	if peak > 1<<30 {
		return fail("SOURCE_MEMORY_BUDGET")
	}
	_ = json.NewEncoder(os.Stdout).Encode(map[string]any{"status": "passed_complete_original_way_incidence", "operation": "source_way_incidence", "stage": "complete", "run_id": runID, "error_kind": "none", "result": result, "peak_rss_bytes": peak, "elapsed_seconds": time.Since(started).Seconds()})
	return 0
}

func main() { os.Exit(execute()) }
