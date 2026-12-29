# Phase 4: mistakes and improvements

| What happened | What to do next time |
| --- | --- |
| The design budget counted differently on the hosted runner's Python, so the first run there failed. | A gate must not depend on the version of the machine's tools (CP-182). |
| The coverage floors were set for whole packages. In several, what is untested is SQL that only the native suites run, so splitting a handler could not reach the floor. | Set a floor where the change is: per file that is split (phase 6). |
| `staticcheck` was added last, after the units had been split. On its first run over the split code it found a lost refusal that no test had seen. | Put the static check in before the large changes, not after them. |

What worked: a budget that may only fall needs no argument about a "good" number.
