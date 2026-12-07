"""Metadata extractors for the formats required by the assignment."""

import json
import os
import re
from datetime import datetime
from pathlib import Path

from bs4 import BeautifulSoup
from charset_normalizer import from_path
from docx import Document
from openpyxl import load_workbook
from PIL import ExifTags, Image
from pptx import Presentation
from pymediainfo import MediaInfo
from pypdf import PdfReader
from striprtf.striprtf import rtf_to_text


def _json(value):
    return json.dumps(value, ensure_ascii=False, default=str)


def _stats(text):
    return {"characters": len(text), "words": len(re.findall(r"\b\w+\b", text)),
            "lines": len(text.splitlines())}


def _props(properties):
    keys = ("title", "subject", "author", "creator", "keywords", "description",
            "last_modified_by", "created", "modified", "category", "version")
    result = {}
    for key in keys:
        value = getattr(properties, key, None)
        if value is not None:
            result[key] = value.isoformat() if isinstance(value, datetime) else value
    return result


def _image(path):
    with Image.open(path) as image:
        exif = {ExifTags.TAGS.get(key, str(key)): value
                for key, value in image.getexif().items()}
        extra = {key: len(value) if isinstance(value, bytes) else value
                 for key, value in image.info.items()}
        return {"width": image.width, "height": image.height,
                "image_format": image.format, "image_mode": image.mode,
                "frames": getattr(image, "n_frames", 1),
                "dpi": _json(image.info.get("dpi")) if image.info.get("dpi") else None,
                "exif_json": _json(exif), "metadata_json": _json(extra)}


IMAGE_ATTR = ["width", "height", "image_format", "image_mode", "frames",
              "dpi", "exif_json", "metadata_json"]


def get_jpg(path): return _image(path)
def get_jpeg(path): return _image(path)
def get_png(path): return _image(path)
def get_gif(path): return _image(path)
def get_webp(path): return _image(path)
def get_bmp(path): return _image(path)


for _name in ("jpg", "jpeg", "png", "gif", "webp", "bmp"):
    globals()["get_" + _name].attr = IMAGE_ATTR


def _media_tracks(media):
    return _json([
        {key: value for key, value in track.to_data().items()
         if key not in {"complete_name", "folder_name"}}
        for track in media.tracks])


def _video(path):
    media = MediaInfo.parse(path)
    general = media.general_tracks[0] if media.general_tracks else None
    video = media.video_tracks[0] if media.video_tracks else None
    audio = media.audio_tracks[0] if media.audio_tracks else None
    return {"duration_ms": getattr(general, "duration", None),
            "overall_bit_rate": getattr(general, "overall_bit_rate", None),
            "container_format": getattr(general, "format", None),
            "width": getattr(video, "width", None),
            "height": getattr(video, "height", None),
            "frame_rate": getattr(video, "frame_rate", None),
            "video_codec": getattr(video, "codec_id", None) or getattr(video, "format", None),
            "audio_codec": getattr(audio, "codec_id", None) or getattr(audio, "format", None),
            "audio_channels": getattr(audio, "channel_s", None),
            "sample_rate": getattr(audio, "sampling_rate", None),
            "metadata_json": _media_tracks(media)}


VIDEO_ATTR = ["duration_ms", "overall_bit_rate", "container_format", "width",
              "height", "frame_rate", "video_codec", "audio_codec",
              "audio_channels", "sample_rate", "metadata_json"]


def get_mp4(path): return _video(path)
def get_mkv(path): return _video(path)
def get_mov(path): return _video(path)
def get_avi(path): return _video(path)
def get_webm(path): return _video(path)
def get_mpg(path): return _video(path)
def get_mpeg(path): return _video(path)


for _name in ("mp4", "mkv", "mov", "avi", "webm", "mpg", "mpeg"):
    globals()["get_" + _name].attr = VIDEO_ATTR


def get_wav(path):
    media = MediaInfo.parse(path)
    general = media.general_tracks[0] if media.general_tracks else None
    audio = media.audio_tracks[0] if media.audio_tracks else None
    return {"duration_ms": getattr(general, "duration", None),
            "overall_bit_rate": getattr(general, "overall_bit_rate", None),
            "container_format": getattr(general, "format", None),
            "audio_codec": getattr(audio, "codec_id", None) or getattr(audio, "format", None),
            "audio_channels": getattr(audio, "channel_s", None),
            "sample_rate": getattr(audio, "sampling_rate", None),
            "metadata_json": _media_tracks(media)}


get_wav.attr = ["duration_ms", "overall_bit_rate", "container_format",
                "audio_codec", "audio_channels", "sample_rate", "metadata_json"]


def get_docx(path):
    doc = Document(path)
    props = _props(doc.core_properties)
    text = "\n".join(p.text for p in doc.paragraphs)
    return {"title": props.get("title"), "author": props.get("author"),
            "subject": props.get("subject"), "created": props.get("created"),
            "modified": props.get("modified"), "paragraphs": len(doc.paragraphs),
            "tables": len(doc.tables), "sections": len(doc.sections),
            **_stats(text), "metadata_json": _json(props)}


get_docx.attr = ["title", "author", "subject", "created", "modified",
                 "paragraphs", "tables", "sections", "characters", "words",
                 "lines", "metadata_json"]


def get_xlsx(path):
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        props = _props(book.properties)
        sheets = [{"name": ws.title, "rows": ws.max_row, "columns": ws.max_column}
                  for ws in book.worksheets]
        return {"title": props.get("title"), "author": props.get("creator"),
                "subject": props.get("subject"), "created": props.get("created"),
                "modified": props.get("modified"), "sheet_count": len(sheets),
                "sheet_names": _json(book.sheetnames),
                "rows": sum(s["rows"] or 0 for s in sheets),
                "columns": max((s["columns"] or 0 for s in sheets), default=0),
                "metadata_json": _json({"properties": props, "sheets": sheets})}
    finally:
        book.close()


get_xlsx.attr = ["title", "author", "subject", "created", "modified",
                 "sheet_count", "sheet_names", "rows", "columns", "metadata_json"]


def get_pptx(path):
    prs = Presentation(path)
    props = _props(prs.core_properties)
    return {"title": props.get("title"), "author": props.get("author"),
            "subject": props.get("subject"), "created": props.get("created"),
            "modified": props.get("modified"), "slide_count": len(prs.slides),
            "slide_width": prs.slide_width, "slide_height": prs.slide_height,
            "metadata_json": _json(props)}


get_pptx.attr = ["title", "author", "subject", "created", "modified",
                 "slide_count", "slide_width", "slide_height", "metadata_json"]


def get_txt(path):
    if Path(path).stat().st_size == 0:
        return {"encoding": None, **_stats("")}
    match = from_path(path).best()
    if match is None:
        raise ValueError(f"Не удалось определить кодировку: {path}")
    return {"encoding": match.encoding, **_stats(str(match))}


get_txt.attr = ["encoding", "characters", "words", "lines"]


def get_rtf(path):
    raw = Path(path).read_bytes().decode("latin-1")
    codepage = re.search(r"\\ansicpg(\d+)", raw)
    encoding = f"cp{codepage.group(1)}" if codepage else "cp1252"
    text = rtf_to_text(raw, encoding=encoding, errors="replace")
    return {"encoding": encoding, **_stats(text)}


get_rtf.attr = get_txt.attr


def get_pdf(path):
    reader = PdfReader(path)
    if reader.is_encrypted and not reader.decrypt(""):
        return {"pdf_encrypted": 1,
                "metadata_error": "PDF password required"}
    props = dict(reader.metadata or {})
    first = reader.pages[0] if reader.pages else None
    return {"page_count": len(reader.pages), "pdf_encrypted": int(reader.is_encrypted),
            "title": props.get("/Title"), "author": props.get("/Author"),
            "subject": props.get("/Subject"),
            "page_width": float(first.mediabox.width) if first else None,
            "page_height": float(first.mediabox.height) if first else None,
            "metadata_json": _json(props)}


get_pdf.attr = ["page_count", "pdf_encrypted", "title", "author", "subject",
                "page_width", "page_height", "metadata_json", "metadata_error"]


def get_html(path):
    soup = BeautifulSoup(Path(path).read_bytes(), "html.parser")
    meta = [{"name": tag.get("name") or tag.get("property"),
             "content": tag.get("content")} for tag in soup.find_all("meta")]
    return {"title": soup.title.get_text(strip=True) if soup.title else None,
            "html_lang": soup.html.get("lang") if soup.html else None,
            "encoding": soup.original_encoding,
            "links": len(soup.find_all("a", href=True)),
            "images": len(soup.find_all("img")),
            "headings": len(soup.find_all(re.compile(r"h[1-6]$"))),
            **_stats(soup.get_text(" ", strip=True)), "metadata_json": _json(meta)}


get_html.attr = ["title", "html_lang", "encoding", "links", "images",
                 "headings", "characters", "words", "lines", "metadata_json"]


def get_htm(path): return get_html(path)
get_htm.attr = get_html.attr


def get_unknown(path): return {}
get_unknown.attr = []


def get_default(path):
    stat = os.stat(path)
    return {"size": stat.st_size, "path": str(Path(path).resolve()),
            "ext": Path(path).suffix.lstrip(".").lower(),
            "mtime": datetime.fromtimestamp(stat.st_mtime).isoformat(sep=" ", timespec="seconds"),
            "ctime": datetime.fromtimestamp(stat.st_ctime).isoformat(sep=" ", timespec="seconds")}


get_default.attr = ["size", "path", "ext", "mtime", "ctime"]
