// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project

// Browser tests on the built site (web:build), served like GitHub Pages serves it.
// The API runs beside it on a throwaway SQLite database; web:test-e2e builds the
// site against it (WEB_API_URL).
import { tmpdir } from "node:os";
import { join } from "node:path";

import { defineConfig, devices } from "@playwright/test";

const port = 4173;
const apiPort = Number(process.env.WEB_E2E_API_PORT ?? 8100);
const database = join(tmpdir(), `hello-agentic-polyglot-web-e2e-${apiPort}.db`);

export default defineConfig({
  testDir: "e2e",
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : "list",
  use: { baseURL: `http://127.0.0.1:${port}/`, trace: "retain-on-failure" },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
    { name: "firefox", use: { ...devices["Desktop Firefox"] } },
    { name: "webkit", use: { ...devices["Desktop Safari"] } },
  ],
  webServer: [
    {
      command: `pnpm exec serve out --listen tcp://127.0.0.1:${port} --no-clipboard --no-port-switching --no-request-logging`,
      env: { NO_UPDATE_CHECK: "1" },
      url: `http://127.0.0.1:${port}/`,
      reuseExistingServer: !process.env.CI,
    },
    {
      command: `uv run --package hello-agentic-polyglot-web-api sh -c 'rm -f "$E2E_DB" "$E2E_DB-wal" "$E2E_DB-shm" "$E2E_DB-journal" && alembic upgrade head && exec uvicorn hello_agentic_polyglot_web_api:app --host 127.0.0.1 --port ${apiPort}'`,
      cwd: "apps/api",
      env: {
        E2E_DB: database,
        DATABASE_URL: `sqlite:///${database}`,
        API_CORS_ORIGINS: `http://127.0.0.1:${port}`,
      },
      url: `http://127.0.0.1:${apiPort}/health`,
      reuseExistingServer: false,
      timeout: 120_000,
    },
  ],
});
