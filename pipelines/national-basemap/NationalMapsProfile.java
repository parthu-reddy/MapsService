import com.onthegomap.planetiler.FeatureCollector;
import com.onthegomap.planetiler.FeatureMerge;
import com.onthegomap.planetiler.Planetiler;
import com.onthegomap.planetiler.Profile;
import com.onthegomap.planetiler.VectorTile;
import com.onthegomap.planetiler.config.Arguments;
import com.onthegomap.planetiler.reader.SourceFeature;
import com.onthegomap.planetiler.reader.osm.OsmElement;
import com.onthegomap.planetiler.reader.osm.OsmRelationInfo;
import com.onthegomap.planetiler.reader.osm.OsmSourceFeature;
import java.nio.file.Path;
import java.nio.file.Files;
import java.nio.file.StandardOpenOption;
import java.io.BufferedWriter;
import java.util.ArrayList;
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
  private final java.util.concurrent.ConcurrentHashMap<Long, Outline> outlines = new java.util.concurrent.ConcurrentHashMap<>();
  private final String runId = java.util.UUID.randomUUID().toString();
  private final long startedNanos = System.nanoTime();
  private boolean prepareOnly = false;
  private com.onthegomap.planetiler.stats.Stats stats;
  static class UnsupportedPolygon extends RuntimeException {}
  // The pinned engine saves both dictionaries and the sorted chunk manifest
  // before invoking tile post-processing. Seal this new attempt's complete
  // native cache, then exit the first JVM before any archive tile is emitted.
  @Override public synchronized List<VectorTile.Feature> postProcessLayerFeatures(String layer, int zoom, List<VectorTile.Feature> items) {
    if (prepareOnly) {
      try {
        if (failed.get()) throw new IllegalStateException();
        recordSources("prepare");
        String cache = cacheIdentity();
        Files.writeString(Path.of("/output/prepare-cache.sha256"), cache, StandardOpenOption.CREATE_NEW);
        System.out.println("NATIONAL_PREPARATION_SEALED");
        System.exit(0);
      } catch (Exception e) { System.err.println("NATIONAL_PREPARATION_INVALID"); System.exit(4); }
    }
    // The sea comes in overlapping pieces; left apart, the styles would draw each cut as a shore. Its shore is simplified once
    // the pieces are one. The outline of an area
    // comes as its member lines, which make one feature again here.
    boolean water = layer.equals("water");
    if (!water && !layer.equals("boundaries")) return items;
    List<VectorTile.Feature> pieces = new ArrayList<>(), result = new ArrayList<>();
    for (var item : items)
      ((water ? SEA.equals(item.tags().get("class")) : "relation".equals(item.tags().get("osm_type"))) ? pieces : result).add(item);
    if (pieces.isEmpty()) return items;
    try {
      result.addAll(water ? FeatureMerge.mergeNearbyPolygons(pieces, 0, 0.0625, 0, 0, stats, com.onthegomap.planetiler.geo.GeometryPipeline.simplifyDP(zoom == 14 ? 0.1 : 0.25)) : FeatureMerge.mergeLineStrings(pieces, 0, 0.1, -1, true));
      return result;
    } catch (Exception e) {
      // The engine only logs a failure here and keeps the tile, so the build has to refuse itself.
      failed.set(true);
      diagnostic("merge_" + layer, "unexpected_failure", 0, 0);
      return items;
    }
  }

  /** The lines of one mapped area, to draw its boundary from what exists and to know what does not. */
  static final class Outline implements OsmRelationInfo {
    final long id;
    final int members;
    final String level;  // null: no boundary of this area is drawn
    final Set<String> layers;
    final java.util.Map<String, String> names = new java.util.LinkedHashMap<>();
    private int seen;
    private boolean drawn;
    private final Set<Long> openEnds = new java.util.HashSet<>();

    Outline(OsmElement.Relation relation, String level, Set<String> layers) {
      id = relation.id();
      members = (int) relation.members().stream().filter(m -> m.type() == OsmElement.Type.WAY).mapToLong(OsmElement.Relation.Member::ref).distinct().count();
      this.level = level;
      this.layers = layers;
      for (String key : NAMES) if (relation.hasTag(key)) names.put(key, relation.getString(key));
    }

    @Override public long id() { return id; }
    @Override public long estimateMemoryUsageBytes() { return 400; }

    /** Every end that meets another cancels out, so what is left at the end is where the outline is open. */
    synchronized void add(long first, long last) {
      seen++;
      for (long end : new long[]{first, last}) if (!openEnds.remove(end)) openEnds.add(end);
    }
    synchronized void draw() { drawn = true; }
    synchronized boolean drawn() { return drawn; }
    synchronized boolean open() { return seen < members || !openEnds.isEmpty(); }
    synchronized String row() {
      return "{\"feature_ref\":\"osm:relation:" + id + "\",\"layers\":[\"" + String.join("\",\"", layers) + "\"]" +
        (level == null ? "" : ",\"admin_level\":\"" + level + "\"") +
        ",\"members\":" + members + ",\"missing\":" + (members - seen) + ",\"open_ends\":" + openEnds.size() + "}\n";
    }
  }

  private static String boundaryLevel(com.onthegomap.planetiler.reader.WithTags s) {
    String level = s.getString("admin_level", "");
    return s.hasTag("boundary", "administrative") && BOUNDARIES.containsKey(level) ? level : null;
  }
  private static boolean land(com.onthegomap.planetiler.reader.WithTags s) {
    return s.hasTag("landuse") || s.hasTag("natural", "wood", "grassland", "scrub", "sand", "heath");
  }
  private static boolean water(com.onthegomap.planetiler.reader.WithTags s) {
    return s.hasTag("natural", "water") || s.hasTag("waterway", "riverbank");
  }
  private static boolean building(com.onthegomap.planetiler.reader.WithTags s) {
    return s.hasTag("building") && !s.hasTag("building", "no");
  }
  private static boolean poi(com.onthegomap.planetiler.reader.WithTags s) {
    return s.hasTag("amenity") || s.hasTag("shop") || s.hasTag("tourism") || s.hasTag("leisure");
  }

  @Override public List<OsmRelationInfo> preprocessOsmRelation(OsmElement.Relation relation) {
    if (!relation.hasTag("type", "multipolygon", "boundary", "land_area")) return null;
    Set<String> layers = new TreeSet<>();
    String level = boundaryLevel(relation);
    // The page lists the states it finds in the tiles. A province of a neighbour is not one of them, and only a part of it
    // is in the file; a line that is itself tagged as its boundary is still drawn.
    if ("4".equals(level) && !relation.getString("ISO3166-2", "").startsWith("IN-")) level = null;
    if (level != null) layers.add("boundaries");
    if (land(relation)) layers.add("land");
    if (water(relation)) layers.add("water");
    if (building(relation)) layers.add("buildings");
    if (poi(relation)) layers.add("pois");
    if (layers.isEmpty()) return null;
    var outline = new Outline(relation, level, layers);
    if (outline.members == 0) return null;
    outlines.put(relation.id(), outline);
    return List.of(outline);
  }

  // The engine counts what it drops or repairs, and names it only in a debug log at its very end, which the first of the
  // two processes never reaches. Each process leaves its counts here; basemap_audit.py holds them to the reviewed numbers.
  private void recordSources(String process) throws Exception {
    var open = outlines.values().stream().filter(Outline::open).sorted(java.util.Comparator.comparingLong(Outline::id)).toList();
    try (var out = Files.newBufferedWriter(Path.of("/output/open-outlines.ndjson"), StandardOpenOption.CREATE_NEW, StandardOpenOption.WRITE)) {
      for (var outline : open) out.write(outline.row());
    }
    recordDataErrors(process);
  }

  private void recordDataErrors(String process) throws Exception {
    var counts = new java.util.TreeMap<>(stats.dataErrors());
    StringBuilder row = new StringBuilder("{\"process\":\"" + process + "\",\"counts\":{");
    String comma = "";
    for (var count : counts.entrySet()) {
      row.append(comma).append('"').append(count.getKey().replaceAll("[^A-Za-z0-9_:.-]", "_")).append("\":").append(count.getValue());
      comma = ",";
    }
    Files.writeString(Path.of("/output/data-errors.ndjson"), row.append("}}\n"), StandardOpenOption.CREATE, StandardOpenOption.APPEND);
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
  // Each class starts where a style first draws it (scripts/mapassets/build.py), and 14 is the last zoom of the archive.
  // tests/foundation/test_profile_schema_styles.py holds this file, schema.v1.json and the styles to each other.
  static final Map<String, Integer> ROADS = Map.ofEntries(
    Map.entry("motorway", 5), Map.entry("trunk", 5), Map.entry("primary", 7),
    Map.entry("motorway_link", 7), Map.entry("trunk_link", 7), Map.entry("primary_link", 7),
    Map.entry("secondary", 9), Map.entry("secondary_link", 9), Map.entry("tertiary", 10), Map.entry("tertiary_link", 10),
    Map.entry("residential", 12), Map.entry("unclassified", 12), Map.entry("service", 12), Map.entry("living_street", 12),
    Map.entry("path", 14), Map.entry("track", 14), Map.entry("footway", 14), Map.entry("cycleway", 14), Map.entry("pedestrian", 14));
  // By admin_level. States start before they are drawn: the page lists them from its tiles, and all of India opens at
  // zoom 3 on a phone. A level that no style draws, and a postal area, is not in the tiles.
  static final Map<String, Integer> BOUNDARIES = Map.of("2", 4, "3", 5, "4", 3, "5", 8, "6", 8, "7", 11, "8", 11, "9", 11, "10", 11);
  static final int BUILDINGS = 14, POIS = 14;
  static final String SEA = "sea";
  static final Map<String, Integer> PLACES = Map.of("continent", 0, "country", 0, "state", 4, "city", 6,
    "town", 8, "village", 10, "hamlet", 12, "locality", 14);

  private static String kind(SourceFeature s) {
    if (!(s instanceof OsmSourceFeature<?> osm)) throw new IllegalArgumentException("OSM source required");
    return switch (osm.originalElement()) {
      case OsmElement.Node n -> "node";
      case OsmElement.Way w -> "way";
      case OsmElement.Relation r -> "relation";
      default -> throw new IllegalArgumentException("Unsupported element");
    };
  }

  private FeatureCollector.Feature common(SourceFeature s, FeatureCollector.Feature f, String cls, int min) {
    identify(f, kind(s), s.id(), cls, min);
    for (String key : NAMES) if (s.hasTag(key)) f.setAttr(key, s.getString(key));
    return f;
  }

  private static FeatureCollector.Feature boundary(FeatureCollector.Feature f, String level) {
    return f.setMinPixelSizeAtAllZooms(0).setPixelToleranceAtAllZooms(0.1).setAttr("admin_level", level);
  }

  private static FeatureCollector.Feature identify(FeatureCollector.Feature f, String kind, long id, String cls, int min) {
    // The numeric MVT ID is deliberately omitted (0). promoteId=feature_ref is
    // the client identity: type-qualified strings remain exact above 2^53.
    return f.setId(0).setZoomRange(min, 14).setBufferPixels(8)
      .setPixelTolerance(0.5).setPixelToleranceAtMaxZoom(0.1).setMinPixelSize(0.25).setMinPixelSizeAtMaxZoom(0.25)
      .setAttr("feature_ref", "osm:" + kind + ":" + id).setAttr("osm_id", Long.toString(id))
      .setAttr("osm_type", kind).setAttr("class", cls);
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
      if (++rejectionCount > 100000) throw new IllegalArgumentException("Geometry rejection budget exceeded");
      String denied = "[\"" + String.join("\",\"", rejectedLayers) + "\"]";
      String retained = preservedLayers.isEmpty() ? "[]" : "[\"" + String.join("\",\"", preservedLayers) + "\"]";
      rejected.write("{\"schema_version\":2,\"feature_ref\":\"osm:" + kind(s) + ":" + s.id() +
        "\",\"cause\":\"UNSUPPORTED_DISPLAY_GEOMETRY\",\"rejected_layers\":" + denied + ",\"preserved_layers\":" + retained + "}\n");
      rejected.flush();
      diagnostic("geometry", "unsupported_display_geometry", rejectedLayers.size(), preservedLayers.size());
    } catch (Exception e) {
      failed.set(true);
      throw new IllegalArgumentException("Geometry rejection recording failed");
    }
  }

  /** This way's part in each area it outlines. An area that lacks a line loses that line, never its whole boundary. */
  private void outlinePieces(SourceFeature s, OsmElement.Way way, FeatureCollector f) {
    var nodes = way.nodes();
    Set<Long> done = new java.util.HashSet<>();
    for (var member : s.relationInfo(Outline.class)) {
      Outline outline = member.relation();
      if (nodes.size() < 2 || !done.add(outline.id)) continue;
      try {
        // A country's outline runs along lines that two countries dispute, such as the Line of Control. Whether such a line is
        // shown as a border is a decision for people, not a result of closing outlines: it is drawn as it is tagged itself.
        if (outline.level != null && !(outline.level.equals("2") && (s.hasTag("disputed", "yes") || s.hasTag("boundary", "disputed")))) {
          var piece = boundary(identify(f.geometry("boundaries", s.line()), "relation", outline.id, "administrative", BOUNDARIES.get(outline.level)), outline.level);
          outline.names.forEach(piece::setAttr);
          outline.draw();
        }
        outline.add(nodes.get(0), nodes.get(nodes.size() - 1));
      } catch (com.onthegomap.planetiler.geo.GeometryException e) {
        // Not a line, such as two nodes at one place: it stays counted as missing.
      }
    }
  }

  private void process(SourceFeature s, FeatureCollector f) throws com.onthegomap.planetiler.geo.GeometryException {
    if (s.getSource().equals(SEA)) {
      if (!s.canBePolygon() || s.polygon().isEmpty()) throw new IllegalArgumentException("Sea polygon required");
      // No feature_ref: a piece of sea is not one OpenStreetMap element, so it is drawn and cannot be selected.
      // Every piece whole: simplified one by one, two that overlap no longer do at their corners, and a sliver of land shows.
      f.polygon("water").setId(0).setZoomRange(0, 14).setBufferPixels(8).setPixelToleranceAtAllZooms(0).setMinPixelSizeAtAllZooms(0)
        .setAttr("class", SEA);
      return;
    }
    if (!s.getSource().equals("osm")) throw new IllegalArgumentException("Unknown source");
    boolean land = land(s), water = water(s), building = building(s), poi = poi(s);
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
      if (land)
        common(s, f.polygon("land"), s.hasTag("landuse") ? "landuse:" + s.getString("landuse") : "natural:" + s.getString("natural"), 0);
      if (water)
        common(s, f.polygon("water"), "water", 0);
      if (building)
        common(s, f.polygon("buildings"), s.getString("building"), BUILDINGS);
    }
    if (s.canBeLine() && s.hasTag("highway") && ROADS.containsKey(s.getString("highway"))) {
      var road = common(s, f.line("roads"), s.getString("highway"), ROADS.get(s.getString("highway")));
      for (String key : List.of("bridge", "tunnel", "layer", "oneway", "access", "surface"))
        if (s.hasTag(key)) road.setAttr(key, s.getString(key));
    }
    // A line that is itself tagged as a boundary. An area's boundary is drawn from its member lines, in outlinePieces.
    String level = boundaryLevel(s);
    if (level != null && kind(s).equals("way")) {
      try {
        org.locationtech.jts.geom.Geometry geometry = s.canBeLine() ? s.line() : s.polygon().getBoundary();
        if (geometry.isEmpty() || !geometry.isValid() || geometry.getDimension() != 1) throw new UnsupportedPolygon();
        // Explicit geometry avoids the collector's error-swallowing line
        // helper. No closing, snapping, buffering or make-valid is performed.
        boundary(common(s, f.geometry("boundaries", geometry), "administrative", BOUNDARIES.get(level)), level);
      } catch (com.onthegomap.planetiler.geo.GeometryException | UnsupportedPolygon e) {
        if (!quarantine) throw new UnsupportedPolygon();
        rejectedLayers.add("boundaries");
      }
    }
    if (s.isPoint() && s.hasTag("place") && PLACES.containsKey(s.getString("place")) && s.hasTag("name"))
      common(s, f.point("labels"), s.getString("place"), PLACES.get(s.getString("place"))).setMinPixelSizeAtAllZooms(0);
    for (String key : List.of("amenity", "shop", "tourism", "leisure")) {
      if (s.hasTag(key) && (s.isPoint() || polygonAvailable)) {
        common(s, s.isPoint() ? f.point("pois") : f.pointOnSurface("pois"), key + ":" + s.getString(key), POIS)
          .setMinPixelSizeAtAllZooms(0);
        break;
      }
    }
    if (!rejectedLayers.isEmpty()) {
      Set<String> preservedLayers = new TreeSet<>();
      for (var item : f) if (!item.getGeometry().isEmpty()) preservedLayers.add(item.getLayer());
      // The engine reads every way before the first area, so the lines of this one are drawn by now.
      if (kind(s).equals("relation") && outlines.get(s.id()) instanceof Outline outline && outline.drawn()) preservedLayers.add("boundaries");
      reject(s, rejectedLayers, preservedLayers);
    }
    // Last: these pieces belong to the areas, so the record above must not name them as kept for this way.
    if (s instanceof OsmSourceFeature<?> osm && osm.originalElement() instanceof OsmElement.Way way) outlinePieces(s, way, f);
  }

  @Override public String name() { return "maps-national-development-v1"; }
  @Override public String description() { return "Dated OSM local development candidate; rejected display geometry is explicitly recorded; coverage and borders are not approved"; }
  @Override public String version() { return "7"; }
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
      var planetiler = Planetiler.create(Arguments.fromArgs(args));
      profile.stats = planetiler.stats();
      planetiler.setProfile(profile)
        .addOsmSource("osm", Path.of("/input/source.osm.pbf"))
        .addShapefileSource("EPSG:3857", SEA, Path.of("/input/water.zip"))
        .setOutput(Path.of("/output/basemap.mbtiles")).run();
    } finally {
      if (profile.rejected != null) profile.rejected.close();
    }
    if (encodeOnly) profile.recordDataErrors("encode"); else profile.recordSources("single");
    if (profile.failed.get()) throw new IllegalArgumentException("Source geometry processing failed; candidate rejected");
    if (encodeOnly) {
      if (!prepared.equals(cacheIdentity())) throw new IllegalArgumentException("Prepared cache identity changed");
      Files.writeString(Path.of("/output/encode-cache-verified.txt"), fileSHA(Path.of("/output/prepare-cache.sha256")), StandardOpenOption.CREATE_NEW);
    }
  }
}
