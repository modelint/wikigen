"""
description.py – Read descriptive text and copy the images it refers to into the wiki
"""

# System
import logging
import re
import shutil
from pathlib import Path, PurePosixPath

_logger = logging.getLogger(__name__)

IMAGE_FOLDER = "images"

# An image reference in a description file is written the same way as in an xcm file: <file.png> on a line by itself
_image_line = re.compile(r'^( *)<([^<>:\n]+\.(?:png|jpg|jpeg|gif|svg|pdf))>[ \t]*$', re.IGNORECASE | re.MULTILINE)


def read_description(path: Path) -> dict:
    """
    Read an optional markdown file that describes a domain or subsystem. The result uses the same keys as the
    description of a model element in the xcm parse.

    :param path: The markdown file
    :return: The text and the image paths relative to the file, or an empty dictionary if the file is absent or blank
    """
    text = path.read_text(encoding="utf-8").strip() if path.is_file() else ""
    if not text:
        return {}

    images = []

    def mark_image(m: re.Match) -> str:
        # As in an xcm file, a file name without any folder is in the standard image folder
        image = m[2] if '/' in m[2] else f"{IMAGE_FOLDER}/{m[2]}"
        images.append(image)
        return f"{m[1]}<{image}>"

    return {'description': _image_line.sub(mark_image, text), 'description_images': images}


def format_text(text: str, images: list[str], source_dir: Path, wiki_path: Path,
                copied_images: dict[str, Path]) -> list[str]:
    """
    Pass descriptive text through as is, except that each image marker is replaced by a wiki image link set off
    by blank lines, and the image file is copied into the wiki.

    :param text: Description text
    :param images: Paths, relative to the source folder, of the images marked in the text
    :param source_dir: The folder containing the file that the text came from
    :param wiki_path: The wiki folder
    :param copied_images: Source of each image copied so far, keyed by location in the wiki. Updated here.
    :return: Lines of markdown
    """
    links = {f"<{i}>": f"[[{copy_image(i, source_dir, wiki_path, copied_images)}]]" for i in images}
    lines = []
    after_image = False
    for line in text.split('\n'):
        link = links.get(line.strip())
        if (link or after_image) and line.strip() and lines and lines[-1]:
            lines.append("")
        lines.append(link or line)
        after_image = bool(link)
    return lines


def copy_image(image: str, source_dir: Path, wiki_path: Path, copied_images: dict[str, Path]) -> str:
    """
    Copy an image to the same relative location in the wiki. An image outside the source folder goes in the
    wiki image folder.

    :param image: Path relative to the source folder
    :param source_dir: The folder containing the file that refers to the image
    :param wiki_path: The wiki folder
    :param copied_images: Source of each image copied so far, keyed by location in the wiki. Updated here.
    :return: Path relative to the wiki
    """
    wiki_image = PurePosixPath(image)
    if wiki_image.is_absolute() or '..' in wiki_image.parts:
        wiki_image = PurePosixPath(IMAGE_FOLDER) / wiki_image.name

    source = source_dir / image
    if source.is_file():
        previous = copied_images.setdefault(str(wiki_image), source)
        if previous != source:
            _logger.warning(f"{wiki_image} in the wiki replaced, since two images have the same name:\n"
                            f"    {previous}\n    {source}")
        target = wiki_path / wiki_image
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        _logger.info(f"Copied: {target}")
    else:
        _logger.warning(f"Image not found: {source}")
    return str(wiki_image)
