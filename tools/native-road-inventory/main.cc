// Offline bounded adapter for the pinned Valhalla SDK. No service or admission.
#include <valhalla/baldr/graphreader.h>
#include <valhalla/midgard/logging.h>
#include <boost/property_tree/ptree.hpp>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <chrono>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <vector>

int main(int argc, char** argv) {
  auto started = std::chrono::steady_clock::now();
  auto run = std::chrono::system_clock::now().time_since_epoch().count();
  try {
    if (argc != 2 || std::string(argv[1]) != "/data/tiles")
      throw std::runtime_error("configuration_invalid");
    boost::property_tree::ptree config;
    valhalla::midgard::logging::Configure({{"type", "std_err"}, {"color", "false"}});
    config.put("tile_dir", argv[1]);
    config.put("tile_extract", "");
    config.put("max_cache_size", 16 * 1024 * 1024);
    valhalla::baldr::GraphReader reader(config);
    auto available = reader.GetTileSet();
    if (available.empty() || available.size() > 64)
      throw std::runtime_error("tile_budget");
    std::vector<valhalla::baldr::GraphId> tiles(available.begin(), available.end());
    std::sort(tiles.begin(), tiles.end(), [](auto a, auto b) { return a.value < b.value; });
    std::ostringstream result;
    result << std::setprecision(17) << "{\"version\":1,\"engine_version\":\"3.9.1\",\"tiles\":"
           << tiles.size() << ",\"edges\":[";
    uint32_t count = 0, vertices = 0;
    for (auto tile_id : tiles) {
      auto tile = reader.GetGraphTile(tile_id);
      if (!tile || tile->header()->directededgecount() > 1024 - count ||
          tile->header()->nodecount() > 4096)
        throw std::runtime_error("edge_budget");
      uint32_t tile_edges = 0;
      for (uint32_t n = 0; n < tile->header()->nodecount(); ++n) {
        auto node = tile->node(n);
        if (node->edge_index() > tile->header()->directededgecount() ||
            node->edge_count() > tile->header()->directededgecount() - node->edge_index())
          throw std::runtime_error("node_topology_invalid");
        for (uint32_t j = 0; j < node->edge_count(); ++j) {
          uint32_t index = node->edge_index() + j;
          valhalla::baldr::GraphId id(tile_id.tileid(), tile_id.level(), index);
          valhalla::baldr::GraphId start(tile_id.tileid(), tile_id.level(), n);
          auto edge = tile->directededge(index);
          auto info = tile->edgeinfo(edge);
          auto shape = info.shape();
          auto opposite = reader.GetOpposingEdgeId(id);
          if (!id.is_valid() || !start.is_valid() || !edge->endnode().is_valid() ||
              !opposite.is_valid() || info.wayid() == 0 || shape.size() < 2 ||
              shape.size() > 256 || shape.size() > 8192 - vertices)
            throw std::runtime_error("edge_topology_invalid");
          if (count++) result << ',';
          ++tile_edges;
          vertices += shape.size();
          result << "{\"id\":\"" << id.value << "\",\"way\":\"" << info.wayid()
                 << "\",\"start_node\":\"" << start.value << "\",\"end_node\":\""
                 << edge->endnode().value << "\",\"opposite\":\"" << opposite.value
                 << "\",\"forward\":" << (edge->forward() ? "true" : "false")
                 << ",\"forward_access\":" << edge->forwardaccess()
                 << ",\"reverse_access\":" << edge->reverseaccess()
                 << ",\"access_restriction\":" << edge->access_restriction()
                 << ",\"turn_restrictions\":" << edge->restrictions()
                 << ",\"start_restriction\":" << edge->start_restriction()
                 << ",\"end_restriction\":" << edge->end_restriction() << ",\"shape\":[";
          for (size_t k = 0; k < shape.size(); ++k) {
            if (!std::isfinite(shape[k].lng()) || !std::isfinite(shape[k].lat()) ||
                std::abs(shape[k].lng()) > 180 || std::abs(shape[k].lat()) > 90)
              throw std::runtime_error("geometry_invalid");
            if (k) result << ',';
            result << '[' << shape[k].lng() << ',' << shape[k].lat() << ']';
          }
          result << "]}";
        }
      }
      if (tile_edges != tile->header()->directededgecount())
        throw std::runtime_error("incomplete_tile_enumeration");
    }
    if (!count) throw std::runtime_error("empty_graph");
    result << "],\"edge_count\":" << count << ",\"vertices\":" << vertices << "}\n";
    if (result.str().size() > 1048576) throw std::runtime_error("output_budget");
    // No partial JSON is written if any tile/edge/budget fails.
    std::cout << result.str();
    return 0;
  } catch (...) {
    // No paths, native exception strings or private data.
    std::cerr << "{\"operation\":\"native_road_inventory\",\"stage\":\"enumerate\","
                 "\"error_kind\":\"inventory_refused\",\"run_id\":\"" << run
              << "\",\"elapsed_ms\":" << std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now()-started).count() << "}\n";
    return 1;
  }
}
