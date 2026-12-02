// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-web project

// >>> template:demo
import { TextStats } from "../components/TextStats";
// <<< template:demo
import { site } from "../lib/site";

/** The home page. */
export default function Home() {
  return (
    <>
      <h1>{site.name}</h1>
      <p>{site.description}</p>
      {/* >>> template:demo */}
      <TextStats initial="The cat and the hat." />
      {/* <<< template:demo */}
    </>
  );
}
