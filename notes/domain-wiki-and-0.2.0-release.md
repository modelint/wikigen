# Domain wiki generation and the 0.2.0 release

Session notes, December 28, 2026

## Summary

`xcm-wiki-gen` 0.2.0 is on PyPI. `wikigen` used to produce templates to be filled in by hand. It now generates finished pages
for all subsystems of a single domain, using the descriptions and images supported by `xcm-parser` 0.4.0.

    wikigen -d vehicle-guidance -w driving-dlc.wiki

Usage is in the README and the architecture is in `CLAUDE.md`, so neither is repeated here. The example domain in
`src/xcm_wiki/input/vehicle-guidance` is the source of the [driving-dlc wiki](https://github.com/modelint/driving-dlc/wiki).

## Design decisions

- **The xcm file is the single source.** Class, relationship and subsystem pages are overwritten on every run, so descriptions
  are edited in the xcm file and never in the wiki.
- **The sidebar and the "About this domain" page belong to the user.** They are created if absent and never modified after that.
  If a subsystem isn't linked in an existing sidebar, `wikigen` prints the line to add.
- **Nothing is written unless every model is valid.** All subsystems must name the same domain, each `class-model` folder must
  have exactly one xcm file, and no two pages may have the same name.
- **Description text passes through verbatim** as markdown. GitHub wikis don't treat a single newline as a line break, so
  wrapped text is fine. For a heading such as Constraints, write `### Constraints` in the xcm file.
- **Referential attributes are omitted** unless they have a description.

## Incompatible changes from 0.1.3

- `-m <xcm file>` is replaced by `-d <domain folder>`.
- Association phrases were reversed in 0.1.3 and earlier ("Class populates exactly one Instance"). Any wiki generated with those
  versions probably has this error and should be regenerated.

## Folder layout

- Images go in `class-model/images`, next to the xcm file, since that is where the parser resolves a bare `<file.png>`.
- The class diagram PDF can be anywhere in the subsystem folder, but must have the same name as the xcm file. It is linked only
  when `-u` is supplied.
- In the example, ego has `class-model/layouts` while road has `layouts` beside `class-model`. Both work.

## Road descriptions

The text in `road.xcm` came from the matching pages of the mi-opensafety-mbse wiki. Wording was corrected in Road and R21 only.
The identifier note for Unidirectional Lane was left out, since it concerns an I2 that includes Conduit.

## Open items

- **Subsystem description.** `xcm-parser` doesn't support one yet, so each subsystem page has a placeholder above the Classes
  header. `wikigen` will use it without changes if the parser adds a `description` key to the `subsystem` dictionary.
- **Missing descriptions:** Approach, Approach.ID, Approach Lane, Ego Vehicle.ID, R180 and Lane Division.ID.
- **Road text refers to elements outside the reduced model:**
  - Conduit: Lane, Lane Division.Position, Non Driving Lane, Unidirectional Lane, R10, R19
  - Median: Lane Division.Width, R21
  - Shoulder, Dedicated Bike and Exclusion Lanes: Driving Lane, Non Driving Lane and others
  - Road Map Specification: Road.ID
  - Lane Reconfiguration Subsystem: Road Segment.Pavement
  - Driving Lane Order and Lane Configuration Segment: OR37
- **driving-dlc wiki:**
  - The Featured Behaviors links need the pages `Lane-Change-State-Model` and `Multi-Lane-Change-State-Model`.
  - The models aren't in the driving-dlc repository yet. Once they are, regenerate with `-u` to link the diagrams and model text.
  - `Class-Model-Descriptions.md` breaks off mid-sentence, as it does in the original wiki.
- **Stale pages.** `wikigen` never deletes anything, so the old page must be removed by hand when a class or relationship is
  renamed or deleted.
- **No automated tests.** Changes were checked by generating the example domain and inspecting the output.
- **Next release.** The package summary was updated after 0.2.0, so PyPI still shows the old one. Git version tags are local only.
