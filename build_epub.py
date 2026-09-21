"""构建最小 EPUB 3 示例并校验关键容器约束。

输入是本脚本同目录下的 EPUB 源文件，输出是同目录中的
``minimal-learning.epub``。本脚本只校验教学示例使用的关键约束，不能替代
完整的 EPUBCheck。
"""

from __future__ import annotations

import logging
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

LOGGER = logging.getLogger("epub-builder")
ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "minimal-learning.epub"
MIMETYPE = b"application/epub+zip"
REQUIRED_FILES = (
    "mimetype",
    "META-INF/container.xml",
    "EPUB/package.opf",
    "EPUB/nav.xhtml",
    "EPUB/chapter.xhtml",
    "EPUB/styles/style.css",
)
ZIP_TIMESTAMP = (2026, 9, 21, 0, 0, 0)


def normalize_mimetype() -> None:
    """把特殊的 mimetype 文件规范化为 EPUB 要求的精确字节。"""
    mimetype_path = ROOT / "mimetype"
    try:
        current = mimetype_path.read_bytes()
        if current != MIMETYPE:
            mimetype_path.write_bytes(MIMETYPE)
            LOGGER.info("已移除 mimetype 中不允许的换行或 BOM")
    except OSError as error:
        raise OSError(f"无法规范化 mimetype：{error}") from error


def parse_xml(relative_path: str) -> None:
    """确认一个 XML 或 XHTML 源文件格式良好。

    Args:
        relative_path: 相对于 EPUB 源目录的文件路径。

    Raises:
        ValueError: 文件无法读取或不是格式良好的 XML。
    """
    try:
        ElementTree.parse(ROOT / relative_path)
    except (OSError, ElementTree.ParseError) as error:
        raise ValueError(f"XML/XHTML 无法解析：{relative_path}: {error}") from error


def validate_sources() -> None:
    """校验构建所需文件、mimetype 字节和 XML 语法。

    Raises:
        FileNotFoundError: 缺少构建所需的源文件。
        ValueError: mimetype 不精确或 XML/XHTML 无法解析。
    """
    missing = [path for path in REQUIRED_FILES if not (ROOT / path).is_file()]
    if missing:
        raise FileNotFoundError(f"缺少 EPUB 源文件：{', '.join(missing)}")
    actual_mimetype = (ROOT / "mimetype").read_bytes()
    if actual_mimetype != MIMETYPE:
        raise ValueError("mimetype 必须只包含 application/epub+zip，且不能带换行或 BOM")
    for relative_path in REQUIRED_FILES:
        if relative_path.endswith((".xml", ".opf", ".xhtml")):
            parse_xml(relative_path)


def add_file(archive: zipfile.ZipFile, relative_path: str, compression: int) -> None:
    """把源文件以固定时间戳写入 EPUB，确保构建结果可重复。

    Args:
        archive: 正在写入的 ZIP 容器。
        relative_path: 相对于 EPUB 源目录的文件路径。
        compression: ``zipfile`` 压缩方式常量。
    """
    info = zipfile.ZipInfo(relative_path, ZIP_TIMESTAMP)
    info.compress_type = compression
    info.external_attr = 0o100644 << 16
    archive.writestr(info, (ROOT / relative_path).read_bytes())


def build() -> None:
    """校验源文件、生成 EPUB，然后校验容器结构。"""
    normalize_mimetype()
    validate_sources()
    with zipfile.ZipFile(OUTPUT, "w") as archive:
        add_file(archive, "mimetype", zipfile.ZIP_STORED)
        for relative_path in REQUIRED_FILES[1:]:
            add_file(archive, relative_path, zipfile.ZIP_DEFLATED)
    validate_archive()


def validate_archive() -> None:
    """校验成品中 mimetype 的顺序、压缩方式和必需文件。

    Raises:
        ValueError: EPUB 容器违反本示例覆盖的关键结构约束。
    """
    with zipfile.ZipFile(OUTPUT) as archive:
        entries = archive.infolist()
        if not entries or entries[0].filename != "mimetype":
            raise ValueError("EPUB 中第一项必须是 mimetype")
        if entries[0].compress_type != zipfile.ZIP_STORED:
            raise ValueError("EPUB 中的 mimetype 不得压缩")
        if archive.read("mimetype") != MIMETYPE:
            raise ValueError("EPUB 中的 mimetype 内容不正确")
        archived = {entry.filename for entry in entries}
        missing = set(REQUIRED_FILES) - archived
        if missing:
            raise ValueError(f"EPUB 包缺少文件：{', '.join(sorted(missing))}")
    LOGGER.info("已生成并完成结构校验：%s", OUTPUT)


def main() -> int:
    """运行构建流程并返回适合命令行使用的退出码。"""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        build()
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        LOGGER.error("生成 EPUB 失败：%s", error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
