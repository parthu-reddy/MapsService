package releases

import (
	"crypto/sha256"
	"maps"
	"sync"
)

type parsedEntry[T any] struct {
	raw   string
	value T
}

// Only validated syntax is memoized. Live database row state and bytes are
// always reread and hashed by the caller. Exact bytes also guard key equality.
// Values never escape without cloning all mutable maps.
type parsedCache[T any] struct {
	mu     sync.Mutex
	limit  int
	values map[[32]byte]parsedEntry[T]
	order  [][32]byte
}

func (c *parsedCache[T]) decode(raw []byte, parse func([]byte) (T, error), clone func(T) T) (T, error) {
	var zero T
	if len(raw) == 0 || len(raw) > MaxManifestBytes {
		return zero, ErrInput
	}
	key := sha256.Sum256(raw)
	c.mu.Lock()
	item, ok := c.values[key]
	c.mu.Unlock()
	if ok && item.raw == string(raw) {
		return clone(item.value), nil
	}
	value, err := parse(raw)
	if err != nil {
		return zero, err
	}
	retained := parsedEntry[T]{raw: string(raw), value: clone(value)}
	c.mu.Lock()
	if c.values == nil {
		c.values = make(map[[32]byte]parsedEntry[T])
	}
	if _, exists := c.values[key]; !exists {
		if len(c.order) == c.limit {
			delete(c.values, c.order[0])
			c.order = c.order[1:]
		}
		c.order = append(c.order, key)
	}
	c.values[key] = retained
	c.mu.Unlock()
	return value, nil
}

var parsedManifests = parsedCache[Manifest]{limit: 16}
var parsedArtifacts = parsedCache[Artifact]{limit: 256}

func cloneManifest(m Manifest) Manifest { m.Components = maps.Clone(m.Components); return m }
func cloneArtifact(a Artifact) Artifact { a.Requires = maps.Clone(a.Requires); return a }
