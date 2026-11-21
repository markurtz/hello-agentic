# Command line

Tooling for the markurtz/template copier generator.

**Usage**:

```console
$ template-tools [OPTIONS] COMMAND [ARGS]...
```

**Options**:

* `--version`: Print the version and exit.
* `--help`: Show this message and exit.

**Commands**:

* `render`: Render an example from the working tree.
* `adopt`: Plan an adoption of an existing repo, and...
* `defaults`: Render the owner&#x27;s .github defaults...
* `self`: Keep the generator&#x27;s managed files equal...
* `matrix`: List the render matrix cases and the...
* `snapshots`: Re-render examples into...

## `template-tools render`

Render an example from the working tree.

:param example: Example folder name under ``examples/``.
:param destination: Output folder; defaults to ``.renders/&lt;example&gt;``.
:param skip_tasks: Skip copier&#x27;s post-render tasks.

**Usage**:

```console
$ template-tools render [OPTIONS] [example]
```

**Arguments**:

* `example <str>`: Example under examples/.  [default: general]

**Options**:

* `--dest <path>`: Output folder (default .renders/&lt;example&gt;).
* `--skip-tasks`: Skip copier&#x27;s post-render tasks.
* `--help`: Show this message and exit.

## `template-tools adopt`

Plan an adoption of an existing repo, and with --apply, carry it out.

Writes ``answers.yml`` (the inferred answers, each with its source) and
``plan.md`` (the draft PR body) to the output folder. The repo itself is
only changed with ``--apply``, on a new ``template/adopt`` branch.

:param repo: The repo root.
:param apply: Carry out the plan.
:param answers: A reviewed answers file.
:param out: Output folder.
:param vcs_ref: Template version.
:param source: copier source.
:raises typer.BadParameter: If the repo is not a folder.
:raises typer.Exit: With code 1 when --apply refuses to run.

**Usage**:

```console
$ template-tools adopt [OPTIONS] {repo}
```

**Arguments**:

* `repo <path>`: The existing repo to adopt.  [required]

**Options**:

* `--apply`: Make the changes on a new branch of the repo.
* `--answers <path>`: Reviewed answers file to use over the inferred ones.
* `--out <path>`: Folder for the answers and plan (default .renders/adopt/&lt;repo&gt;).
* `--vcs-ref <str>`: Template version to adopt (default: the latest release tag).
* `--source <str>`: copier source, such as https://github.com/markurtz/template.  [default: /Users/markkurtz/code/github/markurtz/template]
* `--help`: Show this message and exit.

## `template-tools defaults`

Render the owner&#x27;s .github defaults repository from defaults/.

:param dest: Where to render; recreated on every run.

**Usage**:

```console
$ template-tools defaults [OPTIONS]
```

**Options**:

* `--dest <path>`: Destination (default: .renders/github-defaults).
* `--help`: Show this message and exit.

## `template-tools self`

Keep the generator&#x27;s managed files equal to its own render.

:param check: Fail on drift instead of writing.
:raises typer.Exit: With code 1 when --check finds drift.

**Usage**:

```console
$ template-tools self [OPTIONS]
```

**Options**:

* `--check`: Report drift instead of writing.
* `--help`: Show this message and exit.

## `template-tools matrix`

List the render matrix cases and the factors each one changes.

:param kind: ``pairwise`` or ``full``.
:raises typer.BadParameter: For an unknown kind.

**Usage**:

```console
$ template-tools matrix [OPTIONS] [kind]
```

**Arguments**:

* `kind <str>`: Matrix to list: pairwise or full.  [default: pairwise]

**Options**:

* `--help`: Show this message and exit.

## `template-tools snapshots`

Re-render examples into ``tests/snapshots/`` after a change to rendered output.

:param examples: Example folder names; every example when omitted.

**Usage**:

```console
$ template-tools snapshots [OPTIONS] [examples]...
```

**Arguments**:

* `examples... <list[str]>`: Examples to refresh (default: every example).

**Options**:

* `--help`: Show this message and exit.
