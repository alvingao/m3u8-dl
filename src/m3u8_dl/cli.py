"""Command-line interface for m3u8-dl."""

import asyncio
import sys
from pathlib import Path
import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .downloader import M3U8Downloader


@click.command()
@click.argument('url', required=True)
@click.option(
    '--output-dir', '-o',
    default='.',
    help='Output directory for downloaded files (default: current directory)',
    type=click.Path(file_okay=False, dir_okay=True, writable=True, path_type=Path)
)
@click.option(
    '--max-concurrent', '-c',
    default=10,
    help='Maximum number of concurrent downloads (default: 10)',
    type=click.IntRange(1, 100)
)
@click.option(
    '--verbose', '-v',
    is_flag=True,
    help='Enable verbose output'
)
@click.option(
    '--max-retries',
    default=3,
    help='Maximum number of retries for failed downloads (default: 3)',
    type=click.IntRange(1, 10)
)
@click.version_option(version='0.1.0', prog_name='m3u8-dl')
def main(
    url: str,
    output_dir: Path,
    max_concurrent: int,
    verbose: bool,
    max_retries: int
) -> None:
    """
    Download HLS (m3u8) playlists and segments from a remote server.

    This tool downloads master/sub playlists and their segments, preserving
    the remote URL structure in the local filesystem.

    Examples:

        m3u8-dl https://example.com/playlist.m3u8

        m3u8-dl https://example.com/playlist.m3u8 -o ./downloads

        m3u8-dl https://example.com/playlist.m3u8 -c 20 -v
    """
    console = Console()

    # Display banner
    if not verbose:
        console.print(Panel.fit(
            "[bold cyan]M3U8 Downloader[/bold cyan]\n"
            "[dim]HLS playlist and segment downloader[/dim]",
            border_style="cyan"
        ))

    # Display configuration
    if verbose:
        config_table = Table(title="Configuration", show_header=False)
        config_table.add_column("Setting", style="cyan")
        config_table.add_column("Value", style="green")
        config_table.add_row("URL", url)
        config_table.add_row("Output Directory", str(output_dir.absolute()))
        config_table.add_row("Max Concurrent", str(max_concurrent))
        config_table.add_row("Max Retries", str(max_retries))
        config_table.add_row("Verbose", "Yes" if verbose else "No")
        console.print(config_table)
        console.print()

    # Create output directory if it doesn't exist
    output_dir.mkdir(parents=True, exist_ok=True)

    # Create downloader instance
    downloader = M3U8Downloader(
        output_dir=str(output_dir),
        max_concurrent=max_concurrent,
        verbose=verbose,
        max_retries=max_retries
    )

    # Run the download
    try:
        asyncio.run(downloader.download(url))
    except KeyboardInterrupt:
        console.print("\n[yellow]Download interrupted by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[red]Error:[/red] {e}")
        if verbose:
            import traceback
            console.print(traceback.format_exc())
        sys.exit(1)

    # Display summary
    stats = downloader.get_stats()

    summary_table = Table(title="Download Summary", show_header=False)
    summary_table.add_column("Metric", style="cyan")
    summary_table.add_column("Value", style="green")
    summary_table.add_row("Total Files Downloaded", str(stats['total_downloads']))
    summary_table.add_row("Output Directory", stats['output_dir'])
    console.print()
    console.print(summary_table)

    console.print("\n[bold green]✓ Download completed successfully![/bold green]")


if __name__ == '__main__':
    main()

