package releases

// PublicMap is the public map one release serves, named by two of its pinned
// artifact payloads: the tiles payload names the maps-public snapshot revision,
// the style payload the maps-assets bundle revision. Both are immutable URL
// segments, so a release switch advertises different URLs and never rewrites
// what an old URL returns.
//
//	tiles payload: {"version":1,"public_revision":"<64 hex>"}
//	style payload: {"version":1,"asset_revision":"<64 hex>"}
type PublicMap struct {
	TilesRevision  string `json:"tiles_revision"`
	AssetsRevision string `json:"assets_revision"`
}

type tilesPayload struct {
	Version        int    `json:"version"`
	PublicRevision string `json:"public_revision"`
}
type stylePayload struct {
	Version       int    `json:"version"`
	AssetRevision string `json:"asset_revision"`
}

// DecodePublicMap returns nil unless both payloads are exactly the public
// binding above. A release without one is still a release; it serves no map.
func DecodePublicMap(tiles, style []byte) *PublicMap {
	var t tilesPayload
	var s stylePayload
	if strict(tiles, &t) != nil || strict(style, &s) != nil || t.Version != 1 || s.Version != 1 || !hashPattern.MatchString(t.PublicRevision) || !hashPattern.MatchString(s.AssetRevision) {
		return nil
	}
	return &PublicMap{TilesRevision: t.PublicRevision, AssetsRevision: s.AssetRevision}
}
