import os
import sys
import json
import argparse
from typing import List, Dict, Any

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, MofNCompleteColumn
from rich.table import Table

from paper_extractor import PDFExtractor, batch_extract, __version__

console = Console()


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="paper-extractor",
        description="Paper Extractor: Extract text, words (with layout), figures, tables, and metadata from PDF files.",
    )
    parser.add_argument(
        "pdf_path",
        help="Path to a PDF file or a directory of PDFs (for batch processing).",
    )
    parser.add_argument(
        "-o", "--output-dir",
        default="extracted_output",
        help="Directory to save extracted text and figures (default: 'extracted_output').",
    )
    parser.add_argument(
        "-f", "--format",
        choices=["txt", "json", "md"],
        default="txt",
        help="Format of the extracted text (default: 'txt').",
    )
    parser.add_argument(
        "--no-figures",
        action="store_true",
        help="Skip figure/image extraction.",
    )
    parser.add_argument(
        "--min-width",
        type=int,
        default=50,
        help="Minimum figure width in pixels to extract (default: 50).",
    )
    parser.add_argument(
        "--min-height",
        type=int,
        default=50,
        help="Minimum figure height in pixels to extract (default: 50).",
    )
    parser.add_argument(
        "--ocr",
        action="store_true",
        help="Enable OCR mode for scanned PDFs (requires pytesseract).",
    )
    parser.add_argument(
        "--tables",
        action="store_true",
        help="Extract tables and save as CSV (requires pdfplumber).",
    )
    parser.add_argument(
        "--metadata",
        action="store_true",
        help="Include PDF metadata in the output.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="Number of parallel workers for batch processing (default: 4).",
    )
    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"paper-extractor v{__version__}",
    )
    return parser.parse_args()


def _run_single(args: argparse.Namespace) -> None:
    """Process a single PDF file."""
    pdf_path = args.pdf_path
    output_dir = args.output_dir
    os.makedirs(output_dir, exist_ok=True)

    base_name = os.path.splitext(os.path.basename(pdf_path))[0]
    txt_output_path = os.path.join(output_dir, f"{base_name}.{args.format}")
    figures_dir = os.path.join(output_dir, "figures")
    tables_dir = os.path.join(output_dir, "tables")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:

        # Step 1: Open PDF
        task1 = progress.add_task(description=f"Opening [cyan]{pdf_path}[/cyan]...", total=None)
        extractor = PDFExtractor(pdf_path, ocr=args.ocr)
        total_pages = extractor.page_count
        progress.update(task1, completed=True, description=f"Opened PDF ([cyan]{total_pages}[/cyan] pages)")

        # Step 2: Metadata (optional)
        metadata = None
        if args.metadata:
            task_meta = progress.add_task(description="Extracting metadata...", total=None)
            metadata = extractor.extract_metadata()
            progress.update(task_meta, completed=True, description="Metadata extracted")

        # Step 3: Extract text
        task2 = progress.add_task(description=f"Extracting text ({args.format} format)...", total=None)

        word_count = 0
        if args.format == "json":
            words = extractor.extract_words()
            word_count = len(words)
            blocks = extractor.extract_text_blocks()

            json_data: Dict[str, Any] = {
                "document": pdf_path,
                "pages": total_pages,
                "word_count": word_count,
                "words": words,
                "blocks": blocks,
            }
            if metadata:
                json_data["metadata"] = metadata

            with open(txt_output_path, "w", encoding="utf-8") as f:
                json.dump(json_data, f, indent=2, ensure_ascii=False)

        elif args.format == "md":
            text_result = extractor.to_markdown()
            word_count = len(text_result.split())
            with open(txt_output_path, "w", encoding="utf-8") as f:
                f.write(text_result)

        else:  # txt
            blocks = extractor.extract_text_blocks()
            text_result = "\n\n".join(b["text"] for b in blocks if b["block_type"] == 0)
            word_count = len(text_result.split())
            with open(txt_output_path, "w", encoding="utf-8") as f:
                f.write(text_result)

        progress.update(task2, completed=True, description="Text extraction complete")

        # Step 4: Extract figures
        figures: List[Dict[str, Any]] = []
        if not args.no_figures:
            task3 = progress.add_task(description="Extracting figures/images...", total=None)
            figures = extractor.extract_figures(
                figures_dir,
                min_width=args.min_width,
                min_height=args.min_height,
            )

            if args.format == "json":
                with open(txt_output_path, "r", encoding="utf-8") as f:
                    json_data = json.load(f)
                json_data["figures"] = figures
                with open(txt_output_path, "w", encoding="utf-8") as f:
                    json.dump(json_data, f, indent=2, ensure_ascii=False)

            progress.update(task3, completed=True, description=f"Extracted [cyan]{len(figures)}[/cyan] figures")

        # Step 5: Extract tables (optional)
        table_count = 0
        csv_files: List[str] = []
        if args.tables:
            task4 = progress.add_task(description="Extracting tables...", total=None)
            try:
                csv_files = extractor.tables_to_csv(tables_dir)
                table_count = len(csv_files)

                if args.format == "json":
                    tables_data = extractor.extract_tables()
                    with open(txt_output_path, "r", encoding="utf-8") as f:
                        json_data = json.load(f)
                    json_data["tables"] = tables_data
                    with open(txt_output_path, "w", encoding="utf-8") as f:
                        json.dump(json_data, f, indent=2, ensure_ascii=False)

                progress.update(task4, completed=True, description=f"Extracted [cyan]{table_count}[/cyan] tables")
            except ImportError as e:
                progress.update(task4, completed=True, description=f"[yellow]Skipped tables: {e}[/yellow]")

        extractor.close()

    # Display extraction summary table
    table = Table(title="📄 Extraction Summary", show_header=True, header_style="bold green")
    table.add_column("Attribute", style="dim")
    table.add_column("Value")

    table.add_row("Pages Processed", str(total_pages))
    table.add_row("Words Detected", f"{word_count:,}")
    table.add_row("Text Format", args.format.upper())
    table.add_row("Text Output File", txt_output_path)

    if args.ocr:
        table.add_row("OCR Mode", "✅ Enabled")

    if not args.no_figures:
        table.add_row("Figures Extracted", str(len(figures)))
        table.add_row(
            "Figures Directory",
            figures_dir if figures else "None (no figures above threshold)",
        )
    else:
        table.add_row("Figures Extracted", "Disabled (--no-figures)")

    if args.tables:
        table.add_row("Tables Extracted", str(table_count))
        if csv_files:
            table.add_row("Tables Directory", tables_dir)

    if metadata:
        table.add_row("Title", metadata.get("title", "") or "N/A")
        table.add_row("Author", metadata.get("author", "") or "N/A")

    console.print(table)
    console.print(f"\n[bold green]✅ Success![/bold green] Results saved to [cyan]{output_dir}[/cyan]")


def _run_batch(args: argparse.Namespace) -> None:
    """Process a directory of PDF files in batch mode."""
    input_dir = args.pdf_path
    output_dir = args.output_dir

    pdf_files = sorted(
        f for f in os.listdir(input_dir) if f.lower().endswith(".pdf")
    )

    if not pdf_files:
        console.print(f"[yellow]No PDF files found in {input_dir}[/yellow]")
        return

    console.print(
        f"[bold]Batch mode:[/bold] Found [cyan]{len(pdf_files)}[/cyan] PDF files "
        f"using [cyan]{args.workers}[/cyan] workers\n"
    )

    results = batch_extract(
        input_path=input_dir,
        output_dir=output_dir,
        fmt=args.format,
        extract_figures=not args.no_figures,
        min_width=args.min_width,
        min_height=args.min_height,
        ocr=args.ocr,
        max_workers=args.workers,
    )

    # Summary table
    table = Table(title="📄 Batch Extraction Summary", show_header=True, header_style="bold green")
    table.add_column("File", style="cyan")
    table.add_column("Status")
    table.add_column("Pages", justify="right")
    table.add_column("Words", justify="right")
    table.add_column("Figures", justify="right")

    total_words = 0
    total_figures = 0
    total_pages = 0
    success_count = 0

    for r in sorted(results, key=lambda x: x["file"]):
        status = "[green]✅[/green]" if r["status"] == "success" else f"[red]❌ {r['error']}[/red]"
        table.add_row(
            os.path.basename(r["file"]),
            status,
            str(r["pages"]),
            f"{r['words']:,}",
            str(r["figures"]),
        )
        total_words += r["words"]
        total_figures += r["figures"]
        total_pages += r["pages"]
        if r["status"] == "success":
            success_count += 1

    console.print(table)
    console.print(
        f"\n[bold green]✅ Done![/bold green] "
        f"Processed [cyan]{success_count}/{len(results)}[/cyan] files "
        f"({total_pages:,} pages, {total_words:,} words, {total_figures:,} figures) "
        f"→ [cyan]{output_dir}[/cyan]"
    )


def main():
    args = parse_arguments()

    console.print(Panel.fit(
        f"[bold blue]Paper Extractor v{__version__}[/bold blue]\n"
        "[dim]An open source tool to extract text, figures, and tables from research papers[/dim]",
        border_style="blue",
    ))

    try:
        if os.path.isdir(args.pdf_path):
            _run_batch(args)
        else:
            _run_single(args)
    except Exception as e:
        console.print(f"\n[bold red]❌ Error:[/bold red] {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
