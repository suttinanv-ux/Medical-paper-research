import os
import json
import pytest
import fitz
from paper_extractor import PDFExtractor, batch_extract


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_pdf(tmp_path):
    """Create a simple test PDF with text and one embedded image."""
    pdf_path = os.path.join(tmp_path, "sample.pdf")
    doc = fitz.open()
    page = doc.new_page()

    # Insert heading text
    page.insert_text(fitz.Point(72, 72), "1. Introduction", fontsize=16)

    # Insert body text
    page.insert_text(
        fitz.Point(72, 100),
        "This is the introduction text for medical research.",
        fontsize=11,
    )

    # Insert a 60x60 test image
    irect = fitz.IRect(0, 0, 60, 60)
    pix = fitz.Pixmap(fitz.csRGB, irect, False)
    pix.clear_with(255)
    for x in range(15, 45):
        for y in range(15, 45):
            pix.set_pixel(x, y, (0, 0, 0))
    png_bytes = pix.tobytes("png")
    page.insert_image(fitz.Rect(100, 200, 160, 260), stream=png_bytes)

    # Set metadata
    doc.set_metadata({
        "title": "Test Medical Paper",
        "author": "Test Author",
        "subject": "Medical Research",
        "keywords": "test, pdf, extraction",
    })

    doc.save(pdf_path)
    doc.close()
    yield pdf_path


@pytest.fixture
def text_only_pdf(tmp_path):
    """Create a PDF with only text (no images)."""
    pdf_path = os.path.join(tmp_path, "text_only.pdf")
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(fitz.Point(72, 72), "Abstract", fontsize=14)
    page.insert_text(
        fitz.Point(72, 100),
        "This paper discusses the extraction of text from PDF documents.",
        fontsize=11,
    )
    page.insert_text(
        fitz.Point(72, 120),
        "The results show that the approach is effective and efficient.",
        fontsize=11,
    )
    doc.save(pdf_path)
    doc.close()
    yield pdf_path


@pytest.fixture
def multi_page_pdf(tmp_path):
    """Create a multi-page PDF for batch and pagination tests."""
    pdf_path = os.path.join(tmp_path, "multi_page.pdf")
    doc = fitz.open()
    for i in range(3):
        page = doc.new_page()
        page.insert_text(fitz.Point(72, 72), f"Page {i + 1} Heading", fontsize=14)
        page.insert_text(
            fitz.Point(72, 100),
            f"Content for page {i + 1} of the multi-page document.",
            fontsize=11,
        )
    doc.save(pdf_path)
    doc.close()
    yield pdf_path


@pytest.fixture
def batch_dir(tmp_path, sample_pdf, text_only_pdf):
    """Create a directory with multiple PDFs for batch testing."""
    import shutil
    batch_path = os.path.join(tmp_path, "batch_input")
    os.makedirs(batch_path, exist_ok=True)
    shutil.copy(sample_pdf, os.path.join(batch_path, "paper1.pdf"))
    shutil.copy(text_only_pdf, os.path.join(batch_path, "paper2.pdf"))
    yield batch_path


# ---------------------------------------------------------------------------
# Basic Tests
# ---------------------------------------------------------------------------

class TestPageCount:
    def test_single_page(self, sample_pdf):
        with PDFExtractor(sample_pdf) as extractor:
            assert extractor.page_count == 1

    def test_multi_page(self, multi_page_pdf):
        with PDFExtractor(multi_page_pdf) as extractor:
            assert extractor.page_count == 3


class TestExtractWords:
    def test_words_extracted(self, sample_pdf):
        with PDFExtractor(sample_pdf) as extractor:
            words = extractor.extract_words()
            assert len(words) > 0

    def test_word_content(self, sample_pdf):
        with PDFExtractor(sample_pdf) as extractor:
            words = extractor.extract_words()
            word_strings = [w["word"] for w in words]
            assert "Introduction" in word_strings
            assert "medical" in word_strings

    def test_word_structure(self, sample_pdf):
        with PDFExtractor(sample_pdf) as extractor:
            words = extractor.extract_words()
            for w in words:
                assert "x0" in w
                assert "y0" in w
                assert "x1" in w
                assert "y1" in w
                assert "page" in w
                assert w["page"] == 1


class TestExtractTextBlocks:
    def test_blocks_extracted(self, sample_pdf):
        with PDFExtractor(sample_pdf) as extractor:
            blocks = extractor.extract_text_blocks()
            assert len(blocks) > 0

    def test_block_content(self, sample_pdf):
        with PDFExtractor(sample_pdf) as extractor:
            blocks = extractor.extract_text_blocks()
            block_texts = [b["text"] for b in blocks if b["block_type"] == 0]
            assert any("Introduction" in t for t in block_texts)
            assert any("medical" in t for t in block_texts)


# ---------------------------------------------------------------------------
# Figure Extraction Tests
# ---------------------------------------------------------------------------

class TestExtractFigures:
    def test_figures_found(self, sample_pdf, tmp_path):
        output_dir = os.path.join(tmp_path, "figs")
        with PDFExtractor(sample_pdf) as extractor:
            figures = extractor.extract_figures(output_dir, min_width=50, min_height=50)
            assert len(figures) == 1

    def test_figure_metadata(self, sample_pdf, tmp_path):
        output_dir = os.path.join(tmp_path, "figs")
        with PDFExtractor(sample_pdf) as extractor:
            figures = extractor.extract_figures(output_dir, min_width=50, min_height=50)
            fig = figures[0]
            assert fig["width"] == 60
            assert fig["height"] == 60
            assert fig["ext"] == "png"
            assert os.path.exists(os.path.join(output_dir, fig["filename"]))

    def test_zero_image_pdf(self, text_only_pdf, tmp_path):
        """PDF with no images should return an empty list."""
        output_dir = os.path.join(tmp_path, "figs")
        with PDFExtractor(text_only_pdf) as extractor:
            figures = extractor.extract_figures(output_dir)
            assert len(figures) == 0

    def test_size_filter(self, sample_pdf, tmp_path):
        """Setting min_width/min_height above the image dimensions should filter it out."""
        output_dir = os.path.join(tmp_path, "figs")
        with PDFExtractor(sample_pdf) as extractor:
            figures = extractor.extract_figures(output_dir, min_width=100, min_height=100)
            assert len(figures) == 0


# ---------------------------------------------------------------------------
# Metadata Extraction Tests
# ---------------------------------------------------------------------------

class TestExtractMetadata:
    def test_metadata_fields(self, sample_pdf):
        with PDFExtractor(sample_pdf) as extractor:
            meta = extractor.extract_metadata()
            assert meta["title"] == "Test Medical Paper"
            assert meta["author"] == "Test Author"
            assert meta["subject"] == "Medical Research"
            assert meta["page_count"] == 1
            assert meta["file_size_bytes"] is not None
            assert meta["file_size_bytes"] > 0

    def test_empty_metadata(self, text_only_pdf):
        """PDFs without explicit metadata should still return a dict without errors."""
        with PDFExtractor(text_only_pdf) as extractor:
            meta = extractor.extract_metadata()
            assert isinstance(meta, dict)
            assert "title" in meta
            assert "page_count" in meta
            assert meta["page_count"] == 1


# ---------------------------------------------------------------------------
# Markdown Export Tests
# ---------------------------------------------------------------------------

class TestToMarkdown:
    def test_markdown_content(self, sample_pdf):
        with PDFExtractor(sample_pdf) as extractor:
            md = extractor.to_markdown()
            assert "Introduction" in md
            assert "medical" in md

    def test_markdown_heading(self, sample_pdf):
        with PDFExtractor(sample_pdf) as extractor:
            md = extractor.to_markdown()
            assert "# 1. Introduction" in md or "## 1. Introduction" in md


# ---------------------------------------------------------------------------
# Batch Processing Tests
# ---------------------------------------------------------------------------

class TestBatchExtract:
    def test_batch_processes_all_files(self, batch_dir, tmp_path):
        output_dir = os.path.join(tmp_path, "batch_output")
        results = batch_extract(
            input_path=batch_dir,
            output_dir=output_dir,
            fmt="txt",
            max_workers=2,
        )
        assert len(results) == 2
        for r in results:
            assert r["status"] == "success"
            assert r["words"] > 0
            assert r["pages"] > 0

    def test_batch_creates_output_dirs(self, batch_dir, tmp_path):
        output_dir = os.path.join(tmp_path, "batch_output")
        batch_extract(
            input_path=batch_dir,
            output_dir=output_dir,
            fmt="txt",
            max_workers=2,
        )
        assert os.path.isdir(os.path.join(output_dir, "paper1"))
        assert os.path.isdir(os.path.join(output_dir, "paper2"))

    def test_batch_empty_dir(self, tmp_path):
        empty_dir = os.path.join(tmp_path, "empty")
        os.makedirs(empty_dir)
        results = batch_extract(input_path=empty_dir, output_dir=tmp_path)
        assert results == []

    def test_batch_not_a_directory(self, sample_pdf, tmp_path):
        with pytest.raises(NotADirectoryError):
            batch_extract(input_path=sample_pdf, output_dir=tmp_path)


# ---------------------------------------------------------------------------
# Error Handling Tests
# ---------------------------------------------------------------------------

class TestErrorHandling:
    def test_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            PDFExtractor("/nonexistent/path/file.pdf")

    def test_context_manager_closes(self, sample_pdf):
        with PDFExtractor(sample_pdf) as extractor:
            assert extractor.page_count == 1
        assert extractor.doc is None

    def test_ocr_requires_pytesseract(self, sample_pdf):
        """OCR mode should raise ImportError if pytesseract is not installed."""
        # This test may pass or raise depending on whether pytesseract is installed.
        # We just verify it doesn't crash unexpectedly.
        try:
            ext = PDFExtractor(sample_pdf, ocr=True)
            ext.close()
        except ImportError as e:
            assert "pytesseract" in str(e)

    def test_tables_require_pdfplumber(self, sample_pdf):
        """Table extraction should raise ImportError if pdfplumber is missing."""
        try:
            with PDFExtractor(sample_pdf) as extractor:
                extractor.extract_tables()
        except ImportError as e:
            assert "pdfplumber" in str(e)
