# Phase 1: mistakes and improvements

Results on 27 December 2026, on this Mac: 58 of 60 mistyped names in the first three, 2 of 40 made-up names found something, 0 of 391 sample names further down. One query took 7 ms at the median and
18 ms at the 95th percentile for mistyped names, 2 and 16 ms while a name is being typed, 7 and 28 ms for the sample; the slowest took 89 ms. The time of the old code was not split per query, so the
share of the second pass is not known.

- **The plan's rule missed the place the plan was written for.** "Keerthi Redezvour" has no housing word. Run a rule on its motivating example before writing the rest around it.
- **Three of my own cases were wrong.** One had rounded coordinates, one named a place whose point in the index is 6.5 km from the one in the sample, and "laxmi apartments" is a real name, so its exact
  answers are right. The first two were corrected; the third stays and counts as a miss.
- **"Fewer mistakes first" was wrong on real data.** It read well and passed on five rows. With India loaded, "sidharth apartment" gave a place 240 km away. Order by what a result is worth.
- **Two planted defects survived at first.** "Another first letter" was also refused by the way words are looked up, so the check behind it was untested; and the test for whole names used a name whose
  score was lower anyway. Both tests now aim at the one rule.
- **Still missed:** a 6-letter word with two mistakes ("enclev" for "enclave"), by design. Allowing two there finds more made-up names.
- **One made-up name still finds something near** ("eversnoot apartments": Eversweet Apartments). The page says that nothing is spelled exactly like that.
- Pitfalls read and applied: CP-002, CP-018, CP-066, CP-110, CP-126, CP-132, CP-145, CP-149, CP-164.
