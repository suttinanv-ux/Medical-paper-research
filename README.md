# Paper Extractor 📄🔍

[![CI](https://github.com/suttinanv-ux/Medical-paper-research/actions/workflows/ci.yml/badge.svg)](https://github.com/suttinanv-ux/Medical-paper-research/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.9%20|%203.10%20|%203.11%20|%203.12%20|%203.13-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)

An open-source Python library and CLI tool to extract **structured text** (words with page/layout coordinates), **figures**, **tables**, and **metadata** from PDF files. Designed for parsing academic journals, research articles, and medical papers.

---

## ✨ Features

| Feature | Description |
| :--- | :--- |
| ⚡ **High Performance** | Powered by `PyMuPDF` (`fitz`) for blazing-fast extraction |
| 📐 **Coordinate-Aware Text** | Every word includes `x0, y0, x1, y1` bounding box, page, line, and block numbers |
| 🖼️ **Figure Extraction** | Saves embedded images with layout metadata and smart size filtering |
| 📊 **Table Extraction** | Extracts tables to CSV/JSON using `pdfplumber` *(optional)* |
| 🔍 **OCR Support** | Handles scanned PDFs via `pytesseract` *(optional)* |
| 📋 **Metadata Extraction** | Title, author, subject, keywords, dates, and file size |
| 🚀 **Batch Processing** | Process entire directories of PDFs in parallel |
| 📂 **Multi-Format Export** | Plain text, Markdown (with header detection), or structured JSON |
| 🎨 **Beautiful CLI** | Progress spinners, summary tables, and color output via `rich` |

---

## 📦 Installation

### Prerequisites
- Python 3.9 or higher

### Basic Install
```bash
git clone https://github.com/suttinanv-ux/Medical-paper-research.git
cd Medical-paper-research
pip install -e .
```

### With Optional Features
```bash
# OCR support (for scanned PDFs)
pip install -e ".[ocr]"

# Table extraction
pip install -e ".[tables]"

# Everything
pip install -e ".[all]"

# Development (includes pytest)
pip install -e ".[dev]"
```

---

## 🖥️ Command Line Interface

### Basic Usage
```bash
# Extract text and figures from a single PDF
paper-extractor paper.pdf

# Or run as a module
python -m paper_extractor.cli paper.pdf
```

### Output Formats
```bash
# Plain text (default)
paper-extractor paper.pdf -f txt

# Structured JSON with word coordinates
paper-extractor paper.pdf -f json

# Markdown with header detection
paper-extractor paper.pdf -f md
```

### Advanced Options
```bash
# Extract with metadata and tables
paper-extractor paper.pdf --metadata --tables

# OCR mode for scanned documents
paper-extractor scanned_paper.pdf --ocr

# Custom output directory and image filters
paper-extractor paper.pdf -o my_output --min-width 100 --min-height 100

# Skip figure extraction
paper-extractor paper.pdf --no-figures
```

### Batch Processing
```bash
# Process all PDFs in a directory
paper-extractor ./papers/ -o ./results/

# With parallel workers
paper-extractor ./papers/ -o ./results/ --workers 8 -f json
```

### CLI Reference

| Flag | Description | Default |
| :--- | :--- | :--- |
| `pdf_path` | Path to a PDF file **or directory** | *(required)* |
| `-o`, `--output-dir` | Output directory | `extracted_output` |
| `-f`, `--format` | Text format: `txt`, `json`, `md` | `txt` |
| `--no-figures` | Skip figure extraction | `False` |
| `--min-width` | Min figure width (px) | `50` |
| `--min-height` | Min figure height (px) | `50` |
| `--ocr` | Enable OCR for scanned PDFs | `False` |
| `--tables` | Extract tables to CSV | `False` |
| `--metadata` | Include PDF metadata | `False` |
| `--workers` | Parallel workers (batch mode) | `4` |

---

## 🐍 Python API

```python
from paper_extractor import PDFExtractor

with PDFExtractor("paper.pdf") as extractor:
    # Get PDF metadata
    meta = extractor.extract_metadata()
    print(f"Title: {meta['title']}, Author: {meta['author']}")

    # Extract words with bounding boxes
    words = extractor.extract_words()
    for w in words[:5]:
        print(f"'{w['word']}' at [{w['x0']}, {w['y0']}, {w['x1']}, {w['y1']}]")

    # Extract and save figures
    figures = extractor.extract_figures("output/figures", min_width=100)
    print(f"Found {len(figures)} figures")

    # Export to Markdown
    markdown = extractor.to_markdown()

    # Extract tables (requires pdfplumber)
    tables = extractor.extract_tables()
    csv_files = extractor.tables_to_csv("output/tables")
```

### Batch Processing API
```python
from paper_extractor import batch_extract

results = batch_extract(
    input_path="./papers/",
    output_dir="./results/",
    fmt="json",
    extract_figures=True,
    ocr=False,
    max_workers=4,
)

for r in results:
    print(f"{r['file']}: {r['status']} ({r['words']} words, {r['figures']} figures)")
```

---

## 📄 Example Output

### JSON Output Structure
```json
{
  "document": "paper.pdf",
  "metadata": {
    "title": "A Study on Medical Research",
    "author": "Dr. Smith",
    "page_count": 12,
    "file_size_bytes": 2458923
  },
  "pages": 12,
  "word_count": 5847,
  "words": [
    {
      "word": "Introduction",
      "page": 1,
      "x0": 72.0, "y0": 85.2, "x1": 145.8, "y1": 99.6,
      "block_no": 0, "line_no": 0, "word_no": 0
    }
  ],
  "figures": [
    {
      "filename": "page_3_fig_42.png",
      "page": 3,
      "width": 640, "height": 480,
      "ext": "png",
      "bbox": {"x0": 72.0, "y0": 200.0, "x1": 540.0, "y1": 560.0}
    }
  ]
}
```

---

## 🧪 Testing

```bash
# Run all tests
python -m pytest

# Verbose output
python -m pytest -v
```

---

## 🤝 Contributing

We welcome contributions! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## 📝 Changelog

See [CHANGELOG.md](CHANGELOG.md) for release history.

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
