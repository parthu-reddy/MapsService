package main

import (
	_ "embed"
	"encoding/json"
	"strings"

	"mapsservice.local/maps/internal/suggest"
)

// Overture's suppliers file many housing societies as historic sites or as property agents. Their names tell most of
// them apart, and the address some more: a building's address repeats its name or gives a house number.
const (
	housing    = "building:apartments"    // a housing word says so
	likelyHome = "overture:likely_home"   // it reads like a building, and like nothing else
	historic   = "overture:historic_site" // the two kinds this is about
	agent      = "overture:real_estate_service"
)

//go:embed homes.json
var homesJSON []byte

var homeWords = func() (w struct{ Housing, Always, Agent, Other []string }) {
	if e := json.Unmarshal(homesJSON, &w); e != nil {
		panic(e)
	}
	return w
}()

func any1(name string, words []string) bool {
	for _, w := range words {
		if strings.Contains(" "+name+" ", " "+w+" ") {
			return true
		}
	}
	return false
}

// kindOf is the category an Overture place gets here.
func kindOf(p overturePlace) string {
	if p.Category != historic && p.Category != agent {
		return p.Category
	}
	name := suggest.Normalize(p.Name)
	if any1(name, homeWords.Always) {
		return housing
	}
	if any1(name, homeWords.Agent) {
		return p.Category
	}
	if any1(name, homeWords.Housing) && !any1(name, []string{"clock", "water", "mobile", "bsnl", "airtel", "office"}) {
		return housing
	}
	words := strings.Fields(name)
	// One word is as often a village or a person; a website is an agent's or a builder's.
	if len(words) < 2 || len(words) > 5 || p.Website != "" || any1(name, homeWords.Other) || strings.ContainsFunc(name, func(r rune) bool { return r > 'z' }) {
		return p.Category
	}
	address := suggest.Normalize(p.Address)
	if !strings.ContainsAny(address, "0123456789") && !strings.HasPrefix(address, name+" ") {
		return p.Category
	}
	return likelyHome
}

// buildingKind is the category of an OpenStreetMap building: many societies are mapped as a building of no kind. A
// "tower" is as often an office there.
func buildingKind(p osmPlace) string {
	name := suggest.Normalize(p.Names["name"])
	if p.Category == "building:yes" && (any1(name, homeWords.Always) || any1(name, homeWords.Housing) &&
		!any1(name, []string{"tower", "towers"}) && !any1(name, homeWords.Agent) && !any1(name, homeWords.Other)) {
		return housing
	}
	return p.Category
}
