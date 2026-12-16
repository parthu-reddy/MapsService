# Phase 1 validation

Automated, run from the repository root:

```bash
python3 -m unittest tests/performance/test_p14_oracle.py tests/performance/test_p14_record.py tests/performance/test_load_users.py tests/performance/test_p13_oracle.py
```

```bash
.tools/node-darwin-arm64/bin/node --test tests/performance/p14-load.test.mjs
```

(The node binary is whichever the existing P14 node tests use. Run it the way `scripts/testing/mutate.py` and the
suite headers name it.)

```bash
python3 scripts/testing/mutate.py tests/performance/mutations/p14_t004.json --out evidence/P14/P14-T004/mutations/phase1-<stamp>
```

The phase passes when all of these hold:
- every suite exits 0, and T005's recorder tests are unchanged and pass;
- these tests exist and pass:
  - T004's schedule over 60 s gives exactly 25,500/3,000/1,200/300, and the shards' union equals the single schedule;
  - the controller's and the generator's T004 numbers agree (mix, shards, users, timeout, body cap, lag, duration);
  - a fake edge's foreign reads and puts and its anonymous read produce correct ACL rows. A fake that answers 200 to
    any probe fails `acl_sample_correct`;
  - read-back finds a lost acknowledged write (absent area, or a lower revision) and counts an unanswered update's
    higher revision as `uncommitted_answer_unknown`, not lost;
  - `evaluate('P14-T004')` fails on each of: one 5xx, one timeout, one unsent, one incorrect 2xx, one non-429 4xx, one
    wrong ACL probe, one lost write. It passes with 429s present, and reports them;
- each planted defect in `p14_t004.json` is killed by its named test. Survivors are kept in their own `--out` folder.
