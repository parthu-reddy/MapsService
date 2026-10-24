FROM scratch
COPY maps-edge /maps-edge
COPY maps-spatial /maps-spatial
COPY maps-routing /maps-routing
COPY maps-probe /maps-probe
USER 65532:65532
ENTRYPOINT ["/maps-edge"]
