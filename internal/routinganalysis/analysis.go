// Package routinganalysis contains bounded analysis algorithms. It owns no
// engine, release pointer, network access, account state or durable road binding.
package routinganalysis

import (
	"context"
	"errors"
	"math"
)

const (
	MatrixLimit          = 25
	TraceLimit           = 5000
	StopLimit            = 10
	ContourLimit         = 4
	PolygonVertexLimit   = 4000
	ElevationVertexLimit = 1000
	ElevationSampleLimit = 5000
	ElevationLengthLimit = 100000.0
)

var ErrInput = errors.New("INVALID_ANALYSIS_INPUT")
var ErrNoOrder = errors.New("NO_COMPLETE_STOP_ORDER")

// Order solves an occurrence-indexed, directed, static, additive time matrix.
// The start is occurrence zero. Open routes also fix the final occurrence;
// round trips append occurrence zero. Null costs are unreachable, never zero.
// This is not a fleet/time-window/capacity solver or an elapsed-time ETA model.
func Order(ctx context.Context, costs [][]*float64, policy string) ([]int, error) {
	n := len(costs)
	if n < 2 || n > StopLimit || policy != "fixed_start_fixed_end" && policy != "fixed_start_roundtrip" {
		return nil, ErrInput
	}
	for _, row := range costs {
		if len(row) != n {
			return nil, ErrInput
		}
		for _, v := range row {
			if v != nil && (math.IsNaN(*v) || math.IsInf(*v, 0) || *v < 0) {
				return nil, ErrInput
			}
		}
	}
	type state struct {
		cost float64
		path []int
	}
	m := n - 1
	if policy == "fixed_start_fixed_end" {
		m--
	}
	dp := make([][]*state, 1<<m)
	for i := range dp {
		dp[i] = make([]*state, n)
	}
	dp[0][0] = &state{path: []int{0}}
	for mask := range dp {
		if err := ctx.Err(); err != nil {
			return nil, err
		}
		for last, cur := range dp[mask] {
			if cur == nil {
				continue
			}
			for j := 1; j <= m; j++ {
				bit := 1 << (j - 1)
				if mask&bit != 0 || costs[last][j] == nil {
					continue
				}
				next := mask | bit
				value := cur.cost + *costs[last][j]
				if !math.IsInf(value, 0) && (dp[next][j] == nil || value < dp[next][j].cost) {
					path := append(append([]int(nil), cur.path...), j)
					dp[next][j] = &state{value, path}
				}
			}
		}
	}
	end := n - 1
	if policy == "fixed_start_roundtrip" {
		end = 0
	}
	var best *state
	for last, cur := range dp[len(dp)-1] {
		if cur == nil || costs[last][end] == nil {
			continue
		}
		value := cur.cost + *costs[last][end]
		if !math.IsInf(value, 0) && (best == nil || value < best.cost) {
			best = &state{value, append(append([]int(nil), cur.path...), end)}
		}
	}
	if best == nil {
		return nil, ErrNoOrder
	}
	return best.path, nil
}
