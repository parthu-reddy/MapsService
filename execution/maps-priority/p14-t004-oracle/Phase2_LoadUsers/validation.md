# Phase 2 validation

The phase passes when the receipts under `evidence/P14/P14-T005/load-users/` show:
- `sign-in` exit 0, `users` = 481–490, every user with a current session, and no `secret_in_output`;
- `approve` exit 0, with ten approved editor actors under issuer `https://labouffe.in/identity/maps`;
- `cleanup` exit 0, `ok` true, every one of the 14 tables at 0, and no `schema_drift`.

The receipts are machine-checked by the commands themselves: each exits non-zero unless its own assertions pass.
No phone number, OTP, cookie, CSRF token or raw subject appears in any receipt. `load_users.contains_phone` refuses
such output before a receipt is written.
