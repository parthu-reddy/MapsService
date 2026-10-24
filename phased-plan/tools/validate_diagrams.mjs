#!/usr/bin/env node
// Syntax checks only. This does not execute or certify the mapped application.
import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const args = process.argv.slice(2);
const position = args.indexOf('--module-dir');
const moduleDir = position >= 0 ? args[position + 1] : process.env.MAPS_PLAN_DIAGRAM_MODULES;
if (!moduleDir) {
  throw new Error('Pass --module-dir /absolute/path/node_modules containing mermaid and jsdom. No packages are installed automatically.');
}
const { JSDOM } = await import(pathToFileURL(path.join(moduleDir, 'jsdom/lib/api.js')).href);
const dom = new JSDOM('<!doctype html><html><body></body></html>');
globalThis.window = dom.window;
globalThis.document = dom.window.document;
globalThis.HTMLElement = dom.window.HTMLElement;
globalThis.Element = dom.window.Element;
globalThis.SVGElement = dom.window.SVGElement;
const mermaid = (await import(pathToFileURL(path.join(moduleDir, 'mermaid/dist/mermaid.core.mjs')).href)).default;
mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', flowchart: { htmlLabels: false } });
const packageData = JSON.parse(await fs.readFile(path.join(moduleDir, 'mermaid/package.json'), 'utf8'));
const docs = path.join(root, 'docs/implementation-plan');
const catalogue = JSON.parse(await fs.readFile(path.join(docs, 'FLOW-DIAGRAMS.json'), 'utf8'));
const tracker = JSON.parse(await fs.readFile(path.join(docs, 'PLAN-TRACKER.json'), 'utf8'));
async function markdownTree(directory) {
  const files = [];
  for (const entry of await fs.readdir(directory, { withFileTypes: true })) {
    if (path.basename(directory) === 'HumanResponsibility' && entry.name === 'resources') continue;
    const item = path.join(directory, entry.name);
    if (entry.isDirectory()) files.push(...await markdownTree(item));
    else if (entry.name.endsWith('.md')) files.push(item);
  }
  return files;
}
const markdownFiles = [...new Set([
  path.join(root, 'IMPLEMENTATION-PLAN.md'),
  ...await markdownTree(path.join(root, 'phased-plan')),
  ...await markdownTree(docs),
])].sort();
const checks = [];
const sha256 = source => crypto.createHash('sha256').update(source).digest('hex');
for (const diagram of catalogue.diagrams) {
  try {
    await mermaid.parse(diagram.mermaid);
    checks.push({ id: diagram.id, sha256: sha256(diagram.mermaid), syntax_valid: true });
  } catch (error) {
    checks.push({ id: diagram.id, sha256: sha256(diagram.mermaid), syntax_valid: false, error: String(error.message ?? error) });
  }
}
const markdownChecks = [];
for (const file of markdownFiles) {
  const text = await fs.readFile(file, 'utf8');
  let index = 0;
  for (const match of text.matchAll(/```mermaid\n([\s\S]*?)\n```/g)) {
    index += 1;
    const source = match[1];
    try {
      await mermaid.parse(source);
      markdownChecks.push({ path: path.relative(root, file), block: index, sha256: sha256(source), syntax_valid: true });
    } catch (error) {
      markdownChecks.push({ path: path.relative(root, file), block: index, sha256: sha256(source), syntax_valid: false, error: String(error.message ?? error) });
    }
  }
}
const report = {
  scope: 'Mermaid syntax parsing only; no runtime, layout, accessibility or application correctness claim.',
  parser: 'mermaid', parser_version: packageData.version, checked_at_utc: new Date().toISOString(),
  passed: [...checks, ...markdownChecks].every(check => check.syntax_valid),
  catalogue_diagrams: checks, markdown_blocks: markdownChecks,
};
if (args.includes('--write-report')) {
  await fs.writeFile(path.join(docs, 'DIAGRAM-VALIDATION.json'), `${JSON.stringify(report, null, 2)}\n`);
}
console.log(JSON.stringify({ passed: report.passed, parser_version: packageData.version, catalogue_diagrams: checks.length, markdown_blocks: markdownChecks.length, failures: [...checks, ...markdownChecks].filter(check => !check.syntax_valid) }, null, 2));
process.exitCode = report.passed ? 0 : 1;
