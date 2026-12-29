# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`wikigen` generates the GitHub wiki for the class models of a **single domain**. It reads one Executable UML class model (`.xcm` file) per subsystem and writes a markdown page per class, per relationship, and per subsystem (an index), and copies in the images that descriptions refer to. The `.xcm` files are the single source: descriptions are edited there, not in the wiki. The target layout is modeled on https://github.com/modelint/elevator/wiki/Elevator-Class-Model.

Input is a domain folder laid out as `<domain>/<subsystem>/class-model/<one file>.xcm`. Subsystem folders without a `class-model` folder are ignored.

The PyPI package is `xcm-wiki-gen`, the import package is `xcm_wiki`, and the command is `wikigen`.

## Commands

Requires Python 3.13+.

```
pip install -e ".[dev,build]"           # dev install

wikigen -d path/to/domain -w outdir     # generate (or: python -m xcm_wiki ...)
wikigen -d domain -w outdir -u URL      # URL of the domain folder; adds the diagram and model links to each index
wikigen -d domain -w outdir -L          # keep the xcm_wiki.log diagnostic file (lists each missing description)
wikigen -d domain -w outdir -D          # parser debug: PDFs in ./diagnostics (needs graphviz `dot`)

bump2version patch                      # updates pyproject.toml and __init__.py, commits, and tags
python -m build                         # build the distribution
```

There are no tests or linter configuration. To check a change, generate from `working/vehicle-guidance` into a scratch directory and inspect the markdown. That is a symbolic link to `models/driving/vehicle-guidance` in the separate DrivingDLC project, where the models are maintained, so don't edit them as part of work here. The `working/` directory is gitignored and holds local models and output.

Every run overwrites the generated pages in the target directory but never deletes stale ones (a renamed class leaves its old page behind). Don't point `-w` at a real wiki when testing.

## Architecture

The flow is `__main__.py` (arguments, logging) → `Domain` in `domain.py` → one `ClassModelFile` in `cm.py` per subsystem. `Domain` parses and validates every model (same domain name, no duplicate page names) before anything is written, then calls `generate()` on each.

**The sidebar belongs to the user.** `Domain.update_sidebar()` creates it only if it doesn't exist and never modifies it, since users rearrange and extend the sidebar by hand. If an existing sidebar lacks a link to a subsystem, it only logs a warning with the line to add. Everything written by `ClassModelFile` is overwritten on each run.

**Domain and subsystem descriptions come from optional files**, `<domain>/domain.md` and `<domain>/<subsystem>/subsystem.md`, read by `read_description()` in `description.py`. It recognizes the same `<file.png>` image markers as the xcm grammar (`desc_image` in `class_model.peg`), resolved against an optional `images` folder next to the md file, and returns the same keys as the parser. All other text is copied verbatim. With a `domain.md`, `Domain.update_about_page()` overwrites the "About this domain" page on each run. Without one, that page belongs to the user: a placeholder is created if the page doesn't exist, and an existing page is never modified.

**Parsing lives in a separate package.** `xcm-parser` (also by modelint) owns the `.xcm` grammar (`class_model.peg`) and returns a `Subsystem_a` namedtuple (`subsystem domain classes rels metadata`). `classes` and `rels` are lists of plain dicts, so `cm.py` depends on the key names produced by that package's `class_model_visitor.py`. Read that file to learn what data is available. Syntax changes belong in that package, not here.

**Descriptions and images** need `xcm-parser` 0.4.0 or later. The optional keys `description`, `id_description`, `description_images` and `id_description_images` are present only when supplied. An image appears in the text as a `<images/file.png>` line, relative to the xcm file; `format_text()` in `description.py` turns it into a `[[images/file.png]]` wiki link and `copy_image()` copies the file. All other text passes through verbatim as markdown.

**Association phrases go with the class they lead to.** `t_side` of `travels through, 1 Shaft` plus `p_side` of `is conduit for, 1 Cabin` reads "Cabin travels through exactly one Shaft", so the subject of each sentence is the class on the *other* side.

**Relationship type is inferred from keys**: `t_side` means association, `ascend` means ordinal, and anything else is treated as a generalization.

**Output conventions**
- The index page is `<Subsystem>-Class-Model.md`. Other file names are the class name with spaces replaced by hyphens (`Shaft-Level.md`), or the relationship number (`R21.md`, `OR2022.md`).
- `[[Class Name]]` is a wiki link to the class's page.
- Classes marked `<import:...>` get no page, since they are documented in their home subsystem. Relationship pages still link to them.
- Referential attributes (`R` tag) are omitted unless they have a description.
- A missing description or type is shown as a visible placeholder. Missing descriptions are summarized in one warning per subsystem.
- The subsystem description goes above the Classes header. It comes from `subsystem.md`. Without that file, `format_index()` falls back to a `description` key in the `subsystem` dict, which `xcm-parser` 0.4.0 does not supply, and then to a placeholder.
- With `-u`, `format_diagram()` shows `<xcm name>_xuml.svg` below the subsystem description. The svg may be anywhere in the subsystem folder and is displayed from the repository (`/blob/` in the URL becomes `/raw/`), not copied into the wiki. The pdf link prefers `<xcm name>_xuml.pdf` over `<xcm name>.pdf`.
- `_format_rule` in `cm.py` normalizes multiplicity pairs for the header only (`M:1` is shown as `1:M`).

The files in `src/xcm_wiki/templates/` are reference examples of the intended output and are not loaded by the code. The actual format is hard-coded in `cm.py`, so update both when the format changes.
