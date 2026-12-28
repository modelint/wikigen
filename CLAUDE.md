# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`wikigen` reads an Executable UML class model (`.xcm` file) and writes one GitHub-wiki markdown file per class and per relationship. It also writes an index page and copies in the images that descriptions refer to. The `.xcm` file is the single source: descriptions are edited there, not in the wiki. The target layout is modeled on https://github.com/modelint/elevator/wiki/Elevator-Class-Model.

The PyPI package is `xcm-wiki-gen`, the import package is `xcm_wiki`, and the command is `wikigen`.

## Commands

Requires Python 3.13+.

```
pip install -e ".[dev,build]"           # dev install

wikigen -m path/to/model.xcm -w outdir  # generate (or: python -m xcm_wiki ...)
wikigen -m model.xcm -w outdir -u URL   # URL of the xcm's folder; adds diagram/model links to the index
wikigen -m model.xcm -w outdir -L       # keep the xcm_wiki.log diagnostic file in the cwd
wikigen -m model.xcm -w outdir -D       # parser debug: PDFs in ./diagnostics (needs graphviz `dot`)

bump2version patch                      # updates pyproject.toml and __init__.py, commits, and tags
python -m build                         # build the distribution
```

There are no tests or linter configuration. To check a change, generate from `src/xcm_wiki/input/ego/class-model/ego.xcm` into a scratch directory and inspect the markdown. The `working/` directory is gitignored and holds local models and output.

Every run overwrites the generated pages in the target directory but never deletes stale ones (a renamed class leaves its old page behind). Don't point `-w` at a real wiki when testing.

## Architecture

The flow is `__main__.py` (arguments, logging) → `ClassModelFile` in `cm.py`, whose constructor does everything: parse, `format_index()`, `format_classes()`, `format_relationships()`, and a write through `gen_md_file()` for each item.

**Parsing lives in a separate package.** `xcm-parser` (also by modelint) owns the `.xcm` grammar (`class_model.peg`) and returns a `Subsystem_a` namedtuple (`subsystem domain classes rels metadata`). `classes` and `rels` are lists of plain dicts, so `cm.py` depends on the key names produced by that package's `class_model_visitor.py`. Read that file to learn what data is available. Syntax changes belong in that package, not here.

**Descriptions and images** need `xcm-parser` 0.4.0 or later. The optional keys `description`, `id_description`, `description_images` and `id_description_images` are present only when supplied. An image appears in the text as a `<images/file.png>` line, relative to the xcm file; `format_text()` turns it into a `[[images/file.png]]` wiki link and `copy_image()` copies the file. All other text passes through verbatim as markdown.

**Association phrases go with the class they lead to.** `t_side` of `travels through, 1 Shaft` plus `p_side` of `is conduit for, 1 Cabin` reads "Cabin travels through exactly one Shaft", so the subject of each sentence is the class on the *other* side.

**Relationship type is inferred from keys**: `t_side` means association, `ascend` means ordinal, and anything else is treated as a generalization.

**Output conventions**
- The index page is `<Subsystem>-Class-Model.md`. Other file names are the class name with spaces replaced by hyphens (`Shaft-Level.md`), or the relationship number (`R21.md`, `OR2022.md`).
- `[[Class Name]]` is a wiki link to the class's page.
- Classes marked `<import:...>` get no page, since they are documented in their home subsystem. Relationship pages still link to them.
- Referential attributes (`R` tag) are omitted unless they have a description.
- A missing description or type is logged as a warning and shown as a visible placeholder.
- `_format_rule` in `cm.py` normalizes multiplicity pairs for the header only (`M:1` is shown as `1:M`).

The files in `src/xcm_wiki/templates/` are reference examples of the intended output and are not loaded by the code. The actual format is hard-coded in `cm.py`, so update both when the format changes.
