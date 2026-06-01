import os
import pytest
import fitz
from paper_extractor import PDFExtractor

@pytest.fixture
def sample_pdf(tmp_path):
    pdf_path = os.path.join(tmp_path, "sample.pdf")
    doc = fitz.open()
    page = doc.new_page()
    
    # 1. Insert a heading
    page.insert_text(fitz.Point(72, 72), "1. Introduction", fontsize=16)
    
    # 2. Insert some body text
    page.insert_text(fitz.Point(72, 100), "This is the introduction text for medical research.", fontsize=11)
    
    # 3. Create a 60x60 test image using fitz.Pixmap
    # Syntax: Pixmap(colorspace, irect, alpha)
    irect = fitz.IRect(0, 0, 60, 60)
    pix = fitz.Pixmap(fitz.csRGB, irect, False)
    # Clear to white (255)
    pix.clear_with(255)
    # Draw a 30x30 black square in the middle
    for x in range(15, 45):
        for y in range(15, 45):
            pix.set_pixel(x, y, (0, 0, 0))
            
    png_bytes = pix.tobytes("png")
    
    # Insert image into page at rect
    img_rect = fitz.Rect(100, 200, 160, 260)
    page.insert_image(img_rect, stream=png_bytes)
    
    doc.save(pdf_path)
    doc.close()
    yield pdf_path

def test_page_count(sample_pdf):
    with PDFExtractor(sample_pdf) as extractor:
        assert extractor.page_count == 1

def test_extract_words(sample_pdf):
    with PDFExtractor(sample_pdf) as extractor:
        words = extractor.extract_words()
        assert len(words) > 0
        
        # Verify word strings exist
        word_strings = [w["word"] for w in words]
        assert "Introduction" in word_strings
        assert "medical" in word_strings
        
        # Verify structure
        for w in words:
            assert "x0" in w
            assert "y0" in w
            assert "x1" in w
            assert "y1" in w
            assert "page" in w
            assert w["page"] == 1

def test_extract_text_blocks(sample_pdf):
    with PDFExtractor(sample_pdf) as extractor:
        blocks = extractor.extract_text_blocks()
        assert len(blocks) > 0
        
        block_texts = [b["text"] for b in blocks if b["block_type"] == 0]
        # PyMuPDF block extraction might group them or keep separate
        assert any("Introduction" in t for t in block_texts)
        assert any("medical" in t for t in block_texts)

def test_extract_figures(sample_pdf, tmp_path):
    output_dir = os.path.join(tmp_path, "extracted_figures")
    with PDFExtractor(sample_pdf) as extractor:
        figures = extractor.extract_figures(output_dir, min_width=50, min_height=50)
        
        # Should find at least the 60x60 image
        assert len(figures) == 1
        fig = figures[0]
        assert fig["width"] == 60
        assert fig["height"] == 60
        assert fig["ext"] == "png"
        assert os.path.exists(os.path.join(output_dir, fig["filename"]))

def test_to_markdown(sample_pdf):
    with PDFExtractor(sample_pdf) as extractor:
        md = extractor.to_markdown()
        assert "Introduction" in md
        assert "medical" in md
        # The title should be formatted as a heading due to size
        assert "# 1. Introduction" in md or "## 1. Introduction" in md
