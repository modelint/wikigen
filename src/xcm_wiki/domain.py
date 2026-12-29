"""
domain.py – Generate the wiki for a single modeled domain
"""

# System
import logging
import sys
from pathlib import Path

from xcm_wiki.cm import ClassModelFile, NO_DESCRIPTION, page_name
from xcm_wiki.description import format_text, read_description

_logger = logging.getLogger(__name__)

_class_model_folder = "class-model"
_domain_description_file = "domain.md"


class Domain:
    """
    A domain folder contains one folder per subsystem, each with a single class model. The domain and subsystem
    description files are optional, as is an images folder next to each:

        vehicle-guidance/
            domain.md
            ego/
                subsystem.md
                class-model/
                    ego.xcm
            road/
                subsystem.md
                class-model/
                    road.xcm
    """

    def __init__(self, domain_dir: str, wiki_dir: str, source_url: str | None = None, debug=False):
        """
        Parse all class models in the domain and generate the wiki. Nothing is written unless every model is valid.

        :param domain_dir: The domain folder
        :param wiki_dir: The markdown files will be created/updated in this directory
        :param source_url: Web location of the domain folder, used to link to the model source
        :param debug: Run the parser in debug mode
        """
        self.path = Path(domain_dir).resolve()
        self.wiki_path = Path(wiki_dir).resolve()

        self.subsystems = [
            ClassModelFile(xcm_path=xcm_path, subsystem_path=subsystem_path, wiki_path=self.wiki_path,
                           source_url=f"{source_url.rstrip('/')}/{subsystem_path.name}" if source_url else None,
                           debug=debug)
            for subsystem_path, xcm_path in self.find_models()
        ]
        self.subsystems.sort(key=lambda s: s.model.subsystem['range'])  # Order by relationship numbering
        self.name = self.validate()
        self.about_page = f"{page_name(self.name)}-Domain"

        self.wiki_path.mkdir(exist_ok=True)  # Create the wiki dir if it does not exist
        self.update_sidebar()
        copied_images: dict[str, Path] = {}  # Shared, since all pages use the same wiki image folder
        self.update_about_page(copied_images)
        for s in self.subsystems:
            s.generate(copied_images)

    def find_models(self) -> list[tuple[Path, Path]]:
        """
        :return: The subsystem folder and xcm file path of each subsystem
        """
        if not self.path.is_dir():
            sys.exit(f"Domain folder not found: {self.path}")

        models = []
        for folder in sorted(self.path.glob(f"*/{_class_model_folder}")):
            xcm_files = sorted(folder.glob("*.xcm"))
            if len(xcm_files) != 1:
                sys.exit(f"Expected one xcm file, but found {len(xcm_files)} in: {folder}")
            models.append((folder.parent, xcm_files[0]))
        if not models:
            sys.exit(f"No <subsystem>/{_class_model_folder} folders found in domain folder: {self.path}")
        return models

    def validate(self) -> str:
        """
        Verify that all subsystems belong to the same domain and that no two would generate the same page

        :return: The name of the domain
        """
        domain_names = {s.model.domain['name'] for s in self.subsystems}
        if len(domain_names) > 1:
            found = "\n".join(f"    {s.model.domain['name']}: {s.xcm_path}" for s in self.subsystems)
            sys.exit(f"All subsystems must be in the same domain, but found:\n{found}")

        sources: dict[str, Path] = {}
        for s in self.subsystems:
            for page in s.pages:
                if page in sources:
                    sys.exit(f"{page} is defined more than once in the domain:\n"
                             f"    {sources[page]}\n    {s.xcm_path}")
                sources[page] = s.xcm_path
        return domain_names.pop()

    def update_sidebar(self):
        """
        Create the sidebar with a section for this domain, but only if there isn't one. The user is free to rearrange
        and add to an existing sidebar, so we never change it and just warn if any of our pages aren't linked.
        """
        links = {self.about_page: f"### [[About this domain|{self.about_page}]]"}
        for s in self.subsystems:
            page = page_name(s.index_title)
            links[page] = f"### [[{s.name} Subsystem|{page}]]"

        sidebar_path = self.wiki_path / "_Sidebar.md"
        if sidebar_path.exists():
            _logger.info(f"Keeping existing sidebar: {sidebar_path}")
            # A wiki link may be written with either spaces or hyphens and in any case
            sidebar = page_name(sidebar_path.read_text(encoding="utf-8")).lower()
            for page, link in links.items():
                if page.lower() not in sidebar:
                    _logger.warning(f"Sidebar has no link to {page}. To add it: {link}")
        else:
            lines = [f"## The {self.name} Domain", *links.values()]
            sidebar_path.write_text("\n\n".join(lines) + "\n", encoding="utf-8")
            _logger.info(f"Created: {sidebar_path}")

    def update_about_page(self, copied_images: dict[str, Path]):
        """
        Generate the page that describes the domain from the domain description file. Without that file, the page
        belongs to the user, so we supply only a placeholder and never change an existing page.

        :param copied_images: Source of each image copied so far, keyed by location in the wiki. Updated here.
        """
        about_path = self.wiki_path / f"{self.about_page}.md"
        description = read_description(self.path / _domain_description_file)
        if description:
            lines = format_text(description['description'], description['description_images'],
                                self.path, self.wiki_path, copied_images)
            about_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            _logger.info(f"Created: {about_path}")
        elif not about_path.exists():
            about_path.write_text(NO_DESCRIPTION + "\n", encoding="utf-8")
            _logger.warning(f"No domain description. Created placeholder: {about_path.name}")
