# Relay encryption-key overlap and retirement

This protocol rotates **storage encryption**, not Java identity authority or
Maps authorization. It does not establish anti-rollback history after a restore.
Passive reads never rewrite rows, touch idle time or change generation/logout.

The existing `relay_key_file` single-key configuration and legacy ciphertext stay
supported. To use overlap, replace that property with `relay_keyring_file`, an
external protected JSON file matching
[the reference](../../../config/identity/relay-keyring.example.json). Exactly one
property is allowed. The keyring has version 1, an active ID, at most four IDs
mapped to absolute protected 32-byte AES key files, optional legacy key file and
an explicit `write_legacy` transition mode. IDs are nonsecret bounded labels;
key material never comes from a browser or ciphertext-controlled path.

1. Generate a new independent 32-byte key in the operator's secret system.
   Preserve the existing key. Stage the compatible binary on all replicas using
   a ring containing current + next, `legacy_key_file` pointing to the existing
   key, and `write_legacy:true`. This mode reads both formats but still writes
   the original format, so rolling out readers does not strand older readers.
2. Verify every reader has the overlap set, then roll writers to
   `write_legacy:false` and `active_key_id:next`. Previous overlap readers can
   read those new frames while they still write the legacy format. Current key
   ID/version and lookup are authenticated; unknown IDs/altered frames fail closed.
3. Drain all writers using the old active key or legacy mode. Independently
   verify that deployment state, including rolling surge. Run one bounded batch:

   ```sh
   maps-relay-keys --config /run/config/maps-java.json --batch-size 16
   ```

   Each call touches at most 32 retained rows in one short transaction with
   SKIP LOCKED. It changes ciphertext only. Corruption/missing key/DB failure
   rolls back the whole batch; no bearer, user ID or raw exception is printed.
   Repeat explicit batches until `remaining` is zero. The counter reflects
   format/key-ID state only; it is not a full integrity or writer-drain proof.
4. After independently confirming old writers are gone and all retained rows
   are rewrapped, remove the old ID and legacy key reference, retaining only the
   required operational backup policy. Roll out that retirement configuration.
   An unrewrapped old frame then fails closed; no silent session reset/reopen is
   attempted. Keep pending logout rows in the migration scope through retention.

The CLI never asserts safe retirement or production readiness. A concurrent old
writer can create an old-format row after a zero count, so skipping the drain is
unsafe. Configuration is immutable per process: overlapping readers and explicit
writer rollout are required; there is no hidden key discovery or live mutation.
New deployments without legacy rows can start directly with keyring writes.
Actual secret custody, rollout/clock/network policy and recovery history remain
operator gates. Do not publish key values, database URLs or private fixture files.
