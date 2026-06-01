import os
import fitz  # PyMuPDF
from typing import List, Dict, Any, Tuple, Optional

class PDFExtractor:
    """
    A class to extract structured text/words and figures from a PDF document.
    Supports context manager protocol.
    """
    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        try:
            self.doc = fitz.open(pdf_path)
        except Exception as e:
            raise ValueError(f"Failed to open PDF file {pdf_path}: {e}")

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

    def extract_words(self) -> List[Dict[str, Any]]:
        """
        Extract all words from the PDF with their layout coordinates.
        
        Returns:
            A list of dicts, each representing a word:
            {
                "word": str,
                "page": int,
                "x0": float,
                "y0": float,
                "x1": float,
                "y1": float,
                "block_no": int,
                "line_no": int,
                "word_no": int
            }
        """
        all_words = []
        for page_idx in range(self.page_count):
            page = self.doc[page_idx]
            # page.get_text("words") returns list of tuples:
            # (x0, y0, x1, y1, "word", block_no, line_no, word_no)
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
                    "word_no": w[7]
                })
        return all_words

    def extract_text_blocks(self) -> List[Dict[str, Any]]:
        """
        Extract text blocks from the PDF.
        This provides a higher-level structure than word-by-word extraction.
        
        Returns:
            A list of dicts, each representing a block of text:
            {
                "text": str,
                "page": int,
                "x0": float,
                "y0": float,
                "x1": float,
                "y1": float,
                "block_no": int,
                "block_type": int  # 0 for text, 1 for image
            }
        """
        all_blocks = []
        for page_idx in range(self.page_count):
            page = self.doc[page_idx]
            # page.get_text("blocks") returns list of tuples:
            # (x0, y0, x1, y1, "text", block_no, block_type)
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
                    "block_type": b[6]
                })
        return all_blocks

    def extract_figures(
        self, 
        output_dir: str, 
        min_width: int = 50, 
        min_height: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Extract embedded images (figures) from the PDF and save them to output_dir.
        Filters out small images (like icons or mathematical symbols) using min_width and min_height.
        
        Args:
            output_dir: The directory where extracted images will be saved.
            min_width: Minimum width in pixels to extract.
            min_height: Minimum height in pixels to extract.
            
        Returns:
            A list of dictionaries with metadata for each extracted image:
            {
                "filename": str,
                "page": int,
                "width": int,
                "height": int,
                "ext": str,
                "bbox": Optional[Dict[str, float]]  # Bounding box of image on page if available
            }
        """
        if not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)
            
        extracted_images = []
        # Keep track of extracted image xrefs to avoid extracting duplicates
        processed_xrefs = set()
        
        for page_idx in range(self.page_count):
            page = self.doc[page_idx]
            image_list = page.get_images(full=True)
            
            for img_idx, img_info in enumerate(image_list):
                xref = img_info[0]
                
                # Skip if already processed
                if xref in processed_xrefs:
                    continue
                
                # Skip if inline image (xref == 0)
                if xref == 0:
                    continue
                    
                try:
                    base_image = self.doc.extract_image(xref)
                    if not base_image:
                        continue
                        
                    width = base_image["width"]
                    height = base_image["height"]
                    
                    # Filter out small images (logos, bullets, math symbols)
                    if width < min_width or height < min_height:
                        continue
                        
                    image_bytes = base_image["image"]
                    ext = base_image["ext"]
                    
                    # Try to locate the image bounding box on the page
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
                    
                    # Form filename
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
                        "bbox": bbox
                    })
                    processed_xrefs.add(xref)
                    
                except Exception as e:
                    # In production scripts we can log warning but continue
                    print(f"Warning: Failed to extract image xref {xref} on page {page_idx + 1}: {e}")
                    
        return extracted_images

    def to_markdown(self) -> str:
        """
        Generate a basic Markdown representation of the PDF text.
        Heuristically identifies potential headers based on size, block structure, and typography.
        
        Returns:
            A string containing the Markdown text.
        """
        markdown_lines = []
        
        for page_idx in range(self.page_count):
            page = self.doc[page_idx]
            # Add page marker comment
            markdown_lines.append(f"<!-- Page {page_idx + 1} -->\n")
            
            # Using get_text("dict") to inspect text size/font characteristics
            text_dict = page.get_text("dict")
            
            # We will iterate through blocks -> lines -> spans
            for block in text_dict.get("blocks", []):
                # block type 0 is text
                if block.get("type") == 0:
                    block_text = []
                    is_header = False
                    header_level = 2
                    
                    # Look at lines in block to see if it is a heading
                    for line in block.get("lines", []):
                        line_text = ""
                        for span in line.get("spans", []):
                            text = span.get("text", "")
                            size = span.get("size", 10)
                            flags = span.get("flags", 0)
                            
                            # Bold is bit 4 of flags (flags & 16)
                            is_bold = bool(flags & 16)
                            
                            # Simple heuristic for headers based on font size and bold flag
                            # Most standard body text is ~9-11pt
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
                        # Check patterns (e.g. numbered section headings like "1. Introduction")
                        import re
                        if re.match(r'^(?:[0-9]+\.)+\s+[A-Z]', combined_text):
                            is_header = True
                            header_level = min(header_level, 3)
                        
                        if is_header:
                            hashes = "#" * header_level
                            markdown_lines.append(f"\n{hashes} {combined_text}\n")
                        else:
                            markdown_lines.append(combined_text + "\n")
                            
                elif block.get("type") == 1:
                    # Block is image
                    markdown_lines.append(f"\n![[Figure/Image Block]]\n")
            
            markdown_lines.append("\n") # page separator
            
        return "\n".join(markdown_lines)
