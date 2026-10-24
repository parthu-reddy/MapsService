import com.onthegomap.planetiler.FeatureCollector;
import com.onthegomap.planetiler.Planetiler;
import com.onthegomap.planetiler.Profile;
import com.onthegomap.planetiler.config.Arguments;
import com.onthegomap.planetiler.reader.SourceFeature;
import com.onthegomap.planetiler.reader.osm.OsmElement;
import com.onthegomap.planetiler.reader.osm.OsmSourceFeature;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicBoolean;

/** Version 1 display profile. Canonical geometry and routing are never derived from these tiles. */
public class MapsProfile implements Profile {
  private final AtomicBoolean failed = new AtomicBoolean();
  static final List<String> NAMES = List.of("name", "name:en", "name:hi", "name:kn", "name:ta", "name:te",
    "name:bn", "name:mr", "name:gu", "name:pa", "name:ml", "name:or", "name:ur");
  static final Map<String, Integer> ROADS = Map.ofEntries(
    Map.entry("motorway", 4), Map.entry("trunk", 4), Map.entry("primary", 4),
    Map.entry("motorway_link", 8), Map.entry("trunk_link", 8), Map.entry("primary_link", 8),
    Map.entry("secondary", 8), Map.entry("tertiary", 8), Map.entry("secondary_link", 10), Map.entry("tertiary_link", 10),
    Map.entry("residential", 12), Map.entry("unclassified", 12), Map.entry("service", 12), Map.entry("living_street", 12),
    Map.entry("path", 14), Map.entry("track", 14), Map.entry("footway", 14), Map.entry("cycleway", 14), Map.entry("pedestrian", 14));
  static final Map<String, Integer> PLACES = Map.of("continent", 0, "country", 0, "state", 4, "city", 6,
    "town", 8, "village", 10, "hamlet", 12, "locality", 14);

  private FeatureCollector.Feature common(SourceFeature s, FeatureCollector.Feature f, String cls, int min) {
    if (!(s instanceof OsmSourceFeature<?> osm)) throw new IllegalArgumentException("OSM source required");
    String kind = switch (osm.originalElement()) {
      case OsmElement.Node n -> "node";
      case OsmElement.Way w -> "way";
      case OsmElement.Relation r -> "relation";
      default -> throw new IllegalArgumentException("Unsupported element");
    };
    // The numeric MVT ID is deliberately omitted (0). promoteId=feature_ref is
    // the client identity: type-qualified strings remain exact above 2^53.
    f.setId(0).setZoomRange(min, 14).setBufferPixels(8)
      .setPixelTolerance(0.5).setPixelToleranceAtMaxZoom(0.1).setMinPixelSize(0.25).setMinPixelSizeAtMaxZoom(0.25)
      .setAttr("feature_ref", "osm:" + kind + ":" + s.id()).setAttr("osm_id", Long.toString(s.id()))
      .setAttr("osm_type", kind).setAttr("class", cls);
    for (String key : NAMES) if (s.hasTag(key)) f.setAttr(key, s.getString(key));
    return f;
  }

  @Override public void processFeature(SourceFeature s, FeatureCollector f) {
    try { process(s, f); }
    catch (Exception e) { failed.set(true); throw new IllegalArgumentException("Invalid cartographic source feature", e); }
  }

  private void process(SourceFeature s, FeatureCollector f) throws com.onthegomap.planetiler.geo.GeometryException {
    if (!s.getSource().equals("osm")) throw new IllegalArgumentException("Unknown source");
    if (s.canBePolygon()) {
      if (!s.polygon().isValid() || s.polygon().isEmpty()) throw new IllegalArgumentException("Invalid source polygon");
      if (s.hasTag("landuse") || s.hasTag("natural", "wood", "grassland", "scrub", "sand", "heath"))
        common(s, f.polygon("land"), s.hasTag("landuse") ? "landuse:" + s.getString("landuse") : "natural:" + s.getString("natural"), 0);
      if (s.hasTag("natural", "water") || s.hasTag("waterway", "riverbank"))
        common(s, f.polygon("water"), "water", 0);
      if (s.hasTag("building") && !s.hasTag("building", "no"))
        common(s, f.polygon("buildings"), s.getString("building"), 13);
    }
    if (s.canBeLine() && s.hasTag("highway") && ROADS.containsKey(s.getString("highway"))) {
      var road = common(s, f.line("roads"), s.getString("highway"), ROADS.get(s.getString("highway")));
      for (String key : List.of("bridge", "tunnel", "layer", "oneway", "access", "surface"))
        if (s.hasTag(key)) road.setAttr(key, s.getString(key));
    }
    if (s.hasTag("boundary", "administrative", "postal_code")) {
      FeatureCollector.Feature boundary = null;
      if (s.canBeLine()) boundary = f.line("boundaries");
      else if (s.canBePolygon()) {
        try { boundary = f.geometry("boundaries", s.polygon().getBoundary()); }
        catch (com.onthegomap.planetiler.geo.GeometryException e) { throw new IllegalArgumentException(e); }
      }
      if (boundary != null) {
        // Boundaries are mandatory at their declared zooms: no area threshold,
        // point-grid or count cap. Dense tile budgets reject the candidate.
        common(s, boundary, s.getString("boundary"), 0).setMinPixelSizeAtAllZooms(0).setPixelToleranceAtAllZooms(0.1);
        if (s.hasTag("admin_level")) boundary.setAttr("admin_level", s.getString("admin_level"));
      }
    }
    if (s.isPoint() && s.hasTag("place") && PLACES.containsKey(s.getString("place")) && s.hasTag("name"))
      common(s, f.point("labels"), s.getString("place"), PLACES.get(s.getString("place"))).setMinPixelSizeAtAllZooms(0);
    for (String key : List.of("amenity", "shop", "tourism", "leisure")) {
      if (s.hasTag(key) && (s.isPoint() || s.canBePolygon())) {
        common(s, s.isPoint() ? f.point("pois") : f.pointOnSurface("pois"), key + ":" + s.getString(key), 12)
          .setMinPixelSizeAtAllZooms(0);
        break;
      }
    }
  }

  @Override public String name() { return "maps-basemap-v1"; }
  @Override public String description() { return "Version 1 bounded OSM cartography; synthetic engineering candidate"; }
  @Override public String version() { return "1"; }
  @Override public String attribution() { return "MapsService self-authored synthetic fixture; not a real map"; }
  @Override public boolean isOverlay() { return false; }
  public static void main(String[] args) throws Exception {
    var profile = new MapsProfile();
    Planetiler.create(Arguments.fromArgs(args)).setProfile(profile)
      .addOsmSource("osm", Path.of("/input/source.osm.pbf"))
      .setOutput(Path.of("/output/basemap.mbtiles")).run();
    if (profile.failed.get()) throw new IllegalArgumentException("Source geometry processing failed; candidate rejected");
  }
}
