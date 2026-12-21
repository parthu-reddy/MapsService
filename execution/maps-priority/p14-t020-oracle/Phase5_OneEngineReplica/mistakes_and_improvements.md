- P14-T020 was reopened by hand with a status line the recorder could not read, so recording the next run crashed
  (`unexpected validation status`). Reopening is now a form `mark_status` reads and tests cover. Run the recorder's tests on a
  hand-written record line before committing it.
- The same crash hid a second fault: the checklist would have kept "Open again" beside "Passed on staging". Check every writer
  that reads a hand-edited line, not only the one that failed.
- The ledger said the withdrawn receipt "stays as history", but it sat where the next receipt is written. A withdrawn verdict is
  now archived and listed in the row's `attempts`, and the recorder refuses a reopened status whose run the row does not keep.
