import os
import re
import logging
import fitz  # PyMuPDF
from typing import List, Dict, Any, Optional
from concurrent.futures import ProcessPoolExecutor, as_completed

logger = logging.getLogger("paper_extractor")


class PDFExtractor:
    """
    A class to extract structured text/words, figures, tables, and metadata
    from a PDF document. Supports context manager protocol.
    """
    def __init__(self, pdf_path: str, ocr: bool = False):
        """
        Initialize the PDFExtractor.

        Args:
            pdf_path: Path to the PDF file.
            ocr: If True, enable OCR mode for scanned PDFs (requires pytesseract).
        """
        self.pdf_path = pdf_path
        self.ocr = ocr
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        try:
            self.doc = fitz.open(pdf_path)
        except Exception as e:
            raise ValueError(f"Failed to open PDF file {pdf_path}: {e}")

        if self.ocr:
            try:
                import pytesseract  # noqa: F401
            except ImportError:
                raise ImportError(
                    "OCR mode requires pytesseract. "
                    "Install it with: pip install paper-extractor[ocr]"
                )

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def close(self):
        """Close the PDF document and release resources."""
        if hasattr(self, 'doc') and self.doc:
            self.doc.close()
            self.doc = None

    @property
    def page_count(self) -> int:
        """Returns the total number of pages in the PDF."""
        return len(self.doc) if self.doc else 0

    # -------------------------------------------------------------------------
    # Metadata Extraction
    # -------------------------------------------------------------------------

    def extract_metadata(self) -> Dict[str, Any]:
        """
        Extract PDF metadata (title, author, subject, keywords, creator,
        producer, creation date, modification date, page count, file size).

        Returns:
            A dictionary of metadata fields.
        """
        meta = self.doc.metadata or {}
        file_size = os.path.getsize(self.pdf_path) if os.path.exists(self.pdf_path) else None

        return {
            "title": meta.get("title", ""),
            "author": meta.get("author", ""),
            "subject": meta.get("subject", ""),
            "keywords": meta.get("keywords", ""),
            "creator": meta.get("creator", ""),
            "producer": meta.get("producer", ""),
            "creation_date": meta.get("creationDate", ""),
            "modification_date": meta.get("modDate", ""),
            "page_count": self.page_count,
            "file_size_bytes": file_size,
        }

    # -------------------------------------------------------------------------
    # Word Extraction
    # -------------------------------------------------------------------------

    def extract_words(self) -> List[Dict[str, Any]]:
        """
        Extract all words from the PDF with their layout coordinates.

        Returns:
            A list of dicts, each representing a word:
            {
                "word": str,
                "page": int,
                "x0": float, "y0": float, "x1": float, "y1": float,
                "block_no": int, "line_no": int, "word_no": int
            }
        """
        all_words = []
        for page_idx in range(self.page_count):
            page = self.doc[page_idx]

            if self.ocr:
                ocr_words = self._ocr_page_words(page, page_idx)
                all_words.extend(ocr_words)
            else:
                words = page.get_text("words")
                for w in words:
                    all_words.append({
                        "word": w[4],
                        "page": page_idx + 1,
                        "x0": round(w[0], 2),
                        "y0": round(w[1], 2),
                        "x1": round(w[2], 2),
                        "y1": round(w[3], 2),
                        "block_no": w[5],
                        "line_no": w[6],
                        "word_no": w[7],
                    })
        return all_words

    def _ocr_page_words(self, page, page_idx: int) -> List[Dict[str, Any]]:
        """Run OCR on a single page and return word-level results."""
        import pytesseract
        from PIL import Image
        import io

        # Render page at 300 DPI for good OCR accuracy
        mat = fitz.Matrix(300 / 72, 300 / 72)
        pix = page.get_pixmap(matrix=mat)
        img = Image.open(io.BytesIO(pix.tobytes("png")))

        # Use pytesseract to get word-level data with bounding boxes
        data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)

        words = []
        scale = 72 / 300  # Convert pixel coords back to PDF points
        for i in range(len(data["text"])):
            text = data["text"][i].strip()
            if not text:
                continue
            words.append({
                "word": text,
                "page": page_idx + 1,
                "x0": round(data["left"][i] * scale, 2),
                "y0": round(data["top"][i] * scale, 2),
                "x1": round((data["left"][i] + data["width"][i]) * scale, 2),
                "y1": round((data["top"][i] + data["height"][i]) * scale, 2),
                "block_no": data["block_num"][i],
                "line_no": data["line_num"][i],
                "word_no": data["word_num"][i],
            })
        return words

    # -------------------------------------------------------------------------
    # Text Block Extraction
    # -------------------------------------------------------------------------

    def extract_text_blocks(self) -> List[Dict[str, Any]]:
        """
        Extract text blocks from the PDF.

        Returns:
            A list of dicts, each representing a block of text:
            {
                "text": str, "page": int,
                "x0": float, "y0": float, "x1": float, "y1": float,
                "block_no": int, "block_type": int  # 0=text, 1=image
            }
        """
        all_blocks = []
        for page_idx in range(self.page_count):
            page = self.doc[page_idx]
            blocks = page.get_text("blocks")
            for b in blocks:
                all_blocks.append({
                    "text": b[4].strip(),
                    "page": page_idx + 1,
                    "x0": round(b[0], 2),
                    "y0": round(b[1], 2),
                    "x1": round(b[2], 2),
                    "y1": round(b[3], 2),
                    "block_no": b[5],
                    "block_type": b[6],
                })
        return all_blocks

    # -------------------------------------------------------------------------
    # Figure / Image Extraction
    # -------------------------------------------------------------------------

    def extract_figures(
        self,
        output_dir: str,
        min_width: int = 50,
        min_height: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        Extract embedded images (figures) from the PDF and save them to output_dir.
        Filters out small images (like icons or symbols) using min_width/min_height.

        Args:
            output_dir: Directory where extracted images will be saved.
            min_width: Minimum width in pixels to extract.
            min_height: Minimum height in pixels to extract.

        Returns:
            A list of dicts with metadata for each extracted image.
        """
        os.makedirs(output_dir, exist_ok=True)

        extracted_images: List[Dict[str, Any]] = []
        processed_xrefs: set = set()

        for page_idx in range(self.page_count):
            page = self.doc[page_idx]
            image_list = page.get_images(full=True)

            for img_info in image_list:
                xref = img_info[0]

                if xref in processed_xrefs or xref == 0:
                    continue

                try:
                    base_image = self.doc.extract_image(xref)
                    if not base_image:
                        continue

                    width = base_image["width"]
                    height = base_image["height"]

                    if width < min_width or height < min_height:
                        continue

                    image_bytes = base_image["image"]
                    ext = base_image["ext"]

                    rects = page.get_image_rects(xref)
                    bbox = None
                    if rects:
                        r = rects[0]
                        bbox = {
                            "x0": round(r.x0, 2),
                            "y0": round(r.y0, 2),
                            "x1": round(r.x1, 2),
                            "y1": round(r.y1, 2),
                        }

                    filename = f"page_{page_idx + 1}_fig_{xref}.{ext}"
                    filepath = os.path.join(output_dir, filename)

                    with open(filepath, "wb") as f:
                        f.write(image_bytes)

                    extracted_images.append({
                        "filename": filename,
                        "page": page_idx + 1,
                        "width": width,
                        "height": height,
                        "ext": ext,
                        "bbox": bbox,
                    })
                    processed_xrefs.add(xref)

                except Exception as e:
                    logger.warning(
                        "Failed to extract image xref %d on page %d: %s",
                        xref, page_idx + 1, e,
                    )

        return extracted_images

    # -------------------------------------------------------------------------
    # Table Extraction
    # -------------------------------------------------------------------------

    def extract_tables(self) -> List[Dict[str, Any]]:
        """
        Extract tables from the PDF using pdfplumber.
        Requires the optional ``pdfplumber`` dependency.

        Returns:
            A list of dicts, each containing:
            {
                "page": int,
                "table_index": int,
                "rows": List[List[Optional[str]]],  # 2D list of cell values
            }
        """
        try:
            import pdfplumber
        except ImportError:
            raise ImportError(
                "Table extraction requires pdfplumber. "
                "Install it with: pip install paper-extractor[tables]"
            )

        all_tables: List[Dict[str, Any]] = []

        with pdfplumber.open(self.pdf_path) as pdf:
            for page_idx, page in enumerate(pdf.pages):
                tables = page.extract_tables()
                for tbl_idx, table in enumerate(tables):
                    all_tables.append({
                        "page": page_idx + 1,
                        "table_index": tbl_idx,
                        "rows": table,
                    })

        return all_tables

    def tables_to_csv(self, output_dir: str) -> List[str]:
        """
        Extract tables and save each as a CSV file.

        Args:
            output_dir: Directory to save CSV files.

        Returns:
            List of file paths to the created CSV files.
        """
        import csv

        os.makedirs(output_dir, exist_ok=True)
        tables = self.extract_tables()
        csv_files: List[str] = []

        for tbl in tables:
            filename = f"page_{tbl['page']}_table_{tbl['table_index']}.csv"
            filepath = os.path.join(output_dir, filename)
            with open(filepath, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                for row in tbl["rows"]:
                    writer.writerow(row)
            csv_files.append(filepath)

        return csv_files

    # -------------------------------------------------------------------------
    # Markdown Export
    # -------------------------------------------------------------------------

    def to_markdown(self) -> str:
        """
        Generate a Markdown representation of the PDF text.
        Heuristically identifies potential headers based on font size and style.

        Returns:
            A string containing the Markdown text.
        """
        markdown_lines: List[str] = []

        for page_idx in range(self.page_count):
            page = self.doc[page_idx]
            markdown_lines.append(f"<!-- Page {page_idx + 1} -->\n")

            text_dict = page.get_text("dict")

            for block in text_dict.get("blocks", []):
                if block.get("type") == 0:
                    block_text: List[str] = []
                    is_header = False
                    header_level = 2

                    for line in block.get("lines", []):
                        line_text = ""
                        for span in line.get("spans", []):
                            text = span.get("text", "")
                            size = span.get("size", 10)
                            flags = span.get("flags", 0)
                            is_bold = bool(flags & 16)

                            if size > 14:
                                is_header = True
                                header_level = 1
                            elif size > 11 and is_bold:
                                is_header = True
                                header_level = 2
                            elif size > 10.5 and is_bold:
                                is_header = True
                                header_level = 3

                            line_text += text

                        if line_text.strip():
                            block_text.append(line_text.strip())

                    combined_text = " ".join(block_text).strip()
                    if combined_text:
                        if re.match(r'^(?:[0-9]+\.)+\s+[A-Z]', combined_text):
                            is_header = True
                            header_level = min(header_level, 3)

                        if is_header:
                            hashes = "#" * header_level
                            markdown_lines.append(f"\n{hashes} {combined_text}\n")
                        else:
                            markdown_lines.append(combined_text + "\n")

                elif block.get("type") == 1:
                    markdown_lines.append("\n![[Figure/Image Block]]\n")

            markdown_lines.append("\n")

        return "\n".join(markdown_lines)


# ---------------------------------------------------------------------------
# Batch Processing
# ---------------------------------------------------------------------------

def _process_single_pdf(args: tuple) -> Dict[str, Any]:
    """
    Worker function for batch processing. Processes a single PDF file.
    Designed to be called via ProcessPoolExecutor.
    """
    pdf_path, output_dir, fmt, extract_figs, min_w, min_h, ocr_mode = args
    import json

    base_name = os.path.splitext(os.path.basename(pdf_path))[0]
    pdf_output_dir = os.path.join(output_dir, base_name)
    os.makedirs(pdf_output_dir, exist_ok=True)

    result: Dict[str, Any] = {
        "file": pdf_path,
        "status": "success",
        "error": None,
        "words": 0,
        "figures": 0,
        "tables": 0,
        "pages": 0,
    }

    try:
        with PDFExtractor(pdf_path, ocr=ocr_mode) as extractor:
            result["pages"] = extractor.page_count

            # Text extraction
            text_file = os.path.join(pdf_output_dir, f"{base_name}.{fmt}")
            if fmt == "json":
                words = extractor.extract_words()
                blocks = extractor.extract_text_blocks()
                metadata = extractor.extract_metadata()
                result["words"] = len(words)
                json_data = {
                    "document": pdf_path,
                    "metadata": metadata,
                    "pages": extractor.page_count,
                    "word_count": len(words),
                    "words": words,
                    "blocks": blocks,
                }
                with open(text_file, "w", encoding="utf-8") as f:
                    json.dump(json_data, f, indent=2, ensure_ascii=False)
            elif fmt == "md":
                md = extractor.to_markdown()
                result["words"] = len(md.split())
                with open(text_file, "w", encoding="utf-8") as f:
                    f.write(md)
            else:
                blocks = extractor.extract_text_blocks()
                text = "\n\n".join(
                    b["text"] for b in blocks if b["block_type"] == 0
                )
                result["words"] = len(text.split())
                with open(text_file, "w", encoding="utf-8") as f:
                    f.write(text)

            # Figure extraction
            if extract_figs:
                figures_dir = os.path.join(pdf_output_dir, "figures")
                figures = extractor.extract_figures(
                    figures_dir, min_width=min_w, min_height=min_h
                )
                result["figures"] = len(figures)

    except Exception as e:
        result["status"] = "error"
        result["error"] = str(e)
        logger.error("Failed to process %s: %s", pdf_path, e)

    return result


def batch_extract(
    input_path: str,
    output_dir: str,
    fmt: str = "txt",
    extract_figures: bool = True,
    min_width: int = 50,
    min_height: int = 50,
    ocr: bool = False,
    max_workers: int = 4,
) -> List[Dict[str, Any]]:
    """
    Process multiple PDF files from a directory in parallel.

    Args:
        input_path: Path to a directory containing PDF files.
        output_dir: Directory to save all extracted outputs.
        fmt: Text format ('txt', 'json', 'md').
        extract_figures: Whether to extract figures.
        min_width: Minimum figure width.
        min_height: Minimum figure height.
        ocr: Enable OCR mode.
        max_workers: Number of parallel workers.

    Returns:
        A list of result dicts, one per PDF.
    """
    if not os.path.isdir(input_path):
        raise NotADirectoryError(f"Input path is not a directory: {input_path}")

    pdf_files = sorted(
        os.path.join(input_path, f)
        for f in os.listdir(input_path)
        if f.lower().endswith(".pdf")
    )

    if not pdf_files:
        logger.warning("No PDF files found in %s", input_path)
        return []

    os.makedirs(output_dir, exist_ok=True)

    tasks = [
        (pdf, output_dir, fmt, extract_figures, min_width, min_height, ocr)
        for pdf in pdf_files
    ]

    results: List[Dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(_process_single_pdf, t): t[0] for t in tasks}
        for future in as_completed(futures):
            results.append(future.result())

    return results
