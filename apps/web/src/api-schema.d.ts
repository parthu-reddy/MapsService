export interface paths {
    "/healthz": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Process liveness only */
        get: operations["health"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/readyz": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Bounded process-owned dependency and usable-release readiness; unavailable until domain checks exist */
        get: operations["readiness"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/capabilities": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Current released capabilities; the map follows the active release pointer */
        get: operations["capabilities"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/postal-codes/at-point": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** IN compatibility alias for release-pinned postal point lookup */
        get: operations["postalAtPoint"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/routes/calculate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Validate request and report missing graph; routing not implemented in scaffold */
        post: operations["calculateRoute"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/session": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Historical OIDC fixture adapter only; Maps production uses /api/v1/maps-session/. */
        get: operations["browserSession"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/login": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Same-origin empty POST. One-use server-held S256/nonce transaction; no caller redirect or role values. Historical OIDC fixture adapter only; Maps production uses /api/v1/maps-session/. */
        post: operations["beginBrowserLogin"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/callback": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Registered transient protocol callback. State, PKCE, nonce, issuer/subject and current session binding verified before rotation. Historical OIDC fixture adapter only; Maps production uses /api/v1/maps-session/. */
        get: operations["completeBrowserLogin"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/logout": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Same-origin empty POST with session-bound X-CSRF-Token. Invalidates server session. Historical OIDC fixture adapter only; Maps production uses /api/v1/maps-session/. */
        post: operations["endBrowserSession"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/countries/{country}/postal-codes/{code}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Postal identity, offices, provenance and availability */
        get: operations["postalCode"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/countries/{country}/postal-codes/{code}/geometry": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Canonical full-precision geometry with source feature identities */
        get: operations["postalGeometry"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/countries/{country}/postal-codes/{code}/neighbors": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Complete compatible graph summaries or explicit missing state */
        get: operations["postalNeighbors"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/countries/{country}/postal-codes/at-point": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Coverage and all canonical boundary matches with explicit ambiguity */
        get: operations["countryPostalAtPoint"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/maps-session/session": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Maps browser session
         * @description Same-origin opaque relay. Java credentials are never returned to the browser. Requires the Maps mTLS gateway; mutations require exact Origin and X-CSRF-Token (logout-proof uses Origin only). Passive session/status never extend idle time.
         */
        get: operations["mapsBrowserSession"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/maps-session/logout-status": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Maps browser logout-status
         * @description Same-origin opaque relay. Java credentials are never returned to the browser. Requires the Maps mTLS gateway; mutations require exact Origin and X-CSRF-Token (logout-proof uses Origin only). Passive session/status never extend idle time.
         */
        get: operations["mapsBrowserLogoutStatus"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/maps-session/otp": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Maps browser otp
         * @description Same-origin opaque relay. Java credentials are never returned to the browser. Requires the Maps mTLS gateway; mutations require exact Origin and X-CSRF-Token (logout-proof uses Origin only). Passive session/status never extend idle time.
         */
        post: operations["mapsBrowserOtp"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/maps-session/login": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Maps browser login
         * @description Same-origin opaque relay. Java credentials are never returned to the browser. Requires the Maps mTLS gateway; mutations require exact Origin and X-CSRF-Token (logout-proof uses Origin only). Passive session/status never extend idle time.
         */
        post: operations["mapsBrowserLogin"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/maps-session/logout": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Maps browser logout
         * @description Same-origin opaque relay. Java credentials are never returned to the browser. Requires the Maps mTLS gateway; mutations require exact Origin and X-CSRF-Token (logout-proof uses Origin only). Passive session/status never extend idle time.
         */
        post: operations["mapsBrowserLogout"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/maps-session/logout-proof": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Maps browser logout-proof
         * @description Same-origin opaque relay. Java credentials are never returned to the browser. Requires the Maps mTLS gateway; mutations require exact Origin and X-CSRF-Token (logout-proof uses Origin only). Passive session/status never extend idle time.
         */
        post: operations["mapsBrowserLogoutProof"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/maps-session/activity": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Maps browser activity
         * @description Same-origin opaque relay. Java credentials are never returned to the browser. Requires the Maps mTLS gateway; mutations require exact Origin and X-CSRF-Token (logout-proof uses Origin only). Passive session/status never extend idle time.
         */
        post: operations["mapsBrowserActivity"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/maps-session/refresh": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Maps browser refresh
         * @description Same-origin opaque relay. Java credentials are never returned to the browser. Requires the Maps mTLS gateway; mutations require exact Origin and X-CSRF-Token (logout-proof uses Origin only). Passive session/status never extend idle time.
         */
        post: operations["mapsBrowserRefresh"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/release/bootstrap": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** One startup document for the active release, revalidated with a strong ETag */
        get: operations["releaseBootstrap"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/places": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The caller's active places in id order
         * @description Private to the signed-in owner. A place is never shared, published, exported or searchable by anyone else.
         */
        get: operations["listPlaces"];
        put?: never;
        /**
         * Save a place
         * @description Private to the signed-in owner. A place is never shared, published, exported or searchable by anyone else. At most one active home, one active work and 500 active places in all.
         */
        post: operations["createPlace"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/places/{id}": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: string;
            };
            cookie?: never;
        };
        /**
         * One active place
         * @description Private to the signed-in owner. A place is never shared, published, exported or searchable by anyone else.
         */
        get: operations["readPlace"];
        /**
         * Replace the whole value of an active place
         * @description An omitted feature_ref removes it.
         */
        put: operations["replacePlace"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/places/{id}/archive": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: string;
            };
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Remove a place from every read
         * @description Frees its Home or Work slot and its place in the limit. Restore undoes it.
         */
        post: operations["archivePlace"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/places/{id}/restore": {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: string;
            };
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Undo an archive
         * @description Refused while another active Home or Work holds the slot, or at the limit.
         */
        post: operations["restorePlace"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/marketplace/map-places": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Places on the map that can be booked
         * @description Exactly one of bbox, q and open. The copy of Food Delivery's published places that Maps keeps; it holds no price, photo, phone number or free time. The other /api/v1/marketplace/ and /api/v1/chat/ paths are passed on to Food Delivery and described by its own contracts.
         */
        get: operations["listBusinessPlaces"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        APIError: {
            error: {
                /** @enum {string} */
                code: "MALFORMED_REQUEST" | "PAYLOAD_TOO_LARGE" | "UNSAFE_NUMBER" | "UNSUPPORTED_MEDIA_TYPE" | "METHOD_NOT_ALLOWED" | "NOT_FOUND" | "NOT_READY" | "DATA_RELEASE_UNAVAILABLE" | "GRAPH_UNAVAILABLE" | "INTERNAL_ERROR" | "UNSUPPORTED_COUNTRY" | "UNKNOWN_POSTAL_CODE" | "GEOMETRY_UNAVAILABLE" | "INCOMPLETE_DATASET" | "RELEASE_MISMATCH" | "POSTAL_UNAVAILABLE" | "COVERAGE_UNAVAILABLE" | "ADJACENCY_UNAVAILABLE" | "TOO_COMPLEX";
                message: string;
                request_id: string;
            };
        };
        Health: {
            /** @enum {string} */
            service: "edge" | "spatial" | "routing";
            /** @constant */
            status: "live";
        };
        Capability: {
            /** @constant */
            available: true;
            /** @constant */
            reason: "RELEASE_ACTIVE";
        } | {
            /** @constant */
            available: false;
            /** @enum {string} */
            reason: "DATA_RELEASE_UNAVAILABLE" | "PUBLIC_MAP_UNBOUND";
        };
        /** @description Immutable public URLs of the active release's map */
        MapURLs: {
            /** Format: uri */
            tilejson: string;
            styles: {
                /** Format: uri */
                streets: string;
                /** Format: uri */
                dark: string;
            };
        };
        Capabilities: {
            /** @constant */
            api_version: "v1";
            /** @constant */
            country_iso: "IN";
            release: null | string;
            release_revision: number;
            features: {
                map: components["schemas"]["Capability"];
                postal: components["schemas"]["Capability"];
                routing: components["schemas"]["Capability"];
                editing: components["schemas"]["Capability"];
                search: components["schemas"]["Capability"];
                terrain: components["schemas"]["Capability"];
            };
            map: null | components["schemas"]["MapURLs"];
        };
        Coordinate: {
            lon: number;
            lat: number;
        };
        RouteRequest: {
            locations: components["schemas"]["Coordinate"][];
            /** @enum {string} */
            profile: "car" | "bicycle" | "pedestrian";
        };
        Ready: {
            /** @enum {string} */
            service: "edge" | "spatial" | "routing";
            /** @constant */
            status: "ready";
        };
        BrowserSession: {
            available: boolean;
            authenticated: boolean;
            mfa: boolean;
            subject?: string;
            /** Format: date-time */
            expires_at?: string;
            csrf?: string;
            /** Format: uri */
            authority?: string;
        };
        BrowserAuthError: {
            /** @constant */
            error: "Authentication could not be completed.";
        };
        PostalSource: {
            /** @enum {string} */
            role: "directory" | "boundaries" | "coverage";
            source_id: string;
            sha256: string;
            effective_at: string | null;
            acquired_at: string | null;
        };
        PostalRelease: {
            release_id: string;
            /** @constant */
            country_iso: "IN";
            /** @enum {string} */
            source_kind: "synthetic" | "admitted";
            directory_release_id: string;
            boundary_release_id: string;
            coverage_release_id: string;
            directory_complete: boolean;
            boundary_complete: boolean;
            sources: components["schemas"]["PostalSource"][];
        };
        PostalOffice: {
            source_office_id: string;
            postal_code: string;
            name: string;
            /** @enum {string} */
            status: "active" | "retired" | "special" | "unknown";
            coordinates?: null | number[];
        };
        PostalCode: {
            /** @constant */
            country_iso: "IN";
            postal_code: string;
            /** @enum {string} */
            status: "active" | "retired" | "special" | "unknown";
            directory_present: boolean;
            geometry_available: boolean;
            dataset_complete: boolean;
            /** @enum {string} */
            state: "AVAILABLE" | "GEOMETRY_UNAVAILABLE" | "INCOMPLETE_DATASET";
            offices: components["schemas"]["PostalOffice"][];
            release: components["schemas"]["PostalRelease"];
        };
        PostalGeometry: {
            /** @constant */
            type: "Feature";
            id: string;
            geometry: {
                /** @constant */
                type: "MultiPolygon";
                coordinates: number[][][][];
            };
            properties: {
                /** @constant */
                country_iso: "IN";
                postal_code: string;
                source_feature_ids: string[];
                dataset_complete: boolean;
                boundary_release_id: string;
            };
            release: components["schemas"]["PostalRelease"];
        };
        PostalNeighbors: {
            target: components["schemas"]["PostalCode"];
            /** @enum {string} */
            state: "COMPLETE" | "COMPLETE_EMPTY";
            /** @constant */
            complete: true;
            adjacency_release_id: string;
            algorithm_version: string;
            neighbors: {
                postal_code: string;
                /** @enum {string} */
                relation: "EDGE_NEIGHBOUR" | "POINT_CONTACT";
                shared_border_m: number;
            }[];
            total_count: number;
            returned_count: number;
            next_cursor: string | null;
        };
        PostalPoint: {
            /** @enum {string} */
            state: "MATCH" | "AMBIGUOUS_MATCH" | "COMPLETE_EMPTY" | "INCOMPLETE_DATASET" | "OUT_OF_COVERAGE";
            supported_coverage: boolean;
            dataset_complete: boolean;
            ambiguous: boolean;
            matches: {
                /** @constant */
                country_iso: "IN";
                postal_code: string;
                on_boundary: boolean;
            }[];
            release: components["schemas"]["PostalRelease"];
        };
        PostalNeighborGeometry: {
            target: components["schemas"]["PostalCode"];
            /** @enum {string} */
            state: "COMPLETE" | "COMPLETE_EMPTY";
            /** @constant */
            complete: true;
            adjacency_release_id: string;
            algorithm_version: string;
            total_count: number;
            returned_count: number;
            next_cursor: string | null;
            /** @constant */
            type: "FeatureCollection";
            features: {
                /** @constant */
                type: "Feature";
                id: string;
                geometry: {
                    /** @constant */
                    type: "MultiPolygon";
                    coordinates: number[][][][];
                };
                properties: {
                    /** @constant */
                    country_iso: "IN";
                    postal_code: string;
                    /** @enum {unknown} */
                    relation: "EDGE_NEIGHBOUR" | "POINT_CONTACT";
                    shared_border_m: number;
                    boundary_release_id: string;
                };
            }[];
        };
        /** @description The same document v1/context returns */
        ReleaseContext: {
            /** @constant */
            contract: 1;
            release: string;
            /**
             * Format: date-time
             * @description Moves in steps of a twenty-fourth of the session window, so an unchanged release keeps an unchanged document. Never later than the window allows.
             */
            expires_at_utc: string;
            synthetic: boolean;
            services: {
                graph: string;
                tiles: string;
                search: string;
                postal?: string;
            };
            source_times?: {
                /** Format: date-time */
                tiles?: string;
                /** Format: date-time */
                search?: string;
            };
        };
        /** @description The active set's graph/capabilities document, unchanged */
        ReleaseRouteCapabilities: {
            /** @enum {string} */
            scope: "country_development" | "regional_development" | "inactive_synthetic_validated_profiles";
            graph_release: string;
            coverage_snapshot: string;
            profile_gate: string;
            /** @constant */
            production_admitted: false;
            /** @constant */
            eta_model: "static_model";
            /** @constant */
            live_traffic: false;
            /** @constant */
            departure_time: false;
            ferry_exclusion: boolean;
            modes: {
                profile: string;
                available: boolean;
                reason: string;
            }[];
        } & {
            [key: string]: unknown;
        };
        ReleaseSearchOptions: {
            /** @constant */
            version: 1;
            /** @enum {string} */
            scope: "regional_development" | "country_development";
            /** @constant */
            production_admitted: false;
            /** @enum {string} */
            postal_boundaries: "regional_development" | "selected_original_source_development";
        } & {
            [key: string]: unknown;
        };
        ReleaseAttribution: {
            /** @constant */
            version: 1;
            notices: {
                services: ("graph" | "tiles" | "search" | "postal")[];
                text: string;
                source_sha256: string;
            }[];
        };
        /** @description The release.json of the public asset release this set is served beside */
        AssetRelease: {
            /** @constant */
            version: 1;
            revision: string;
            /** Format: uri */
            asset_url: string;
            /** Format: uri */
            tilejson: string;
            files: {
                [key: string]: {
                    sha256: string;
                    content_type: string;
                };
            };
            synthetic: boolean;
            production_admitted: boolean;
        };
        /** @description Everything the browser needs to construct the map, at most 16384 bytes. search_options and attribution are null when the server has none. assets is null when the set serves its own tiles or the asset release could not be read; the browser then reads release.json itself. */
        ReleaseBootstrap: {
            /** @constant */
            version: 1;
            base: string;
            context: components["schemas"]["ReleaseContext"];
            route_capabilities: components["schemas"]["ReleaseRouteCapabilities"];
            search_options: null | components["schemas"]["ReleaseSearchOptions"];
            attribution: null | components["schemas"]["ReleaseAttribution"];
            assets: null | components["schemas"]["AssetRelease"];
            features: {
                map: components["schemas"]["Capability"];
                postal: components["schemas"]["Capability"];
                routing: components["schemas"]["Capability"];
                editing: components["schemas"]["Capability"];
                search: components["schemas"]["Capability"];
                terrain: components["schemas"]["Capability"];
            };
            /** @description Whether the set's search service holds a type-ahead index. The browser asks for suggestions only when available. */
            suggest: components["schemas"]["Capability"];
        };
        ReleaseRefusal: {
            /** @enum {string} */
            code: "RELEASE_UNAVAILABLE" | "RELEASE_RELOAD_REQUIRED" | "RELEASE_BUSY";
            remedy: string;
        };
        PlaceInput: {
            /** @description 1 to 64 UTF-8 bytes (not characters), not blank, without control characters. */
            label: string;
            /** @enum {string} */
            kind: "home" | "work" | "starred";
            /** @description The public map feature the place was saved from. Never resolved by this resource. */
            feature_ref?: string;
            /** @description [longitude, latitude] in degrees, returned exactly as stored. */
            point: [
                number,
                number
            ];
        };
        Place: {
            id: string;
            revision: number;
            /** @description 1 to 64 UTF-8 bytes (not characters), not blank, without control characters. */
            label: string;
            /** @enum {string} */
            kind: "home" | "work" | "starred";
            /** @description The public map feature the place was saved from. Never resolved by this resource. */
            feature_ref?: string;
            /** @description [longitude, latitude] in degrees, returned exactly as stored. */
            point: [
                number,
                number
            ];
            created_at: string;
            updated_at: string;
        };
        PlacePage: {
            items: components["schemas"]["Place"][];
            /** @description Pass as after for the next page. Absent on the last page. */
            next_after?: string;
        };
        /** @description Proof of one committed command, the same for every replay of its key. It holds no label or coordinate. */
        PlaceReceipt: {
            event_id: string;
            resource_id: string;
            revision: number;
            epoch: number;
        };
        PlaceError: {
            error: {
                /** @enum {string} */
                code: "MALFORMED_REQUEST" | "AUTHENTICATION_REQUIRED" | "DENIED" | "NOT_FOUND" | "METHOD_NOT_ALLOWED" | "IDEMPOTENCY_CONFLICT" | "PLACE_KIND_TAKEN" | "PLACE_LIMIT" | "PLACE_ACTIVE" | "STALE_REVISION" | "PRECONDITION_REQUIRED" | "PAYLOAD_TOO_LARGE" | "UNSUPPORTED_MEDIA_TYPE" | "PLACES_UNAVAILABLE";
                message: string;
                request_id: string;
            };
        };
        /** @description The session guard answers before the resource does, in its own shape. */
        PlaceSessionRefusal: {
            /** @enum {string} */
            code: "SIGN_IN_REQUIRED" | "ADMISSION_EXCEEDED" | "AUTHORITY_UNAVAILABLE";
        };
        BusinessPlace: {
            /** Format: uuid */
            id: string;
            kind: string;
            name: string;
            categories: string[];
            /** @description longitude, latitude */
            point: number[];
            time_zone: string;
            hours: {
                day: number;
                opens: string;
                closes: string;
            }[];
            open_place_id?: string;
        };
        BusinessPlaces: {
            places: components["schemas"]["BusinessPlace"][];
            total: number;
            /**
             * @description list_kept: Food Delivery's whole list was suddenly short, so the older copy stays
             * @enum {unknown}
             */
            state: "current" | "list_kept";
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    health: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Live process */
            200: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Health"];
                };
            };
            /** @description Malformed request */
            400: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unknown endpoint */
            404: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported method */
            405: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Request exceeds byte limit */
            413: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported content type */
            415: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsafe JSON number */
            422: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unexpected failure with a safe correlated error. */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Dependency/release unavailable */
            503: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
        };
    };
    readiness: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description All required process-owned checks are current and ready */
            200: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Ready"];
                };
            };
            /** @description Malformed request */
            400: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unknown endpoint */
            404: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported method */
            405: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Request exceeds byte limit */
            413: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported content type */
            415: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsafe JSON number */
            422: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unexpected failure with a safe correlated error. */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Dependency/release unavailable */
            503: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
        };
    };
    capabilities: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Capabilities of the active release (no-store); release is null when none is active */
            200: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Capabilities"];
                };
            };
            /** @description Malformed request */
            400: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unknown endpoint */
            404: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported method */
            405: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Request exceeds byte limit */
            413: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported content type */
            415: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsafe JSON number */
            422: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unexpected failure with a safe correlated error. */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Dependency/release unavailable */
            503: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
        };
    };
    postalAtPoint: {
        parameters: {
            query: {
                lon: number;
                lat: number;
                release_id?: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Release-pinned public postal data */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PostalPoint"];
                };
            };
            /** @description Malformed request */
            400: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unknown endpoint */
            404: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported method */
            405: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Postal state conflict */
            409: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Request exceeds byte limit */
            413: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported content type */
            415: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Response or candidate complexity limit exceeded */
            422: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unexpected failure with a safe correlated error. */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Dependency/release unavailable */
            503: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
        };
    };
    calculateRoute: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RouteRequest"];
            };
        };
        responses: {
            /** @description Malformed request */
            400: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unknown endpoint */
            404: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported method */
            405: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Request exceeds byte limit */
            413: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported content type */
            415: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsafe JSON number */
            422: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unexpected failure with a safe correlated error. */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Dependency/release unavailable */
            503: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
        };
    };
    browserSession: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Server-held browser session projection; never OIDC tokens */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BrowserSession"];
                };
            };
            /** @description Invalid query or method; configured or disabled identity error */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"] | components["schemas"]["BrowserAuthError"];
                };
            };
            /** @description Unsupported method */
            405: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Identity policy/provider unavailable; no authenticated fallback */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BrowserAuthError"];
                };
            };
        };
    };
    beginBrowserLogin: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Redirect to configured provider; Secure HttpOnly pending cookie */
            303: {
                headers: {
                    Location?: string;
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Rejected origin/query/body */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BrowserAuthError"];
                };
            };
            /** @description Unsupported method */
            405: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BrowserAuthError"];
                };
            };
            /** @description Provider/policy/state quota unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BrowserAuthError"];
                };
            };
        };
    };
    completeBrowserLogin: {
        parameters: {
            query?: {
                state?: string;
                code?: string;
                iss?: string;
                session_state?: string;
                error?: string;
                error_description?: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Verified login redirects to the exact clean app location */
            303: {
                headers: {
                    Location?: string;
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Malformed callback */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BrowserAuthError"];
                };
            };
            /** @description Failed or replayed transaction */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BrowserAuthError"];
                };
            };
            /** @description Authenticated subject conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BrowserAuthError"];
                };
            };
            /** @description Provider/policy/session quota unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BrowserAuthError"];
                };
            };
        };
    };
    endBrowserSession: {
        parameters: {
            query?: never;
            header: {
                "X-CSRF-Token": string;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Session invalidated; Secure cookies cleared */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Invalid origin/session/CSRF proof */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BrowserAuthError"];
                };
            };
            /** @description Unsupported method */
            405: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BrowserAuthError"];
                };
            };
            /** @description Identity authority policy unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BrowserAuthError"];
                };
            };
        };
    };
    postalCode: {
        parameters: {
            query?: {
                release_id?: string;
            };
            header?: never;
            path: {
                country: "IN";
                code: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Release-pinned public postal data */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PostalCode"];
                };
            };
            /** @description Malformed request */
            400: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unknown endpoint */
            404: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported method */
            405: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Postal state conflict */
            409: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Request exceeds byte limit */
            413: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported content type */
            415: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Response or candidate complexity limit exceeded */
            422: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unexpected failure with a safe correlated error. */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Dependency/release unavailable */
            503: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
        };
    };
    postalGeometry: {
        parameters: {
            query?: {
                release_id?: string;
            };
            header?: {
                "If-None-Match"?: string;
            };
            path: {
                country: "IN";
                code: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Release-pinned public postal data */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/geo+json": components["schemas"]["PostalGeometry"];
                };
            };
            /** @description Canonical representation matches If-None-Match; empty body */
            304: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Malformed request */
            400: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unknown endpoint */
            404: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported method */
            405: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Postal state conflict */
            409: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Request exceeds byte limit */
            413: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported content type */
            415: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Response or candidate complexity limit exceeded */
            422: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unexpected failure with a safe correlated error. */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Dependency/release unavailable */
            503: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
        };
    };
    postalNeighbors: {
        parameters: {
            query?: {
                release_id?: string;
                include_corners?: boolean;
                include_geometry?: boolean;
                format?: "geojson";
                limit?: number;
                cursor?: string;
            };
            header?: {
                "If-None-Match"?: string;
            };
            path: {
                country: "IN";
                code: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Release-pinned public postal data */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PostalNeighbors"];
                    "application/geo+json": components["schemas"]["PostalNeighborGeometry"];
                };
            };
            /** @description Canonical representation matches If-None-Match; empty body */
            304: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Malformed request */
            400: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unknown endpoint */
            404: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported method */
            405: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Postal state conflict */
            409: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Request exceeds byte limit */
            413: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported content type */
            415: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Response or candidate complexity limit exceeded */
            422: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unexpected failure with a safe correlated error. */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Dependency/release unavailable */
            503: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
        };
    };
    countryPostalAtPoint: {
        parameters: {
            query: {
                lon: number;
                lat: number;
                release_id?: string;
            };
            header?: never;
            path: {
                country: "IN";
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Release-pinned public postal data */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PostalPoint"];
                };
            };
            /** @description Malformed request */
            400: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unknown endpoint */
            404: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported method */
            405: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Postal state conflict */
            409: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Request exceeds byte limit */
            413: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported content type */
            415: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Response or candidate complexity limit exceeded */
            422: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unexpected failure with a safe correlated error. */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Dependency/release unavailable */
            503: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
        };
    };
    mapsBrowserSession: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Completed operation */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BrowserSession"];
                };
            };
            /** @description Malformed request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Session inactive */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Origin or CSRF refused */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Admission exhausted */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Current authority unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    mapsBrowserLogoutStatus: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Completed operation */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Malformed request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Session inactive */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Origin or CSRF refused */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Admission exhausted */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Current authority unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    mapsBrowserOtp: {
        parameters: {
            query?: never;
            header: {
                "X-CSRF-Token": string;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": {
                    phone_number: string;
                };
            };
        };
        responses: {
            /** @description Completed operation */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Malformed request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Session inactive */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Origin or CSRF refused */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Admission exhausted */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Current authority unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    mapsBrowserLogin: {
        parameters: {
            query?: never;
            header: {
                "X-CSRF-Token": string;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": {
                    phone_number: string;
                    otp: string;
                    device_info?: string;
                    os?: string;
                    browser?: string;
                    /** Format: uuid */
                    replace_session_id?: string;
                };
            };
        };
        responses: {
            /** @description Completed operation */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Malformed request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Session inactive */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Origin or CSRF refused */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Verified account session limit; bounded choices for explicit replacement */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Admission exhausted */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Current authority unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    mapsBrowserLogout: {
        parameters: {
            query?: never;
            header: {
                "X-CSRF-Token": string;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Completed operation */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Malformed request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Session inactive */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Origin or CSRF refused */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Admission exhausted */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Current authority unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    mapsBrowserLogoutProof: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Completed operation */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Malformed request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Session inactive */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Origin or CSRF refused */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Admission exhausted */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Current authority unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    mapsBrowserActivity: {
        parameters: {
            query?: never;
            header: {
                "X-CSRF-Token": string;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Completed operation */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Malformed request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Session inactive */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Origin or CSRF refused */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Admission exhausted */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Current authority unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    mapsBrowserRefresh: {
        parameters: {
            query?: never;
            header: {
                "X-CSRF-Token": string;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Completed operation */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Malformed request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Session inactive */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Origin or CSRF refused */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Admission exhausted */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Current authority unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    releaseBootstrap: {
        parameters: {
            query?: never;
            header?: {
                "If-None-Match"?: string;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description The active release startup document */
            200: {
                headers: {
                    "X-Request-ID"?: string;
                    /** @description SHA-256 of the exact document bytes */
                    ETag?: string;
                    "Cache-Control"?: "no-cache";
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReleaseBootstrap"];
                };
            };
            /** @description The document the client holds is still current */
            304: {
                headers: {
                    "X-Request-ID"?: string;
                    /** @description SHA-256 of the exact document bytes */
                    ETag?: string;
                    "Cache-Control"?: "no-cache";
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Any method but GET, or any query */
            400: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        error: {
                            /** @constant */
                            code: "MALFORMED_REQUEST";
                            message: string;
                        };
                    };
                };
            };
            /** @description The active release changed under the request; the same refusal v1/context gives (no-store) */
            409: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReleaseRefusal"];
                };
            };
            /** @description Too many requests in flight; the same refusal v1/context gives (no-store) */
            429: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReleaseRefusal"];
                };
            };
            /** @description No complete active release; the same refusal v1/context gives (no-store) */
            503: {
                headers: {
                    "X-Request-ID"?: string;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReleaseRefusal"];
                };
            };
        };
    };
    listPlaces: {
        parameters: {
            query?: {
                after?: string;
                limit?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description One page */
            200: {
                headers: {
                    /** @description Private cache identity: caller, revisions and authorisation revision. Never equal for two callers. */
                    "X-Maps-Cache-Key"?: string;
                    "Cache-Control"?: "private, no-store";
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlacePage"];
                };
            };
            /** @description Malformed request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description No current session. The same answer for every ID */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"] | components["schemas"]["PlaceSessionRefusal"];
                };
            };
            /** @description Origin or CSRF refused, or this account may not use saved places */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"] | components["schemas"]["BrowserAuthError"];
                };
            };
            /** @description Unsupported method */
            405: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description Admission exhausted */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceSessionRefusal"];
                };
            };
            /** @description Authority or storage unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"] | components["schemas"]["PlaceSessionRefusal"];
                };
            };
            /** @description The request ran out of time. Retry with the same key */
            504: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
        };
    };
    createPlace: {
        parameters: {
            query?: never;
            header: {
                /** @description Session CSRF token */
                "X-CSRF-Token": string;
                /** @description One key per command. A retry with the same key and body returns the first receipt. */
                "Idempotency-Key": string;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PlaceInput"];
            };
        };
        responses: {
            /** @description Saved */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceReceipt"];
                };
            };
            /** @description Malformed request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description No current session. The same answer for every ID */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"] | components["schemas"]["PlaceSessionRefusal"];
                };
            };
            /** @description Origin or CSRF refused, or this account may not use saved places */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"] | components["schemas"]["BrowserAuthError"];
                };
            };
            /** @description IDEMPOTENCY_CONFLICT: the key was used for another command. PLACE_KIND_TAKEN: an active Home or Work exists. PLACE_LIMIT: 500 active places. PLACE_ACTIVE: restore of a place that is not archived */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description Request exceeds 4096 bytes */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description Unsupported content type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description Admission exhausted */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceSessionRefusal"];
                };
            };
            /** @description Authority or storage unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"] | components["schemas"]["PlaceSessionRefusal"];
                };
            };
            /** @description The request ran out of time. Retry with the same key */
            504: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
        };
    };
    readPlace: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description The place */
            200: {
                headers: {
                    ETag?: string;
                    /** @description Private cache identity: caller, revisions and authorisation revision. Never equal for two callers. */
                    "X-Maps-Cache-Key"?: string;
                    "Cache-Control"?: "private, no-store";
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Place"];
                };
            };
            /** @description Malformed request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description No current session. The same answer for every ID */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"] | components["schemas"]["PlaceSessionRefusal"];
                };
            };
            /** @description Origin or CSRF refused, or this account may not use saved places */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"] | components["schemas"]["BrowserAuthError"];
                };
            };
            /** @description No such place for this caller. An ID that is unknown, belongs to someone else, is archived, names another kind of resource, or whose caller lost access gets identical bytes */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description Unsupported method */
            405: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description Admission exhausted */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceSessionRefusal"];
                };
            };
            /** @description Authority or storage unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"] | components["schemas"]["PlaceSessionRefusal"];
                };
            };
            /** @description The request ran out of time. Retry with the same key */
            504: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
        };
    };
    replacePlace: {
        parameters: {
            query?: never;
            header: {
                /** @description Session CSRF token */
                "X-CSRF-Token": string;
                /** @description One key per command. A retry with the same key and body returns the first receipt. */
                "Idempotency-Key": string;
                /** @description The ETag of the revision being changed. */
                "If-Match": string;
            };
            path: {
                id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PlaceInput"];
            };
        };
        responses: {
            /** @description Replaced */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceReceipt"];
                };
            };
            /** @description Malformed request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description No current session. The same answer for every ID */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"] | components["schemas"]["PlaceSessionRefusal"];
                };
            };
            /** @description Origin or CSRF refused, or this account may not use saved places */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"] | components["schemas"]["BrowserAuthError"];
                };
            };
            /** @description No such place for this caller. An ID that is unknown, belongs to someone else, is archived, names another kind of resource, or whose caller lost access gets identical bytes */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description IDEMPOTENCY_CONFLICT: the key was used for another command. PLACE_KIND_TAKEN: an active Home or Work exists. PLACE_LIMIT: 500 active places. PLACE_ACTIVE: restore of a place that is not archived */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description The place changed since the revision in If-Match */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description Request exceeds 4096 bytes */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description Unsupported content type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description If-Match is required */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description Admission exhausted */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceSessionRefusal"];
                };
            };
            /** @description Authority or storage unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"] | components["schemas"]["PlaceSessionRefusal"];
                };
            };
            /** @description The request ran out of time. Retry with the same key */
            504: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
        };
    };
    archivePlace: {
        parameters: {
            query?: never;
            header: {
                /** @description Session CSRF token */
                "X-CSRF-Token": string;
                /** @description One key per command. A retry with the same key and body returns the first receipt. */
                "Idempotency-Key": string;
                /** @description The ETag of the revision being changed. */
                "If-Match": string;
            };
            path: {
                id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": Record<string, never>;
            };
        };
        responses: {
            /** @description Done */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceReceipt"];
                };
            };
            /** @description Malformed request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description No current session. The same answer for every ID */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"] | components["schemas"]["PlaceSessionRefusal"];
                };
            };
            /** @description Origin or CSRF refused, or this account may not use saved places */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"] | components["schemas"]["BrowserAuthError"];
                };
            };
            /** @description No such place for this caller. An ID that is unknown, belongs to someone else, is archived, names another kind of resource, or whose caller lost access gets identical bytes */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description IDEMPOTENCY_CONFLICT: the key was used for another command. PLACE_KIND_TAKEN: an active Home or Work exists. PLACE_LIMIT: 500 active places. PLACE_ACTIVE: restore of a place that is not archived */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description The place changed since the revision in If-Match */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description Request exceeds 4096 bytes */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description Unsupported content type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description If-Match is required */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description Admission exhausted */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceSessionRefusal"];
                };
            };
            /** @description Authority or storage unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"] | components["schemas"]["PlaceSessionRefusal"];
                };
            };
            /** @description The request ran out of time. Retry with the same key */
            504: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
        };
    };
    restorePlace: {
        parameters: {
            query?: never;
            header: {
                /** @description Session CSRF token */
                "X-CSRF-Token": string;
                /** @description One key per command. A retry with the same key and body returns the first receipt. */
                "Idempotency-Key": string;
                /** @description The ETag of the revision being changed. */
                "If-Match": string;
            };
            path: {
                id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": Record<string, never>;
            };
        };
        responses: {
            /** @description Done */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceReceipt"];
                };
            };
            /** @description Malformed request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description No current session. The same answer for every ID */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"] | components["schemas"]["PlaceSessionRefusal"];
                };
            };
            /** @description Origin or CSRF refused, or this account may not use saved places */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"] | components["schemas"]["BrowserAuthError"];
                };
            };
            /** @description No such place for this caller. An ID that is unknown, belongs to someone else, is archived, names another kind of resource, or whose caller lost access gets identical bytes */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description IDEMPOTENCY_CONFLICT: the key was used for another command. PLACE_KIND_TAKEN: an active Home or Work exists. PLACE_LIMIT: 500 active places. PLACE_ACTIVE: restore of a place that is not archived */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description The place changed since the revision in If-Match */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description Request exceeds 4096 bytes */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description Unsupported content type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description If-Match is required */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
            /** @description Admission exhausted */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceSessionRefusal"];
                };
            };
            /** @description Authority or storage unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"] | components["schemas"]["PlaceSessionRefusal"];
                };
            };
            /** @description The request ran out of time. Retry with the same key */
            504: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlaceError"];
                };
            };
        };
    };
    listBusinessPlaces: {
        parameters: {
            query?: {
                /** @description west,south,east,north of a view of a town or less */
                bbox?: string;
                /** @description A name; every word begins a word of the place */
                q?: string;
                /** @description The id of a place in the open map data that a provider said is theirs */
                open?: string;
                /** @description With q and lat: the nearest first */
                lon?: number;
                /** @description With q and lon */
                lat?: number;
                /** @description At most 200 of a view and 10 for a name; 3 for a name when it is left out */
                limit?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description The places, and how many there are */
            200: {
                headers: {
                    "Cache-Control"?: "public, max-age=30";
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BusinessPlaces"];
                };
            };
            /** @description Malformed question */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description The caller is not the gateway */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description This Maps has no services door */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description Unsupported method */
            405: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description ZOOM_IN: the view is too wide */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
            /** @description PLACES_UNAVAILABLE: no news from Food Delivery for a day */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["APIError"];
                };
            };
        };
    };
}
