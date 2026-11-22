// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

// Serves the built site the way GitHub Pages does: static files, index.html for a
// folder and 404.html for anything missing. Playwright starts it (webServer).
import { createReadStream, existsSync, statSync } from "node:fs";
import { createServer } from "node:http";
import { extname, join, resolve, sep } from "node:path";

const [dir = "out", port = "4173"] = process.argv.slice(2);
const root = resolve(dir);
const types = {
  ".css": "text/css",
  ".html": "text/html; charset=utf-8",
  ".ico": "image/x-icon",
  ".js": "text/javascript",
  ".json": "application/json",
  ".png": "image/png",
  ".svg": "image/svg+xml",
  ".txt": "text/plain; charset=utf-8",
  ".wasm": "application/wasm",
};

// The file for a URL path, or undefined: bad escapes and paths outside root are missing.
function locate(url) {
  let path;
  try {
    path = decodeURIComponent(new URL(url ?? "/", "http://x").pathname);
  } catch {
    return undefined;
  }
  let file = resolve(join(root, path));
  if (file !== root && !file.startsWith(root + sep)) return undefined;
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, "index.html");
  return existsSync(file) && statSync(file).isFile() ? file : undefined;
}

createServer((request, response) => {
  const found = locate(request.url);
  const missing = join(root, "404.html");
  const file = found ?? (existsSync(missing) ? missing : undefined);
  if (!file) {
    response.writeHead(404, { "content-type": "text/plain; charset=utf-8" }).end("Not found\n");
    return;
  }
  response.writeHead(found ? 200 : 404, {
    "content-type": types[extname(file)] ?? "application/octet-stream",
  });
  createReadStream(file)
    .on("error", () => response.destroy())
    .pipe(response);
}).listen(Number(port), "127.0.0.1");
