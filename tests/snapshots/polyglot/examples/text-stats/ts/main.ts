// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
// template:demo-file: `mise run template:strip` removes this file.

// Count a text with the WebAssembly package in Node, and check the counts.
import { strict as assert } from "node:assert";
import { readFile } from "node:fs/promises";

import init, { analyze } from "@markurtz/template-polyglot";

// In Node the module is loaded from its file; a browser fetches it itself.
const wasm = new URL(import.meta.resolve("@markurtz/template-polyglot/index_bg.wasm"));
await init({ module_or_path: await readFile(wasm) });
const stats = analyze("The cat and the hat.\nThe end.", 2);
console.log(`${stats.words} words, ${stats.chars} characters, ${stats.lines} lines`);
for (const [word, count] of stats.topWords) {
  console.log(`${String(count).padStart(3)}  ${word}`);
}
assert.deepEqual(stats, {
  words: 7,
  chars: 29,
  lines: 2,
  topWords: [
    ["the", 3],
    ["and", 1],
  ],
});
