# markurtz/template

The copier source behind the agentic-ready repo standard. One generator renders every size of repo:

| Size | Showcase | Blocks |
| --- | --- | --- |
| general | [template-apache2.0](https://github.com/markurtz/template-apache2.0) | core, docs |
| python | [template-python](https://github.com/markurtz/template-python) | core, docs, python, oci |
| polyglot | template-polyglot | every block |

## Start a repo

```sh
uv tool install copier
copier copy --trust gh:markurtz/template my-project
```

`--trust` is required because the template loads Jinja extensions and runs tasks.

## Work on the generator

```sh
mise run setup        # tools, dependencies and git hooks
mise run check        # format check, lint, types, unit tests
mise run render general   # render a showcase into .renders/general
mise run test-render  # render the showcases and run their own checks
```

See [AGENTS.md](AGENTS.md) for the layout and conventions.
