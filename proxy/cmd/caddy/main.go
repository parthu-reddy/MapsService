// Command caddy is the Maps front proxy: Caddy at the pinned commit with its standard modules and the Maps admission
// handler (deploy/Dockerfile.proxy).
package main

import (
	caddycmd "github.com/caddyserver/caddy/v2/cmd"

	_ "github.com/caddyserver/caddy/v2/modules/standard"

	_ "mapsservice.local/proxy/admission"
)

func main() {
	caddycmd.Main()
}
