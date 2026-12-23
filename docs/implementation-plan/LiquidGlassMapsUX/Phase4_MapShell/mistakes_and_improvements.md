# Phase 4: mistakes and improvements

- **The older browser tests were left to the end.** 37 specs looked for the old sidebar, so every suite broke at once. Move the main journey's spec with the package that moves its panel.
- **Suites that stop at the first failure hid the rest.** Collect every failure once while fixing, then run once as configured.
- **Tests pressed "Retry map" on a healthy map,** which the new page hides by design. They now lose the graphics context for real first (`rebuildMap`).
- **Runners need images this Mac does not have.** Search needs Nominatim, sign-in needs Keycloak. Check the images before planning a local run; otherwise plan one check on staging.
- **Two faults showed only on the phone** (P4.7), so one short iPhone run per phase stays.
- **Testing grew far beyond the change,** and the estimate slipped from 4 pm to 9 pm. The user limited it to the few main things.
