# Phase 2: mistakes and improvements

| What happened | What to do next time |
| --- | --- |
| The live tiles of October lacked four states, and the fix had been in the source since November. Nobody had rebuilt them. | A fix in a builder is done when its output is rebuilt, or the open rebuild is written down where the next build is planned. |
| Closing an area's outline from its lines also drew a country line along the Line of Control and provinces of neighbours. | Compare the new archive with the live one, line by line and name by name, before the review. A rule that adds missing things also adds unwanted ones. |
| The engine's "0 errors" covered only the second of two build steps. | Ask what a count covers. Print it for every step, and refuse a step that says nothing. |
| The push wrote over the file that the tile server was reading. | Each version has its own folder, named after its hash (CP-180). |

What worked: a gate that was first seen to refuse the archive that was live, and one small extract through the whole path before India.
