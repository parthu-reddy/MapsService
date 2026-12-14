# Phase 2 validation

1. `python3 -m unittest tests.performance.test_load_users` passes. Planted defects go red:
   - cleanup that does not filter by owner;
   - a phone number in the output;
   - re-sign-in after expiry instead of before.
2. `load_users.py smoke` on the VM runs one round per user and then cleanup. It exits 0 only when every reply is
   correct and the remaining row count is 0.
