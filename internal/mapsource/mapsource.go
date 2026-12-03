// Package mapsource holds the one real map source a recorded user decision admits for public serving.
//
// H6, 3 December 2026 (docs/development/INPUT-DECISIONS.md): the OpenStreetMap India extract india-261018.osm.pbf may
// be built and served publicly from the Oracle VM with ODbL attribution. Nothing else is admitted: postal, coverage,
// political and DEM data stay under their own gates. A public snapshot or asset bundle is therefore either an owned
// synthetic fixture (synthetic, not production-admitted, naming no source) or a build of exactly this source
// (not synthetic, production-admitted, naming its SHA-256). Every other combination is refused.
package mapsource

// OSMIndiaSHA256 is the SHA-256 of india-261018.osm.pbf.
const OSMIndiaSHA256 = "ac4a79b54db8f4b1e8fe61ba04b5f176d4067f6ef648fea4bed17121f09b6c06"

// Attribution is the ODbL notice every admitted basemap must carry.
const Attribution = "© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright"

// Admit reports whether a manifest with these admission fields may be served, and whether it is the admitted real
// source (true) or a synthetic fixture (false).
func Admit(synthetic, productionAdmitted bool, source string) (real, ok bool) {
	switch {
	case synthetic && !productionAdmitted && source == "":
		return false, true
	case !synthetic && productionAdmitted && source == OSMIndiaSHA256:
		return true, true
	}
	return false, false
}
