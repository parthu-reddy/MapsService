// node --test reporter for scripts/dev/ci.py: one JSON line per finished test and per finished file, with its place, its
// seconds and whether the test was skipped. It writes no title, skip reason, error or output: ci.py prints these numbers
// to the hosted log.
// A file's seconds are the wall time since the previous file finished, so they include loading the file and its
// fixtures (node's own per-file duration_ms does not). ci.py runs one file at a time.
export default async function* times(source) {
  let mark = performance.now();
  for await (const { type, data } of source) {
    if ((type === 'test:pass' || type === 'test:fail') && data.details?.type !== 'suite') {
      // A skipped test passes with `skip` set to true or to its reason, which may be empty.
      const skipped = data.skip !== undefined && data.skip !== false ? true : undefined;
      yield JSON.stringify({ file: data.file, line: data.line, seconds: data.details.duration_ms / 1000, skipped }) + '\n';
    } else if (type === 'test:summary' && data.file) {
      const now = performance.now();
      yield JSON.stringify({ file: data.file, seconds: (now - mark) / 1000 }) + '\n';
      mark = now;
    }
  }
}
