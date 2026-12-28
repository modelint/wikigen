# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`wikigen` reads an Executable UML class model (`.xcm` file) and writes one GitHub-wiki markdown file per class and per relationship. The output is a template: the modeler fills in the `<description>` placeholders by hand in the wiki.

The PyPI package is `xcm-wiki-gen`, the import package is `xcm_wiki`, and the command is `wikigen`.

## Commands

Requires Python 3.13+.

```
pip install -e ".[dev,build]"           # dev install

wikigen -m path/to/model.xcm -w outdir  # generate (or: python -m xcm_wiki ...)
wikigen -m model.xcm -w outdir -L       # keep the xcm_wiki.log diagnostic file in the cwd
wikigen -m model.xcm -w outdir -D       # parser debug: PDFs in ./diagnostics (needs graphviz `dot`)

bump2version patch                      # updates pyproject.toml and __init__.py, commits, and tags
python -m build                         # build the distribution
```

There are no tests or linter configuration. To check a change, generate from `src/xcm_wiki/input/ego.xcm` into a scratch directory and inspect the markdown. The `working/` directory is gitignored and holds local models and output.

Every run overwrites same-named files in the target directory, including any descriptions already filled in. Don't point `-w` at a real wiki when testing.

## Architecture

The flow is `__main__.py` (arguments, logging) → `ClassModelFile` in `cm.py`, whose constructor does everything: parse, `format_classes()`, `format_relationships()`, and a write through `gen_md_file()` for each item.

**Parsing lives in a separate package.** `xcm-parser` (also by modelint) owns the `.xcm` grammar (`class_model.peg`) and returns a `Subsystem_a` namedtuple (`subsystem domain classes rels metadata`). `classes` and `rels` are lists of plain dicts, so `cm.py` depends on the key names produced by that package's `class_model_visitor.py`. Read that file to learn what data is available. Syntax changes belong in that package, not here.

**The parser version matters.** The dependency is unpinned in `pyproject.toml`, but `ego.xcm` uses `description` and `identifiers` text blocks that need `xcm-parser` 0.4.0 or later; 0.3.5 fails with a `ModelParseError`. From 0.4.0 the parse also carries optional `description` (classes, attributes, relationships), `id_description` (classes), `description_images`, and `default_value` keys. `cm.py` does not use any of these yet and always emits the `<description>` placeholder.

**Relationship type is inferred from keys**: `t_side` means association, `ascend` means ordinal, and anything else is treated as a generalization.

**Output conventions**
- File names are the class name with spaces replaced by hyphens (`Shaft-Level.md`), or the relationship number (`R21.md`, `OR2022.md`).
- `[[Class Name]]` is a wiki link to the class's page.
- Classes marked `<import:...>` are skipped, since they are documented in their home subsystem.
- Only non-referential attributes (no `R` tag) get an entry. The base type is always written as `String`, for the user to correct; a missing type becomes `<tbd>` with a warning.
- `_format_rule` in `cm.py` normalizes multiplicity pairs for the header only (`M:1` is shown as `1:M`). The phrases keep the model's t-side/p-side order.

The files in `src/xcm_wiki/templates/` are reference examples of the intended output and are not loaded by the code. The actual format is hard-coded in `cm.py`, so update both when the format changes.
