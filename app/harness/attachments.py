"""Convert selected files into chat-completion content blocks."""
import base64
import io
import os
import sys
import uuid
import zipfile

import docx
import openpyxl
from PIL import Image, ImageGrab
from docx.opc.exceptions import PackageNotFoundError
from docx.table import Table
from docx.text.paragraph import Paragraph
from lxml.etree import XMLSyntaxError
from openpyxl.utils.exceptions import InvalidFileException
from pypdf import PdfReader
from pypdf.errors import DependencyError, PyPdfError

from .sysTranslations import prompt
from .uiTranslations import t

MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_TOTAL_BYTES = 4 * 1024 * 1024
MAX_PDF_BYTES = 20 * 1024 * 1024
MAX_MESSAGE_BYTES = 20 * 1024 * 1024
MAX_DOCUMENT_BYTES = 20 * 1024 * 1024
MAX_TEXT_CHARS = 500000
MAX_CELLS = 20000


def clipboard_attachments():
    if sys.platform != "win32":
        return []
    content = ImageGrab.grabclipboard()
    if isinstance(content, Image.Image):
        try:
            with io.BytesIO() as output:
                content.save(output, format="PNG")
                data = output.getvalue()
        finally:
            content.close()
        if len(data) > MAX_FILE_BYTES:
            raise ValueError(t("attachments.error_pasted_size"))
        return [{"name": "imagem-colada-%s.png" % uuid.uuid4().hex[:8], "data": data}]
    if isinstance(content, list) and content:
        for path in content:
            with open(path, "rb") as f:
                header = f.read(12)
            if not _image_type(header):
                return []
            if os.path.getsize(path) > MAX_FILE_BYTES:
                raise ValueError(t("attachments.error_file_size", name=os.path.basename(path)))
        return content
    return []


def _image_type(data):
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def _check_office_archive(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if sum(item.file_size for item in archive.infolist()) > MAX_DOCUMENT_BYTES:
            raise ValueError(t("attachments.error_doc_uncompressed_size"))
        if any(item.flag_bits & 1 for item in archive.infolist()):
            raise ValueError(t("attachments.error_doc_encrypted"))


def _extract_document(data, ext):
    try:
        if ext == ".pdf":
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted:
                raise ValueError(t("attachments.error_pdf_encrypted"))
            if len(reader.pages) > 100:
                raise ValueError(t("attachments.error_pdf_pages"))
            parts = []
            size = 0
            for i, page in enumerate(reader.pages):
                part = prompt("attachment_page", page=i + 1, text=page.extract_text())
                size += len(part)
                if size > MAX_TEXT_CHARS:
                    raise ValueError(t("attachments.error_text_limit"))
                parts.append(part)
            body = "\n".join(parts)
            if not any(page.strip() for page in [p.split("\n", 1)[1] for p in parts]):
                raise ValueError(t("attachments.error_pdf_no_text"))
            return body
        _check_office_archive(data)
        if ext == ".docx":
            document = docx.Document(io.BytesIO(data))
            parts = []
            for element in document.element.body.iterchildren():
                if element.tag.endswith("}p"):
                    parts.append(Paragraph(element, document).text)
                elif element.tag.endswith("}tbl"):
                    table = Table(element, document)
                    parts.extend("\t".join(cell.text for cell in row.cells) for row in table.rows)
            body = "\n".join(parts)
        else:
            workbook = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=False, keep_links=False)
            try:
                parts = []
                count = 0
                size = 0
                for sheet in workbook.worksheets:
                    if sheet.max_row and sheet.max_column and sheet.max_row * sheet.max_column > MAX_CELLS:
                        raise ValueError(t("attachments.error_sheet_cells"))
                    parts.append(prompt("attachment_sheet", title=sheet.title))
                    for row in sheet.iter_rows(values_only=True):
                        count += len(row)
                        if count > MAX_CELLS:
                            raise ValueError(t("attachments.error_sheet_cells"))
                        line = "\t".join("" if value is None else str(value) for value in row)
                        size += len(line)
                        if size > MAX_TEXT_CHARS:
                            raise ValueError(t("attachments.error_text_limit"))
                        parts.append(line)
                body = "\n".join(parts)
            finally:
                workbook.close()
        if len(body) > MAX_TEXT_CHARS:
            raise ValueError(t("attachments.error_text_limit"))
        if not body.strip():
            raise ValueError(t("attachments.error_doc_no_text"))
        return body
    except (DependencyError, PyPdfError, zipfile.BadZipFile, PackageNotFoundError, XMLSyntaxError,
            InvalidFileException, KeyError) as e:
        raise ValueError(t("attachments.error_doc_read", error=e)) from e


def prepare_content(text, paths):
    blocks = [{"type": "text", "text": text}]
    files = []
    total = 0
    other_total = 0
    for path in paths:
        if isinstance(path, dict):
            name, data = path.get("name"), path.get("data")
            if not isinstance(name, str) or not name or not isinstance(data, bytes) or not _image_type(data):
                raise ValueError(t("attachments.error_pasted_invalid"))
            is_pdf = False
        else:
            name = os.path.basename(path)
            with open(path, "rb") as f:
                header = f.read(12)
                is_pdf = os.path.splitext(name)[1].lower() == ".pdf" and not _image_type(header)
                limit = MAX_PDF_BYTES if is_pdf else MAX_FILE_BYTES
                data = header + f.read(max(0, limit + 1 - len(header)))
        if is_pdf and len(data) > MAX_PDF_BYTES:
            raise ValueError(t("attachments.error_pdf_size", name=name))
        if not is_pdf and len(data) > MAX_FILE_BYTES:
            raise ValueError(t("attachments.error_file_size", name=name))
        total += len(data)
        if not is_pdf:
            other_total += len(data)
            if other_total > MAX_TOTAL_BYTES:
                raise ValueError(t("attachments.error_non_pdf_total"))
        if total > MAX_MESSAGE_BYTES:
            raise ValueError(t("attachments.error_total_size"))
        name = os.path.basename(name).replace("\n", " ").replace("\r", " ")
        block_index = len(blocks)
        image_type = _image_type(data)
        if image_type:
            blocks.append({"type": "text", "text": "Imagem anexada: " + name})
            blocks.append({"type": "image_url", "image_url": {
                "url": "data:%s;base64,%s" % (image_type, base64.b64encode(data).decode("ascii"))}})
        else:
            ext = os.path.splitext(name)[1].lower()
            if ext in (".pdf", ".docx", ".xlsx"):
                body = _extract_document(data, ext)
            else:
                try:
                    body = data.decode("utf-8-sig")
                except UnicodeDecodeError:
                    raise ValueError(t("attachments.error_unsupported_format", name=name))
                if any(ord(c) < 32 and c not in "\n\r\t" for c in body):
                    raise ValueError(t("attachments.error_binary_unsupported", name=name))
            blocks.append({"type": "text", "text": "Arquivo anexado: %s\n%s" % (name, body)})
        files.append({"name": name, "data": data, "block": block_index})
    return (blocks if paths else text), files


def make_content(text, paths):
    return prepare_content(text, paths)[0]


def display_content(content):
    if isinstance(content, str):
        return content
    lines = []
    for index, block in enumerate(content or []):
        if block.get("type") == "text":
            text = block.get("text", "")
            if index and text.startswith(("Arquivo anexado: ", "Imagem anexada: ")):
                text = text.split("\n", 1)[0]
            lines.append(text)
    return "\n".join(lines)
