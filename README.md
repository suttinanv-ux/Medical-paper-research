# Paper Extractor 📄🔍

An open-source Python library and Command-Line Interface (CLI) tool to extract structured text (words with page/layout coordinates) and figures (images) from PDF files. It is designed to be lightweight, extremely fast, and highly useful for parsing academic journals, research articles, and medical papers.

---

## Features

- ⚡ **High Performance:** Powered by `PyMuPDF` (`fitz`), delivering extremely fast extraction compared to pure-Python PDF libraries.
- 📐 **Coordinate-Aware Text Extraction:** Extracts every word along with its precise bounding box (`x0, y0, x1, y1`), page number, line number, block number, and word index.
- 🖼️ **Figure & Image Extraction:** Saves embedded figures to a dedicated directory and tracks their layout coordinates and page context.
- 🧹 **Smart Filtering:** Automatically ignores small graphical artifacts (e.g., bullet points, logos, or inline mathematical symbols) based on pixel dimensions.
- 📂 **Multi-Format Exports:**
  - **Plain Text (`.txt`):** Reconstructs text block-by-block, maintaining layout order.
  - **Markdown (`.md`):** Heuristically detects header levels based on font size and formatting.
  - **JSON (`.json`):** Outputs a highly structured dataset containing complete layout details of text blocks, individual words, and extracted figures.
- 🎨 **Gorgeous CLI Interface:** Built with `rich` for beautiful terminal progress tracking, tables, and logging.

---

## Installation

### Prerequisites
- Python 3.8 or higher

### Installing from Source
Clone the repository and install it in editable mode:

```bash
git clone https://github.com/suttinanv-ux/Medical-paper-research.git
cd Medical-paper-research
pip install -e .
```

For development dependencies (like `pytest`):

```bash
pip install -e ".[dev]"
```

---

## Command Line Interface (CLI)

Once installed, the CLI tool can be executed using the `paper-extractor` command or `python -m paper_extractor.cli`.

### Basic Usage
Extract text (as `.txt`) and figures from a PDF:
```bash
paper-extractor pathway/to/paper.pdf
```
By default, this creates a directory named `extracted_output` containing:
- `paper.txt` (the plain text)
- `figures/` (extracted images, e.g., `page_1_fig_12.png`)

### Advanced CLI Options

| Argument / Flag | Short Flag | Description | Default |
| :--- | :--- | :--- | :--- |
| `pdf_path` | | **[Required]** Path to the PDF file to process | |
| `--output-dir` | `-o` | Directory to save all outputs | `extracted_output` |
| `--format` | `-f` | Extracted text format: `txt`, `json`, `md` | `txt` |
| `--no-figures` | | Skip figure/image extraction | `False` |
| `--min-width` | | Minimum figure width in pixels to extract | `50` |
| `--min-height` | | Minimum figure height in pixels to extract | `50` |

#### Examples
Export structured layout JSON and set the minimum image dimensions to 100x100 pixels:
```bash
paper-extractor paper.pdf -o my_paper_data -f json --min-width 100 --min-height 100
```

Export layout-reconstructed Markdown:
```bash
paper-extractor paper.pdf -o markdown_output -f md
```

---

## Python API Usage

You can easily integrate the extractor into your custom Python workflows or RAG pipeline:

```python
from paper_extractor import PDFExtractor

pdf_path = "sample.pdf"

# Initialize with context manager (safely releases resources)
with PDFExtractor(pdf_path) as extractor:
    print(f"Total Pages: {extractor.page_count}")
    
    # 1. Extract words with precise bounding boxes
    words = extractor.extract_words()
    for w in words[:5]:
        print(f"Word: '{w['word']}' on Page {w['page']} at [{w['x0']}, {w['y0']}, {w['x1']}, {w['y1']}]")
        
    # 2. Extract and filter images
    figures = extractor.extract_figures(
        output_dir="my_images",
        min_width=100,
        min_height=100
    )
    for fig in figures:
        print(f"Extracted image: {fig['filename']} (Size: {fig['width']}x{fig['height']})")
        
    # 3. Export to Markdown
    md_content = extractor.to_markdown()
```

---

## Testing

To run the automated test suite, execute:

```bash
python -m pytest
```

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
