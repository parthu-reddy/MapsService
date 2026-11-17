The review uses the original synthetic source assets, pinned dependency images
and the owned fixture harness from the submitting batch. The original harness
snapshots are in `../../p05-p08-nine/harness/`.

In the isolated `MapsService-pr24-review` clone, copy `stack.py.snapshot`,
`browser.py.snapshot`, `run.py.snapshot` and `images.py.snapshot` to
`.tools/pr24-review/` with the snapshot suffix removed. Apply `adapt.patch`
from that directory with `patch -p1`. Make `.tools/p05-complete` a symlink to
`.tools/pr24-review` so the shared actor setup can read its own temporary
publisher fixture. Use the submitted stack image report as
`.tools/pr24-review/control/images.json` and confirm the local pinned image IDs.

To rebuild the reviewed Go images, copy `rebuild.py.snapshot` to
`.tools/pr24-review/rebuild.py` and run it on commit `31a7fb5`. Set
`BUILDX_CONFIG` to a writable directory owned by the review. Copy the output
`control/images-final.json` over `control/images.json` before running the
review stack. The Java images keep their verified IDs and literal integration
commits. Vite rebuilds the browser bundle in the owned stack.

Run the native fixture from the repository root with
`python3 scripts/arearevisions/probe.py`. The active browser receipts contain
the exact command and shared actor selection.
