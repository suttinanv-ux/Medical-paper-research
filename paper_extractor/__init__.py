"""
Paper Extractor: A tool to extract words (with layout coordinates), figures,
tables, and metadata from PDF files.
"""

from .core import PDFExtractor, batch_extract

__version__ = "0.2.0"
__all__ = ["PDFExtractor", "batch_extract"]
