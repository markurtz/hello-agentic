<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project
-->

# Schemas

The generator publishes JSON Schemas (draft 2020-12) for the files people and tools write by hand or read back. Each schema's `$id` is its URL on this site, under `/schema/`.

{{ schema_index() }}

## Validate a file

```bash
# A rendered repo's answers (recorded: strict about which questions are present)
mise run validate path/to/repo/.copier-answers.yml

# Answers to render with (input: any subset of the questions)
mise run validate my-answers.yml
```

The command picks the answers schema when the file records `_src_path`, and the data schema otherwise. Messages name the copier validator or rule that failed. Any JSON Schema 2020-12 validator works too, for example `check-jsonschema --schemafile https://markurtz.github.io/hello-agentic/schema/copier-answers.schema.json .copier-answers.yml`.

## Editor support

Point the YAML language server at a schema with a modeline on the file's first line (VS Code's YAML extension, which every render recommends, reads it):

```yaml
# yaml-language-server: $schema=https://markurtz.github.io/hello-agentic/schema/copier-data.schema.json
project_name: demo
size: python
```

## How the answers schema is built

`copier.yml` stays the only place a question is defined. `mise run schema` (`src/hello_agentic/schema.py`) reads it and writes both answers schemas:

| copier.yml | Answers schema |
| :-- | :-- |
| `type` (`str`, `int`, `bool`, `yaml`) | `type` (`string`, `integer`, `boolean`; `yaml` takes any value) |
| `multiselect: true` | `type: array`, `uniqueItems: true`, the choices on `items` |
| `choices` | `enum`, or `oneOf` with `const` and `title` when choices have labels |
| A fixed `default` | `default` |
| A Jinja `default` | `x-copier.default` (the Jinja text): it depends on other answers or the date |
| `help` | `description` |
| `when` | In the answers schema, an `if`/`then`/`else` rule: the key is required when the condition holds and absent when it does not. copier reads a rendered condition with `cast_to_bool`, so the translation follows that (a rendered list, even `[]`, is true) |
| `validator` reading only its own answer | Keywords on the property (`pattern`, `minimum`, `not`, ...) |
| `validator` reading other answers, and choice validators | Rules in the answers schema's `allOf`, each with a `$comment` quoting its source |
| `extensions/blocks.py` rules (sizes, primaries, `requires`) | Rules in `allOf`, one per size and primary and one per block requirement |

Conditions and inline {% raw %}`{% if %}`{% endraw %} validators are translated from their Jinja syntax tree; validators that call an extension function (`slug_error`, `email_error`, ...) map to the same patterns the extension uses. Syntax the translator does not know stops `mise run schema` with an error naming the question, so a schema never silently drifts from `copier.yml`.

### Extension keywords

Every property carries an `x-copier` object, which validators ignore and tools can read:

| Key | Meaning |
| :-- | :-- |
| `group` | The `copier.yml` section the question sits in |
| `type` | The copier question type |
| `multiselect` | `true` for a multi-select question |
| `default` | The Jinja default, when it is computed |
| `when` | The Jinja condition, when the question is conditional |
| `validator` | The copier validator's Jinja text |
| `choice_validators` | Per choice value, the Jinja that disables it |

### Versioning

The schemas change with the template and are part of each release; the docs site serves the current release at `/schema/` and older ones under their version (`/0.6/schema/`). A change to a question shows as a diff of `docs/schema/` in review, and `mise run schema --check` (part of the unit tests) fails until the files are regenerated.
