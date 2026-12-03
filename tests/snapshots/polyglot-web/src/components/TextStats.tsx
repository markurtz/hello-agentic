// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project

// hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.
"use client";

import {
  type Client,
  createAnalysis,
  readAnalysis,
} from "@markurtz/hello-agentic-polyglot-web-client";
import { useEffect, useId, useRef, useState } from "react";

import { apiClient } from "../lib/api";
import { analyze } from "../lib/stats";

/** The client for the API the site was built with, shared by every render. */
const defaultClient = apiClient();
const MAX_INT32 = 2_147_483_647;

/** The `?analysis=<id>` in the page's address, or `undefined`. */
function savedId(): number | undefined {
  const raw = new URLSearchParams(window.location.search).get("analysis");
  if (!raw || !/^\d+$/.test(raw)) return undefined;
  const id = Number(raw);
  return Number.isSafeInteger(id) && id >= 1 && id <= MAX_INT32 ? id : undefined;
}

/**
 * A textarea whose words, characters, lines and most common words update as you type.
 * With an API, Save stores the analysis and puts its id in the address, which reloads it.
 */
export function TextStats({
  initial = "",
  client = defaultClient,
}: {
  initial?: string;
  client?: Client | undefined;
}) {
  const [text, setText] = useState(initial);
  const [status, setStatus] = useState("");
  const [saving, setSaving] = useState(false);
  const savingRef = useRef(false);
  const id = useId();
  const stats = analyze(text, 5);

  useEffect(() => {
    const analysis = savedId();
    if (!client || analysis === undefined) return;
    const controller = new AbortController();
    const load = async () => {
      try {
        const { data, response } = await readAnalysis({
          client,
          path: { analysis_id: analysis },
          signal: controller.signal,
        });
        if (controller.signal.aborted) return;
        if (data) {
          setText(data.text);
          setStatus(`Loaded analysis ${data.id}`);
        } else if (response?.status === 404) {
          setStatus(`No saved analysis ${analysis}`);
        } else {
          setStatus(response ? `Loading failed (${response.status})` : "Loading failed");
        }
      } catch {
        if (!controller.signal.aborted) {
          setStatus("The API is unreachable");
        }
      }
    };
    void load();
    return () => controller.abort();
  }, [client]);

  const save = async () => {
    if (!client || savingRef.current) return;
    savingRef.current = true;
    setSaving(true);
    try {
      const { data, response } = await createAnalysis({ client, body: { text, top: 5 } });
      if (!data) {
        if (response?.status === 413) {
          setStatus("Text is too large to save");
        } else {
          setStatus(response ? `Saving failed (${response.status})` : "Saving failed");
        }
        return;
      }
      const url = new URL(window.location.href);
      url.searchParams.set("analysis", String(data.id));
      window.history.replaceState(null, "", url);
      setStatus(`Saved as analysis ${data.id}`);
    } catch {
      setStatus("The API is unreachable");
    } finally {
      savingRef.current = false;
      setSaving(false);
    }
  };
  return (
    <section aria-labelledby={`${id}-title`}>
      <h2 id={`${id}-title`}>Text statistics</h2>
      <label htmlFor={`${id}-text`}>Text to analyze</label>
      <textarea
        id={`${id}-text`}
        rows={6}
        value={text}
        onChange={(event) => setText(event.target.value)}
      />
      {client && (
        <>
          <p>
            <button type="button" disabled={saving} aria-busy={saving} onClick={() => void save()}>
              Save
            </button>
          </p>
          <p>
            <output>{status}</output>
          </p>
        </>
      )}
      <dl>
        <dt>Words</dt>
        <dd data-testid="words">{stats.words}</dd>
        <dt>Characters</dt>
        <dd data-testid="chars">{stats.chars}</dd>
        <dt>Lines</dt>
        <dd data-testid="lines">{stats.lines}</dd>
      </dl>
      <h3>Most common words</h3>
      <ol aria-label="Most common words">
        {stats.topWords.map(([word, count]) => (
          <li key={word}>
            {word}: {count}
          </li>
        ))}
      </ol>
    </section>
  );
}
