package metadata

import "regexp"

var keyPattern = regexp.MustCompile(`^[A-Za-z0-9_-]{16,128}$`)
var uuidPattern = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)
