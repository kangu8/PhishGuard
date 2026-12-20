"""Read bounded PDF text, URI annotations and raster images in the offline worker."""

import io
from itertools import islice

import zxingcpp
from PIL import Image
from pypdf import PdfReader, apply_configuration
from pypdf.errors import PyPdfError

from processor.context import WEB_TEXT

PDF_ERRORS = (
    PyPdfError,
    ValueError,
    TypeError,
    KeyError,
    OSError,
    RuntimeError,
    AttributeError,
    IndexError,
    ArithmeticError,
    Image.DecompressionBombError,
)

LIMITS = {
    "maximum_declared_stream_length": 5_242_880,
    "zlib_maximum_output_length": 12_000_000,
    "ascii85_maximum_output_length": 12_000_000,
    "lzw_maximum_output_length": 12_000_000,
    "run_length_maximum_output_length": 12_000_000,
    "stream_decoding_work_maximum_length": 32_000_000,
    "image_maximum_buffer_size": 12_000_000,
    "page_tree_maximum_entries": 2000,
    "xform_maximum_invocations_per_extraction": 100,
    "stream_filters_maximum_length": 4,
    "annotations_maximum_per_page": 100,
    "array_maximum_element_count": 20000,
    "dictionary_maximum_element_count": 20000,
}
IMAGE_FILTERS = {"/ASCII85Decode", "/DCTDecode", "/FlateDecode", "/ASCIIHexDecode"}


def inspect_pdf(data, gaps, url, qr, requests, ocr):
    """Callbacks accept transient text. Return whether any content was readable."""
    gaps.add("pdf_limited")
    if len(data) > 5242880:
        gaps.add("limit")
        return False
    readable = False
    images = 0
    pixels = 0
    with apply_configuration(**LIMITS):
        reader = PdfReader(io.BytesIO(data), strict=True)
        if reader.is_encrypted:
            gaps.add("pdf_encrypted")
            return False
        if len(reader.pages) > 10:
            gaps.add("limit")
        for page in islice(reader.pages, 10):
            annotations = page.get("/Annots", [])
            if hasattr(annotations, "get_object"):
                annotations = annotations.get_object()
            if len(annotations) > 100:
                gaps.add("limit")
            for ref in islice(annotations, 100):
                annotation = ref.get_object()
                if annotation.get("/Subtype") != "/Link" or "/A" not in annotation:
                    continue
                action = annotation["/A"]
                if action.get("/S") == "/URI" and isinstance(action.get("/URI"), str):
                    readable = bool(url(action["/URI"], "PDF link")) or readable
            text = page.extract_text()
            if len(text) > 30000:
                gaps.add("limit")
                text = text[:30000]
            if text.strip():
                readable = True
                requests(text)
                for match in WEB_TEXT.finditer(text):
                    url(match[0].rstrip(".,;:!?)"), "PDF text")
            if "/Resources" not in page or "/XObject" not in page["/Resources"]:
                continue
            objects = page["/Resources"]["/XObject"]
            for name in objects:
                obj = objects[name]
                if obj.get("/Subtype") != "/Image":
                    continue
                images += 1
                width, height = int(obj["/Width"]), int(obj["/Height"])
                pixels += width * height
                if images > 8 or pixels > 12_000_000 or min(width, height) <= 0:
                    gaps.add("limit")
                    break
                filters = obj.get("/Filter", [])
                if isinstance(filters, str):
                    filters = [filters]
                if (
                    not set(filters) <= IMAGE_FILTERS
                    or "/SMask" in obj
                    or "/Mask" in obj
                ):
                    gaps.add("image")
                    continue
                im = page.images[name].image
                if im is None or im.size != (width, height):
                    gaps.add("image")
                    continue
                if len(text.strip()) < 20 and width * height >= 40000:
                    readable = ocr(im, "PDF OCR") or readable
                for code in islice(
                    zxingcpp.read_barcodes(
                        im.convert("RGB"), formats=zxingcpp.BarcodeFormat.QRCode
                    ),
                    10,
                ):
                    target = (
                        url(code.text, "PDF QR")
                        if code.text.lower().startswith(("http://", "https://"))
                        else ""
                    )
                    qr.append(target or "opaque")
                    readable = readable or bool(target)
    return readable
