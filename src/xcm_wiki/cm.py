"""
cm.py – Generate class model wiki pages from an xcm file
"""

# System
import logging
import shutil
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import quote

# Model Integration
from xcm_parser.class_model_parser import ClassModelParser
from xcm_parser.exceptions import MPException

_logger = logging.getLogger(__name__)

# Given two multiplicity/conditionality pairs,
# we try to keep the c condtionality on the right
# and the 1 on the left using the following pattern
# purely as a matter of consistent style.

# It's a bit arbitrary, yet consistent, so we express the
# rule with a mapping rather than attempt to enforce it with
# logic. Also makes it easier to change if we want.
_format_rule = {
    ("1", "1"): "1:1",
    ("1", "1c"): "1:1c",
    ("1c", "1"): "1:1c",  # **
    ("1c", "1c"): "1c:1c",
    ("1", "M"): "1:M",
    ("1c", "M"): "1c:M",
    ("1", "Mc"): "1:Mc",
    ("1c", "Mc"): "1c:Mc",
    ("M", "1"): "1:M",  # **
    ("M", "1c"): "1c:M",  # **
    ("Mc", "1"): "1:Mc",  # **
    ("Mc", "1c"): "1c:Mc",  # **
    ("M", "M"): "M:M",
    ("M", "Mc"): "M:Mc",
    ("Mc", "M"): "M:Mc",  # **
    ("Mc", "Mc"): "Mc:Mc"
}

# We like to spell out the multiplicity/conditionality
# in the relationship headers for easier reading.
_mult_name = {
    "1" : "exactly one",
    "1c" : "zero or one",
    "M" : "at least one",
    "Mc" : "zero, one or many"
}

NO_DESCRIPTION = "_No description yet_"
_image_folder = "images"
_subsystem_description_file = "subsystem.md"
_diagram_suffix = "_xuml"  # Diagram shown on the subsystem page. Ex: road_xuml.svg


def page_name(title: str) -> str:
    """
    :param title: Title of a wiki page. Ex: Shaft Level
    :return: Name of the page as it appears in the file name and url. Ex: Shaft-Level
    """
    return title.replace(' ', '-')


def read_description(path: Path) -> str | None:
    """
    :param path: An optional markdown file that describes a domain or subsystem
    :return: The text of the file, or None if the file is absent or blank
    """
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8").strip() or None


class ClassModelFile:
    """
    Generate the wiki pages that describe the class model of a single subsystem
    """

    def __init__(self, xcm_path: Path, subsystem_path: Path, wiki_path: Path, source_url: str | None = None,
                 debug=False):
        """
        Parse the model file. No output is produced until generate() is called.

        :param xcm_path: The class model *.xcm file
        :param subsystem_path: The subsystem folder that contains the class model
        :param wiki_path: The markdown files will be created/updated in this directory
        :param source_url: Web location of the subsystem folder, used to link to the model source
        :param debug: Run the parser in debug mode
        """
        self.xcm_path = xcm_path
        self.subsystem_path = subsystem_path
        self.wiki_path = wiki_path
        self.source_url = source_url
        self.copied_images: dict[str, Path] = {}
        self.described = 0  # Number of elements with and without a description
        self.undescribed = 0

        _logger.info(f"Parsing the class model: {self.xcm_path}")
        try:
            self.model = ClassModelParser.parse_file(file_input=self.xcm_path, debug=debug)
        except MPException as e:
            _logger.error(f"Cannot parse class model file: {self.xcm_path}")
            sys.exit(str(e))
        _logger.info("Parsing complete")

        self.name = self.model.subsystem['name']
        self.index_title = f"{self.name} Class Model"
        # Imported classes are described with their home subsystem
        self.classes = [c for c in self.model.classes if not c.get('import')]
        # Title of each page to be generated
        self.pages = [self.index_title, *(c['name'] for c in self.classes), *(r['rnum'] for r in self.model.rels)]

    def generate(self, copied_images: dict[str, Path]):
        """
        Generate these markdown (*.md) files:

            <Subsystem-Name>-Class-Model.md -- index of all class and relationship pages
            <Class-Name>.md -- one per non-imported class. Ex: Shaft-Level.md
            <rnum>.md -- one per relationship. Ex: R21.md

        Each image referenced in a description is copied into the wiki.

        :param copied_images: Source of each image copied so far, keyed by location in the wiki. Updated here.
        """
        self.copied_images = copied_images
        self.format_index()
        self.format_classes()
        self.format_relationships()
        if self.undescribed:
            _logger.warning(f"{self.name}: {self.undescribed} of {self.described + self.undescribed} descriptions "
                            f"are missing, placeholders inserted (use -L to list them in the log file)")

    def format_index(self):
        """
        Generate the page that describes the subsystem and links to every class and relationship page
        """
        # The parser does not support a subsystem description yet, so it comes from a separate file
        text = read_description(self.subsystem_path / _subsystem_description_file)
        lines = self.format_description({'description': text} if text else self.model.subsystem,
                                        label=f"{self.name} Subsystem")
        if self.source_url:
            lines += ["", *self.format_diagram()]

        lines += ["", "#### Classes"]
        lines += [f"+ [[{name}]]" for name in sorted(c['name'] for c in self.classes)]
        lines += ["", "#### Relationships"]
        rnums = sorted((r['rnum'] for r in self.model.rels), key=lambda rnum: int(rnum.lstrip('OR')))
        lines += [f"+ [[{rnum}]]" for rnum in rnums]
        self.gen_md_file(name=self.index_title, content=lines)

    def format_diagram(self) -> list[str]:
        """
        Show the class diagram, which links to its full size image, followed by links to the pdf and the model text.
        The image is displayed from its web location rather than copied into the wiki.

        :return: The class diagram section
        """
        lines = ["#### Class Diagram", ""]
        diagram = self.find_file(f"{self.xcm_path.stem}{_diagram_suffix}.svg")
        if diagram:
            # GitHub serves the image itself from raw, blob is a web page that displays it
            url = self.build_source_link(diagram).replace("/blob/", "/raw/", 1)
            lines += [f"[![Class Diagram]({url})]({url})", ""]
        else:
            _logger.warning(f"{self.name}: No {self.xcm_path.stem}{_diagram_suffix}.svg class diagram found to show")

        # Prefer a pdf in the same notation as the image
        pdf = self.find_file(f"{self.xcm_path.stem}{_diagram_suffix}.pdf") or self.find_file(f"{self.xcm_path.stem}.pdf")
        if pdf:
            lines += [f"[download pdf]({self.build_source_link(pdf)})", ""]
        else:
            _logger.warning(f"{self.name}: No class diagram pdf found to link")
        return lines + [f"[class model text]({self.build_source_link(self.xcm_path)})"]

    def find_file(self, name: str) -> Path | None:
        """
        :param name: Name of a file that may be anywhere in the subsystem folder, such as in a layouts folder
        :return: Its path or None if not found
        """
        return next(iter(sorted(self.subsystem_path.rglob(name))), None)

    def build_source_link(self, file: Path) -> str:
        """
        :param file: A file somewhere in the subsystem folder
        :return: Its web location
        """
        return f"{self.source_url}/{quote(file.relative_to(self.subsystem_path).as_posix())}"

    def format_classes(self):
        """
        Generate a page for each class: description, identifiers and attributes
        """
        for c in self.classes:
            _logger.info(f"Formatting class: {c['name']}")
            lines = self.format_description(c, label=c['name'])

            lines += ["", "### Identifiers", ""]
            lines += self.build_id_list(c['attributes'])
            if c.get('id_description'):
                lines += ["", *self.format_text(c['id_description'], c.get('id_description_images', []))]

            lines += ["", "### Attributes", ""]
            lines += self.build_attr_section(cname=c['name'], attributes=c['attributes'])

            self.gen_md_file(name=c['name'], content=lines)

    @staticmethod
    def build_id_list(attributes) -> list[str]:
        """
        Create a list of identifiers from the model parse

        :param attributes: Attribute parse for a single class
        :return: A list of identifier entries ordered by id number
        """
        # An attribute's 'I' value is a list of ID_a tuples, one per identifier in which it participates
        identifiers: dict[int, list[str]] = {}
        for a in attributes:
            for i in a.get('I', []):
                identifiers.setdefault(i.number, []).append(a['name'])
        return [f"{i}. {' + '.join(identifiers[i])}" for i in sorted(identifiers)]

    def build_attr_section(self, cname: str, attributes) -> list[str]:
        """
        Describe each non-referential attribute. Referential attributes are covered by their relationships, so we
        include one only if the modeler has supplied a description.

        :param cname: Name of the class
        :param attributes: Attribute parse for a single class
        :return: All lines of text under the attribute section header
        """
        described = [a for a in attributes if not a.get('R') or a.get('description')]
        if not described:
            return ["No non-referential attributes"]

        lines = []
        for a in described:
            label = f"{cname}.{a['name']}"
            if not a.get('type'):
                _logger.warning(f"No type specified for attribute: {label}")
            lines += [f"#### {a['name']}", ""]
            lines += self.format_description(a, label=label)
            lines += ["", f"**Type:** {a.get('type', '_not specified_')}", ""]
            if a.get('derived'):
                lines += ["**Derived**", ""]
            if a.get('default_value'):
                lines += [f"**Initial value:** `{a['default_value']}`", ""]
        return lines[:-1]  # Without the trailing blank line

    def format_relationships(self):
        """
        Generate a page for each relationship: header, phrases, description and formalization
        """
        for r in self.model.rels:
            _logger.info(f"Formatting relationship: {r['rnum']}")
            if r.get('t_side'):
                lines = self.format_assoc(r)
            elif r.get('ascend'):
                lines = self.format_ordinal(r)
            else:
                lines = self.format_gen(r)

            lines += ["", "---", ""]
            lines += self.format_description(r, label=r['rnum'])
            lines += ["", "### Formalization", ""]
            lines += [f"    {f}" for f in self.build_formalization(r)]

            self.gen_md_file(name=r['rnum'], content=lines)

    @staticmethod
    def format_assoc(r) -> list[str]:
        """
        In the model, each phrase is grouped with the multiplicity and class that it leads to. So this:

            travels through, 1 Shaft
            is conduit for, 1 Cabin

        reads as: Cabin travels through exactly one Shaft, Shaft is conduit for exactly one Cabin

        :param r: The relationship parse
        :return: The association header and phrases
        """
        t, p = r['t_side'], r['p_side']
        mult = _format_rule[(t['mult'], p['mult'])]
        if r.get('assoc_mult'):  # Only present if there is an association class
            mult += f"-{r['assoc_mult']}"
        return [
            f"## {r['rnum']} / {mult}",
            "",
            f"[[{p['cname']}]] {t['phrase']} _{_mult_name[t['mult']]}_ [[{t['cname']}]]",
            "",
            f"[[{t['cname']}]] {p['phrase']} _{_mult_name[p['mult']]}_ [[{p['cname']}]]",
        ]

    @staticmethod
    def format_ordinal(r) -> list[str]:
        """
        :param r: The relationship parse
        :return: The ordinal header and phrases
        """
        a = r['ascend']
        return [f"## {r['rnum']} / Ordinal", "", f"[[{a['cname']}]] {a['highval']}, {a['lowval']}"]

    @staticmethod
    def format_gen(r) -> list[str]:
        """
        :param r: The relationship parse
        :return: The generalization header and is-a phrase
        """
        links = [f"[[{s}]]" for s in r['subclasses']]
        article = "an" if r['subclasses'][0][0] in 'AEIOU' else "a"
        subs = f"{', '.join(links[:-1])} _or_ {links[-1]}" if len(links) > 1 else links[0]
        return [f"## {r['rnum']} / Generalization", "", f"[[{r['superclass']}]] _is {article}_ {subs}"]

    @staticmethod
    def build_formalization(r) -> list[str]:
        """
        Restate the references that formalize a relationship using the same notation as the xcm file

        :param r: The relationship parse
        :return: One line per reference, or the ranking attribute of an ordinal relationship
        """
        def attr_set(side) -> str:
            attrs = side['attrs']
            text = attrs[0] if len(attrs) == 1 else f"({', '.join(attrs)})"
            return f"{side['class']}.{text}"

        if r.get('ascend'):
            oform = r['oform']
            id_tag = "I" if oform['id'] == 1 else f"I{oform['id']}"
            return [f"{r['ascend']['cname']}.{oform['ranking attr']['name']} : {id_tag}"]

        refs = r.get('genrefs') or [r[k] for k in ('ref1', 'ref2') if k in r]
        lines = []
        for ref in refs:
            reflexive = f".{ref['reflexive_phrase']}" if ref.get('reflexive_phrase') else ""
            lines.append(f"{attr_set(ref['source'])} -> {attr_set(ref['target'])}{reflexive}")
        return lines

    def format_description(self, element, label: str) -> list[str]:
        """
        :param element: Parse of a class, attribute or relationship
        :param label: Name of the element, for the log
        :return: Description text, or a visible placeholder if none was supplied
        """
        if not element.get('description'):
            _logger.info(f"No description: {label}")
            self.undescribed += 1
            return [NO_DESCRIPTION]
        self.described += 1
        return self.format_text(element['description'], element.get('description_images', []))

    def format_text(self, text: str, images: list[str]) -> list[str]:
        """
        Pass descriptive text through as is, except that each image marker is replaced by a wiki image link set off
        by blank lines, and the image file is copied into the wiki.

        :param text: Description text from the parse
        :param images: Paths, relative to the xcm file, of the images marked in the text
        :return: Lines of markdown
        """
        links = {f"<{i}>": f"[[{self.copy_image(i)}]]" for i in images}
        lines = []
        after_image = False
        for line in text.split('\n'):
            link = links.get(line.strip())
            if (link or after_image) and line.strip() and lines and lines[-1]:
                lines.append("")
            lines.append(link or line)
            after_image = bool(link)
        return lines

    def copy_image(self, image: str) -> str:
        """
        Copy an image to the same relative location in the wiki. An image outside the model folder goes in the
        wiki image folder.

        :param image: Path relative to the xcm file
        :return: Path relative to the wiki
        """
        wiki_image = PurePosixPath(image)
        if wiki_image.is_absolute() or '..' in wiki_image.parts:
            wiki_image = PurePosixPath(_image_folder) / wiki_image.name

        source = self.xcm_path.parent / image
        if source.is_file():
            previous = self.copied_images.setdefault(str(wiki_image), source)
            if previous != source:
                _logger.warning(f"{wiki_image} in the wiki replaced, since two images have the same name:\n"
                                f"    {previous}\n    {source}")
            target = self.wiki_path / wiki_image
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            _logger.info(f"Copied: {target}")
        else:
            _logger.warning(f"Image not found: {source}")
        return str(wiki_image)

    def gen_md_file(self, name: str, content: list[str]):
        """
        Writes content out to a markdown file

        :param name: The page name, the file name is derived from it
        :param content: Lines of text without newlines
        """
        file_path = self.wiki_path / f"{page_name(name)}.md"
        file_path.write_text("\n".join(content) + "\n", encoding="utf-8")
        _logger.info(f"Created: {file_path}")
