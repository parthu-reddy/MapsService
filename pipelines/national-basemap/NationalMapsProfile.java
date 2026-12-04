import com.onthegomap.planetiler.FeatureCollector;
import com.onthegomap.planetiler.Planetiler;
import com.onthegomap.planetiler.Profile;
import com.onthegomap.planetiler.VectorTile;
import com.onthegomap.planetiler.config.Arguments;
import com.onthegomap.planetiler.reader.SourceFeature;
import com.onthegomap.planetiler.reader.osm.OsmElement;
import com.onthegomap.planetiler.reader.osm.OsmSourceFeature;
import java.nio.file.Path;
import java.nio.file.Files;
import java.nio.file.StandardOpenOption;
import java.io.BufferedWriter;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.concurrent.atomic.AtomicBoolean;

/** Local development display profile. Canonical geometry and routing are never derived from these tiles. */
public class NationalMapsProfile implements Profile {
  private final AtomicBoolean failed = new AtomicBoolean();
  private boolean quarantine = false;
  private BufferedWriter rejected;
  private int rejectionCount;
  private final String runId = java.util.UUID.randomUUID().toString();
  private final long startedNanos = System.nanoTime();
  private boolean prepareOnly = false;
  static class UnsupportedPolygon extends RuntimeException {}
  // The pinned engine saves both dictionaries and the sorted chunk manifest
  // before invoking tile post-processing. Seal this new attempt's complete
  // native cache, then exit the first JVM before any archive tile is emitted.
  @Override public synchronized List<VectorTile.Feature> postProcessLayerFeatures(String layer, int zoom, List<VectorTile.Feature> items) {
    if (prepareOnly) {
      try {
        if (failed.get()) throw new IllegalStateException();
        String cache = cacheIdentity();
        Files.writeString(Path.of("/output/prepare-cache.sha256"), cache, StandardOpenOption.CREATE_NEW);
        System.out.println("NATIONAL_PREPARATION_SEALED");
        System.exit(0);
      } catch (Exception e) { System.err.println("NATIONAL_PREPARATION_INVALID"); System.exit(3); }
    }
    return items;
  }

  private static String fileSHA(Path path) throws Exception {
    if (!Files.isRegularFile(path, java.nio.file.LinkOption.NOFOLLOW_LINKS)) throw new IllegalStateException();
    var digest = java.security.MessageDigest.getInstance("SHA-256");
    try (var file = Files.newInputStream(path)) {
      byte[] buffer = new byte[65536]; int n;
      while ((n = file.read(buffer)) != -1) digest.update(buffer, 0, n);
    }
    return java.util.HexFormat.of().formatHex(digest.digest());
  }

  private static String cacheIdentity() throws Exception {
    Path dir = Path.of("/output/scratch/feature.db");
    for (String required : List.of("feature.db.strings", "feature.db.manifest", "feature.db.sources"))
      if (!Files.isRegularFile(dir.resolve(required))) throw new IllegalStateException();
    StringBuilder result = new StringBuilder(); int count = 0;
    try (var entries = Files.list(dir)) {
      for (Path p : entries.sorted().toList()) {
        String name = p.getFileName().toString();
        if (++count > 9990 || !name.matches("chunk[0-9]+|feature\\.db\\.(strings|manifest|sources)")) throw new IllegalStateException();
        result.append(name).append('\t').append(Files.size(p)).append('\t').append(fileSHA(p)).append('\n');
      }
    }
    result.append("profile\t").append(fileSHA(Path.of("/profile/NationalMapsProfile.java"))).append('\n');
    Path ledger = Path.of("/output/geometry-rejections.ndjson");
    result.append("geometry_ledger\t").append(Files.exists(ledger) ? fileSHA(ledger) : "absent").append('\n');
    if (count < 4 || result.length() > 1_000_000) throw new IllegalStateException();
    return result.toString();
  }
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
    catch (Exception e) {
      failed.set(true);
      diagnostic("source_feature", e instanceof UnsupportedPolygon ? "unsupported_display_geometry" : "unexpected_failure", 0, 0);
      throw new IllegalArgumentException("Invalid cartographic source feature");
    }
  }

  private void diagnostic(String stage, String cause, int omitted, int retained) {
    System.err.println("{\"operation\":\"national_display\",\"stage\":\"" + stage +
      "\",\"run_id\":\"" + runId + "\",\"elapsed_seconds\":" + ((System.nanoTime() - startedNanos) / 1e9) +
      ",\"error_kind\":\"" + cause + "\",\"rejected_layer_count\":" + omitted + ",\"preserved_layer_count\":" + retained + "}");
  }

  private synchronized void reject(SourceFeature s, Set<String> rejectedLayers, Set<String> preservedLayers) {
    try {
      if (++rejectionCount > 100000 || !(s instanceof OsmSourceFeature<?> osm)) throw new IllegalArgumentException("Geometry rejection budget exceeded");
      String kind = switch (osm.originalElement()) {
        case OsmElement.Node n -> "node";
        case OsmElement.Way w -> "way";
        case OsmElement.Relation r -> "relation";
        default -> throw new IllegalArgumentException("Unsupported element");
      };
      // Legacy whole-feature omissions retain their exact format. Partial
      // omissions explicitly restrict output to the independently built layers.
      if (preservedLayers.isEmpty() && !rejectedLayers.contains("boundaries")) {
        rejected.write("{\"feature_ref\":\"osm:" + kind + ":" + s.id() + "\",\"cause\":\"UNSUPPORTED_POLYGON_GEOMETRY\"}\n");
      } else {
        String denied = "[\"" + String.join("\",\"", rejectedLayers) + "\"]";
        String retained = preservedLayers.isEmpty() ? "[]" : "[\"" + String.join("\",\"", preservedLayers) + "\"]";
        rejected.write("{\"schema_version\":2,\"feature_ref\":\"osm:" + kind + ":" + s.id() +
          "\",\"cause\":\"UNSUPPORTED_DISPLAY_GEOMETRY\",\"rejected_layers\":" + denied +
          ",\"preserved_layers\":" + retained + "}\n");
      }
      rejected.flush();
      diagnostic("geometry", "unsupported_display_geometry", rejectedLayers.size(), preservedLayers.size());
    } catch (Exception e) {
      failed.set(true);
      throw new IllegalArgumentException("Geometry rejection recording failed");
    }
  }

  private void process(SourceFeature s, FeatureCollector f) throws com.onthegomap.planetiler.geo.GeometryException {
    if (!s.getSource().equals("osm")) throw new IllegalArgumentException("Unknown source");
    boolean land = s.hasTag("landuse") || s.hasTag("natural", "wood", "grassland", "scrub", "sand", "heath");
    boolean water = s.hasTag("natural", "water") || s.hasTag("waterway", "riverbank");
    boolean building = s.hasTag("building") && !s.hasTag("building", "no");
    boolean poi = s.hasTag("amenity") || s.hasTag("shop") || s.hasTag("tourism") || s.hasTag("leisure");
    Set<String> rejectedLayers = new TreeSet<>();
    boolean polygonAvailable = s.canBePolygon() && (land || water || building || poi);
    // A line boundary does not consume filled-area topology. Validate only
    // selected polygon/area-derived representations, before emitting them.
    if (polygonAvailable) {
      try {
        polygonAvailable = s.polygon().isValid() && !s.polygon().isEmpty();
      } catch (com.onthegomap.planetiler.geo.GeometryException e) {
        polygonAvailable = false;
      }
      if (!polygonAvailable) {
        if (!quarantine) throw new UnsupportedPolygon();
        if (land) rejectedLayers.add("land");
        if (water) rejectedLayers.add("water");
        if (building) rejectedLayers.add("buildings");
        if (poi && !s.isPoint()) rejectedLayers.add("pois");
      }
    }
    if (polygonAvailable) {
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
      try {
        org.locationtech.jts.geom.Geometry geometry = s.canBeLine() ? s.line() :
          s.canBePolygon() ? s.polygon().getBoundary() : null;
        if (geometry == null || geometry.isEmpty() || !geometry.isValid() || geometry.getDimension() != 1)
          throw new UnsupportedPolygon();
        // Explicit geometry avoids the collector's error-swallowing line
        // helper. No closing, snapping, buffering or make-valid is performed.
        var boundary = common(s, f.geometry("boundaries", geometry), s.getString("boundary"), 0)
          .setMinPixelSizeAtAllZooms(0).setPixelToleranceAtAllZooms(0.1);
        if (s.hasTag("admin_level")) boundary.setAttr("admin_level", s.getString("admin_level"));
      } catch (com.onthegomap.planetiler.geo.GeometryException | UnsupportedPolygon e) {
        if (!quarantine) throw new UnsupportedPolygon();
        rejectedLayers.add("boundaries");
      }
    }
    if (s.isPoint() && s.hasTag("place") && PLACES.containsKey(s.getString("place")) && s.hasTag("name"))
      common(s, f.point("labels"), s.getString("place"), PLACES.get(s.getString("place"))).setMinPixelSizeAtAllZooms(0);
    for (String key : List.of("amenity", "shop", "tourism", "leisure")) {
      if (s.hasTag(key) && (s.isPoint() || polygonAvailable)) {
        common(s, s.isPoint() ? f.point("pois") : f.pointOnSurface("pois"), key + ":" + s.getString(key), 12)
          .setMinPixelSizeAtAllZooms(0);
        break;
      }
    }
    if (!rejectedLayers.isEmpty()) {
      Set<String> preservedLayers = new TreeSet<>();
      for (var item : f) if (!item.getGeometry().isEmpty()) preservedLayers.add(item.getLayer());
      reject(s, rejectedLayers, preservedLayers);
    }
  }

  @Override public String name() { return "maps-national-development-v1"; }
  @Override public String description() { return "Dated OSM local development candidate; rejected display geometry is explicitly recorded; coverage and borders are not approved"; }
  @Override public String version() { return "5"; }
  @Override public String attribution() { return "© OpenStreetMap contributors · https://www.openstreetmap.org/copyright · ODbL1.0"; }
  @Override public boolean isOverlay() { return false; }
  public static void main(String[] args) throws Exception {
    var profile = new NationalMapsProfile();
    profile.quarantine = java.util.Arrays.asList(args).contains("--geometry-policy=quarantine");
    profile.prepareOnly = java.util.Arrays.asList(args).contains("--prepare-only=true");
    boolean encodeOnly = java.util.Arrays.asList(args).contains("--encode-only=true");
    String prepared = null;
    if (encodeOnly) {
      if (profile.prepareOnly || !java.util.Arrays.asList(args).contains("--reuse-featuredb=true")) throw new IllegalArgumentException("Invalid encode stage");
      prepared = Files.readString(Path.of("/output/prepare-cache.sha256"));
      if (!prepared.equals(cacheIdentity())) throw new IllegalArgumentException("Prepared cache identity changed");
    }
    if (profile.quarantine && !encodeOnly) profile.rejected = Files.newBufferedWriter(Path.of("/output/geometry-rejections.ndjson"), StandardOpenOption.CREATE_NEW, StandardOpenOption.WRITE);
    try {
      Planetiler.create(Arguments.fromArgs(args)).setProfile(profile)
        .addOsmSource("osm", Path.of("/input/source.osm.pbf"))
        .setOutput(Path.of("/output/basemap.mbtiles")).run();
    } finally {
      if (profile.rejected != null) profile.rejected.close();
    }
    if (profile.failed.get()) throw new IllegalArgumentException("Source geometry processing failed; candidate rejected");
    if (encodeOnly) {
      if (!prepared.equals(cacheIdentity())) throw new IllegalArgumentException("Prepared cache identity changed");
      Files.writeString(Path.of("/output/encode-cache-verified.txt"), fileSHA(Path.of("/output/prepare-cache.sha256")), StandardOpenOption.CREATE_NEW);
    }
  }
}
