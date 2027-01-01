// Package marketplace relays the services screens (find, book and chat with a plumber, a doctor, ...) to the services door
// of the Food Delivery platform, which owns them. Maps stores nothing of what passes here and logs only the operation.
package marketplace

import (
	"net/http"
	"regexp"
	"strings"
)

// route is one thing the browser may ask. Its door side is the same path, but for the two commands that the door knows by
// another method: every command is a POST here, because the Maps gateway admits only GET and POST.
type route struct {
	operation string // the name in the log; a path holds ids
	method    string
	path      *regexp.Regexp
	query     []string
	person    bool  // needs somebody who is signed in
	limit     int64 // of the body
	// How the door calls it, where that differs.
	doorMethod string
	doorPath   func(string) string
}

const (
	// commandBytes is above the largest booking with an address and words.
	commandBytes = 16 << 10
	// fileBytes is what the chat takes for one photo or paper with its frame.
	fileBytes = 6 << 20
	id        = `[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}`
)

func pattern(path string) *regexp.Regexp {
	return regexp.MustCompile("^" + strings.ReplaceAll(path, "{id}", id) + "$")
}
func read(operation, path string, person bool, query ...string) route {
	return route{operation: operation, method: http.MethodGet, path: pattern(path), person: person, query: query}
}
func command(operation, path string) route {
	return route{operation: operation, method: http.MethodPost, path: pattern(path), person: true, limit: commandBytes}
}

// routes is the whole list; the door has the same one (PartnerRoutes in ApiGateway), and refuses what is not on its own.
var routes = func() []route {
	search := command("search", "/api/v1/marketplace/providers/search")
	search.person = false
	markRead := command("chat-read", "/api/v1/chat/sessions/{id}/read")
	markRead.doorMethod = http.MethodPut
	unblock := command("chat-unblock", "/api/v1/chat/sessions/{id}/unblock")
	unblock.doorMethod, unblock.limit = http.MethodDelete, 0
	unblock.doorPath = func(path string) string { return strings.TrimSuffix(path, "/unblock") + "/block" }
	file := command("chat-file-send", "/api/v1/chat/sessions/{id}/files")
	file.limit, file.query = fileBytes, []string{"clientMessageId"}
	return []route{
		read("categories", "/api/v1/marketplace/categories", false, "q", "lang"),
		search,
		read("profile", "/api/v1/marketplace/providers/{id}", false),
		read("slots", "/api/v1/marketplace/providers/{id}/slots", true, "offering", "from", "days"),
		command("reach", "/api/v1/marketplace/providers/{id}/reach"),
		read("photos", "/api/v1/marketplace/providers/{id}/photos", true),
		command("photo-report", "/api/v1/marketplace/photos/{id}/reports"),
		command("wish", "/api/v1/marketplace/service-wishes"),
		command("enquiry", "/api/v1/marketplace/enquiries"),
		read("bookings", "/api/v1/marketplace/bookings", true, "past", "page"),
		command("booking-hold", "/api/v1/marketplace/bookings"),
		read("booking", "/api/v1/marketplace/bookings/{id}", true),
		command("booking-confirm", "/api/v1/marketplace/bookings/{id}/confirm"),
		command("booking-cancel", "/api/v1/marketplace/bookings/{id}/cancel"),
		command("booking-reschedule", "/api/v1/marketplace/bookings/{id}/reschedule"),
		command("booking-answer", "/api/v1/marketplace/bookings/{id}/answer-suggestion"),
		command("booking-problem", "/api/v1/marketplace/bookings/{id}/problem"),
		command("booking-objection", "/api/v1/marketplace/bookings/{id}/objection"),
		command("chat-open", "/api/v1/chat/sessions"),
		read("chat-inbox", "/api/v1/chat/inbox", true, "before", "beforeId"),
		read("chat-history", "/api/v1/chat/sessions/{id}/history", true, "after", "before", "limit"),
		command("chat-send", "/api/v1/chat/sessions/{id}/messages"),
		markRead,
		file,
		read("chat-file", "/api/v1/chat/sessions/{id}/files/{id}", true),
		command("chat-block", "/api/v1/chat/sessions/{id}/block"),
		unblock,
		command("chat-report", "/api/v1/chat/sessions/{id}/reports"),
	}
}()

// find returns the route of a request. known says that the path exists, though perhaps with another method.
func find(r *http.Request) (found route, ok, known bool) {
	if r.URL.RawPath != "" { // a path with a coded character fits nothing
		return route{}, false, false
	}
	for _, one := range routes {
		if one.path.MatchString(r.URL.Path) {
			if known = true; one.method == r.Method {
				return one, true, true
			}
		}
	}
	return route{}, false, known
}

func (t route) toDoor(path string) (string, string) {
	method := t.method
	if t.doorMethod != "" {
		method = t.doorMethod
	}
	if t.doorPath != nil {
		path = t.doorPath(path)
	}
	return method, path
}
