// Use Pi's own context loader, without an agent session, API call or auth-file read.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const cli = fs.realpathSync('/usr/local/share/npm-global/bin/pi');
// The published image uses dist/bundle/cli.js, unlike the host's CLI layout.
let packageRoot = path.dirname(cli);
while (true) {
  const metadata = path.join(packageRoot, 'package.json');
  if (fs.existsSync(metadata)
      && JSON.parse(fs.readFileSync(metadata, 'utf8')).name === '@earendil-works/pi-coding-agent') break;
  const parent = path.dirname(packageRoot);
  assert.notEqual(parent, packageRoot, 'Cannot locate the installed Pi package root');
  packageRoot = parent;
}
const loaderPath = path.join(packageRoot, 'dist/core/resource-loader.js');
const { loadProjectContextFiles } = await import(pathToFileURL(loaderPath).href);
const entries = loadProjectContextFiles({
  cwd: process.cwd(),
  agentDir: path.join(os.homedir(), '.pi/agent'),
});
const parent = path.join(path.dirname(process.cwd()), 'AGENTS.md');
const project = path.join(process.cwd(), 'AGENTS.md');
const parentIndex = entries.findIndex(entry => entry.path === parent);
const projectIndex = entries.findIndex(entry => entry.path === project);
assert(parentIndex >= 0, 'Pi did not discover the generated parent profile');
assert(projectIndex > parentIndex, 'Project instructions must be discovered after environment instructions');
assert(entries[parentIndex].content.includes('# Shared Docker Sandboxes guidance'));
assert(entries[parentIndex].content.includes('# pi-tools flavour'));
assert(entries[projectIndex].content.includes('PISB_PROJECT_CONTEXT_31415'));
if (process.argv.includes('--expect-refresh')) {
  assert(entries[parentIndex].content.includes('PISB_REFRESH_PROBE_2718'));
  console.log('PASS: Pi reload discovers the explicitly synced instruction update');
}
if (process.argv.includes('--expect-original')) {
  assert(!entries[parentIndex].content.includes('PISB_REFRESH_PROBE_2718'));
  console.log('PASS: original generated profile restored');
}
console.log('PASS: actual Pi context loader discovers common + flavour + project');
console.log('PASS: generated environment context precedes project context');
for (const entry of entries) console.log('Loaded context path:', entry.path);
