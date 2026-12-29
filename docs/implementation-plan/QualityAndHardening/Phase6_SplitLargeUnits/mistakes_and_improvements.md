# Phase 6: mistakes and improvements

| What happened | What to do next time |
| --- | --- |
| The split of the import lost the refusal of a source file that grows past its limit: `if n > limit {}` stayed, empty. About 14,000 compared scenarios had no such file. `staticcheck` found it before it was pushed. | Old beside new shows only what the scenarios reach. Also compare the refusals of both versions as a list, and run the static check on each unit (CP-184). |
| The plan asked for a coverage of 65 to 75 % for whole packages. The split could not give it. | Say per file what the unit tests reach, and name the native suite that covers the rest. |
| A test failed twice on a busy Mac and was first taken for a slow machine. Run 240 times under load it failed 13 times, and the cause was real: a child born while its process group is killed can miss the signal. The first repair covered only children that hold the output pipe, because the test had only such a child; the review found the others (CP-185). | Repeat a test that fails now and then under load, and read the cause, before calling it uneven. Then ask which case the test does not have. |
| Two planted defects changed nothing that a test could see, and two showed a missing assertion. | A defect that is not caught is a question about the test and about the defect; answer both. |

What worked: recorded answers of the old code, and the same random input through the old and the new package.
