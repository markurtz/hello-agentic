// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

// template:demo-file: `mise run template:strip` removes this file.
"use client";

import { type Client, createAnalysis, readAnalysis } from "@markurtz/template-polyglot-client";
import { useEffect, useId, useState } from "react";

import { apiClient } from "../lib/api";
import { analyze } from "../lib/stats";

/** The client for the API the site was built with, shared by every render. */
const defaultClient = apiClient();

/** The `?analysis=<id>` in the page's address, or `undefined`. */
function savedId(): number | undefined {
  const id = Number(new URLSearchParams(window.location.search).get("analysis"));
  return Number.isInteger(id) && id > 0 ? id : undefined;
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
  const id = useId();
  const stats = analyze(text, 5);

  useEffect(() => {
    const analysis = savedId();
    if (!client || analysis === undefined) return;
    const load = async () => {
      try {
        const { data } = await readAnalysis({ client, path: { analysis_id: analysis } });
        if (data) {
          setText(data.text);
          setStatus(`Loaded analysis ${data.id}`);
        } else {
          setStatus(`No saved analysis ${analysis}`);
        }
      } catch {
        setStatus("The API is unreachable");
      }
    };
    void load();
  }, [client]);

  const save = async () => {
    if (!client) return;
    try {
      const { data } = await createAnalysis({ client, body: { text, top: 5 } });
      if (!data) {
        setStatus("Saving failed");
        return;
      }
      const url = new URL(window.location.href);
      url.searchParams.set("analysis", String(data.id));
      window.history.replaceState(null, "", url);
      setStatus(`Saved as analysis ${data.id}`);
    } catch {
      setStatus("The API is unreachable");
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
        <p>
          <button type="button" onClick={() => void save()}>
            Save
          </button>
        </p>
      )}
      <p>
        <output>{status}</output>
      </p>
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
