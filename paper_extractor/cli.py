import os
import sys
import json
import argparse
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from paper_extractor import PDFExtractor, __version__

console = Console()

def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Paper Extractor: Extract text, words (with layout), and figures from PDF files."
    )
    parser.add_argument(
        "pdf_path",
        help="Path to the PDF file to process."
    )
    parser.add_argument(
        "-o", "--output-dir",
        default="extracted_output",
        help="Directory to save extracted text and figures (default: 'extracted_output')."
    )
    parser.add_argument(
        "-f", "--format",
        choices=["txt", "json", "md"],
        default="txt",
        help="Format of the extracted text (default: 'txt')."
    )
    parser.add_argument(
        "--no-figures",
        action="store_true",
        help="Skip figure/image extraction."
    )
    parser.add_argument(
        "--min-width",
        type=int,
        default=50,
        help="Minimum figure width in pixels to extract (default: 50)."
    )
    parser.add_argument(
        "--min-height",
        type=int,
        default=50,
        help="Minimum figure height in pixels to extract (default: 50)."
    )
    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"paper-extractor v{__version__}"
    )
    return parser.parse_args()

def main():
    args = parse_arguments()
    
    console.print(Panel.fit(
        f"[bold blue]Paper Extractor v{__version__}[/bold blue]\n"
        "[dim]An open source tool to extract text and figures from research papers[/dim]",
        border_style="blue"
    ))
    
    pdf_path = args.pdf_path
    output_dir = args.output_dir
    os.makedirs(output_dir, exist_ok=True)
    
    # Text output path
    base_name = os.path.splitext(os.path.basename(pdf_path))[0]
    txt_output_path = os.path.join(output_dir, f"{base_name}.{args.format}")
    figures_dir = os.path.join(output_dir, "figures")
    
    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            
            # Step 1: Open PDF
            task1 = progress.add_task(description=f"Opening [cyan]{pdf_path}[/cyan]...", total=None)
            extractor = PDFExtractor(pdf_path)
            total_pages = extractor.page_count
            progress.update(task1, completed=True, description=f"Opened PDF ([cyan]{total_pages}[/cyan] pages)")
            
            # Step 2: Extract text
            task2 = progress.add_task(description=f"Extracting text ({args.format} format)...", total=None)
            
            text_result = ""
            word_count = 0
            if args.format == "json":
                words = extractor.extract_words()
                word_count = len(words)
                blocks = extractor.extract_text_blocks()
                
                # Bundle everything in JSON
                json_data = {
                    "document": pdf_path,
                    "pages": extractor.page_count,
                    "word_count": word_count,
                    "words": words,
                    "blocks": blocks
                }
                
                with open(txt_output_path, "w", encoding="utf-8") as f:
                    json.dump(json_data, f, indent=2, ensure_ascii=False)
                    
            elif args.format == "md":
                text_result = extractor.to_markdown()
                word_count = len(text_result.split())
                with open(txt_output_path, "w", encoding="utf-8") as f:
                    f.write(text_result)
                    
            else:  # txt
                # Reconstruct plain text block-by-block for better layout structure
                blocks = extractor.extract_text_blocks()
                # Join blocks with newlines
                text_result = "\n\n".join([b["text"] for b in blocks if b["block_type"] == 0])
                word_count = len(text_result.split())
                with open(txt_output_path, "w", encoding="utf-8") as f:
                    f.write(text_result)
                    
            progress.update(task2, completed=True, description="Text extraction complete")
            
            # Step 3: Extract figures
            figures = []
            if not args.no_figures:
                task3 = progress.add_task(description="Extracting figures/images...", total=None)
                figures = extractor.extract_figures(
                    figures_dir,
                    min_width=args.min_width,
                    min_height=args.min_height
                )
                
                # If we output JSON, we can append figure metadata to the JSON file
                if args.format == "json":
                    with open(txt_output_path, "r", encoding="utf-8") as f:
                        json_data = json.load(f)
                    json_data["figures"] = figures
                    with open(txt_output_path, "w", encoding="utf-8") as f:
                        json.dump(json_data, f, indent=2, ensure_ascii=False)
                        
                progress.update(task3, completed=True, description=f"Extracted [cyan]{len(figures)}[/cyan] figures")
            
            extractor.close()
            
        # Display extraction summary table
        table = Table(title="Extraction Summary", show_header=True, header_style="bold green")
        table.add_column("Attribute", style="dim")
        table.add_column("Value")
        
        table.add_row("Pages Processed", str(total_pages))
        table.add_row("Words Detected", f"{word_count:,}")
        table.add_row("Text Format", args.format.upper())
        table.add_row("Text Output File", txt_output_path)
        
        if not args.no_figures:
            table.add_row("Figures Extracted", str(len(figures)))
            table.add_row("Figures Directory", figures_dir if len(figures) > 0 else "None (No figures found above threshold)")
        else:
            table.add_row("Figures Extracted", "Disabled (--no-figures)")
            
        console.print(table)
        console.print(f"\n[bold green]Success![/bold green] Results saved to [cyan]{output_dir}[/cyan]")
        
    except Exception as e:
        console.print(f"\n[bold red]Error:[/bold red] {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
