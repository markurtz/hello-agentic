// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project

// >>> hello-agentic:demo
import { TextStats } from "../components/TextStats";
// <<< hello-agentic:demo
import { site } from "../lib/site";

/** The home page. */
export default function Home() {
  return (
    <>
      <h1>{site.name}</h1>
      <p>{site.description}</p>
      {/* >>> hello-agentic:demo */}
      <TextStats initial="The cat and the hat." />
      {/* <<< hello-agentic:demo */}
    </>
  );
}
