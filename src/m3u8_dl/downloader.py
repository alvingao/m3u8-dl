"""Core download logic with concurrency support."""

import asyncio
from pathlib import Path
from typing import Optional, Set, Callable
import httpx
from rich.progress import (
    Progress,
    SpinnerColumn,
    TextColumn,
    BarColumn,
    TaskProgressColumn,
    TimeRemainingColumn,
    TransferSpeedColumn,
    DownloadColumn,
)
from rich.console import Console

from .parser import M3U8Parser, PlaylistType
from .utils import (
    resolve_url,
    url_to_local_path,
    get_base_url,
    ensure_directory,
    normalize_url,
)


class M3U8Downloader:
    """
    Main downloader class for HLS (m3u8) playlists and segments.

    This class handles downloading master playlists, sub-playlists, and media segments
    with concurrent downloads and progress tracking.
    """

    def __init__(
        self,
        output_dir: str = ".",
        max_concurrent: int = 10,
        verbose: bool = False,
        max_retries: int = 3,
        progress_callback: Optional[Callable[[str, int, int], None]] = None,
    ):
        """
        Initialize the M3U8 downloader.

        Args:
            output_dir: Directory to save downloaded files
            max_concurrent: Maximum number of concurrent downloads
            verbose: Enable verbose logging
            max_retries: Maximum number of retries for failed downloads
            progress_callback: Optional callback for progress updates (url, current, total)
        """
        self.output_dir = Path(output_dir)
        self.max_concurrent = max_concurrent
        self.verbose = verbose
        self.max_retries = max_retries
        self.progress_callback = progress_callback

        self.parser = M3U8Parser()
        self.downloaded_urls: Set[str] = set()
        self.console = Console()

    async def download(self, url: str) -> None:
        """
        Download an M3U8 playlist and all its content.

        Args:
            url: The URL of the master or sub-playlist
        """
        url = normalize_url(url)

        if self.verbose:
            self.console.print(f"[cyan]Starting download from:[/cyan] {url}")

        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            await self._download_playlist(client, url)

        if self.verbose:
            self.console.print(f"[green]✓ Download complete![/green]")
            self.console.print(f"[cyan]Total files downloaded:[/cyan] {len(self.downloaded_urls)}")

    async def _download_playlist(self, client: httpx.AsyncClient, url: str) -> None:
        """
        Download and parse a playlist, then download its content.

        Args:
            client: The httpx async client
            url: The playlist URL
        """
        # Skip if already downloaded
        if url in self.downloaded_urls:
            if self.verbose:
                self.console.print(f"[yellow]Skipping already downloaded:[/yellow] {url}")
            return

        # Download the playlist file
        content = await self._download_with_retry(client, url)
        if content is None:
            self.console.print(f"[red]✗ Failed to download playlist:[/red] {url}")
            return

        # Save the playlist file
        local_path = url_to_local_path(url, self.output_dir)
        ensure_directory(local_path)
        local_path.write_text(content, encoding='utf-8')
        self.downloaded_urls.add(url)

        if self.verbose:
            self.console.print(f"[green]✓ Downloaded playlist:[/green] {local_path}")

        # Parse the playlist
        try:
            playlist = self.parser.parse(content)
        except ValueError as e:
            self.console.print(f"[red]✗ Failed to parse playlist:[/red] {url} - {e}")
            return

        # Get base URL for resolving relative URLs
        base_url = get_base_url(url)

        if playlist.playlist_type == PlaylistType.MASTER:
            # Download all sub-playlists
            if self.verbose:
                self.console.print(f"[cyan]Found {len(playlist.streams)} stream variants[/cyan]")

            for stream in playlist.streams:
                stream_url = resolve_url(base_url, stream.uri)
                await self._download_playlist(client, stream_url)
        else:
            # Download all segments concurrently
            if self.verbose:
                self.console.print(f"[cyan]Found {len(playlist.segments)} segments[/cyan]")

            await self._download_segments(client, base_url, playlist.segments)

    async def _download_segments(
        self,
        client: httpx.AsyncClient,
        base_url: str,
        segments: list
    ) -> None:
        """
        Download media segments concurrently with progress tracking.

        Args:
            client: The httpx async client
            base_url: Base URL for resolving relative segment URLs
            segments: List of M3U8Segment objects
        """
        # Prepare segment URLs
        segment_urls = []
        for segment in segments:
            segment_url = resolve_url(base_url, segment.uri)
            segment_url = normalize_url(segment_url)
            if segment_url not in self.downloaded_urls:
                segment_urls.append(segment_url)

        if not segment_urls:
            if self.verbose:
                self.console.print("[yellow]All segments already downloaded[/yellow]")
            return

        # Create semaphore for concurrency control
        semaphore = asyncio.Semaphore(self.max_concurrent)

        # Download segments with progress bar
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            DownloadColumn(),
            TransferSpeedColumn(),
            TimeRemainingColumn(),
            console=self.console,
        ) as progress:
            task = progress.add_task(
                "[cyan]Downloading segments...",
                total=len(segment_urls)
            )

            async def download_with_progress(url: str) -> None:
                async with semaphore:
                    success = await self._download_segment(client, url, progress, task)
                    if success:
                        progress.advance(task)
                        if self.progress_callback:
                            current = len(self.downloaded_urls)
                            total = len(segment_urls)
                            self.progress_callback(url, current, total)

            # Download all segments concurrently
            tasks = [download_with_progress(url) for url in segment_urls]
            await asyncio.gather(*tasks)

    async def _download_segment(
        self,
        client: httpx.AsyncClient,
        url: str,
        progress: Optional[Progress] = None,
        task_id: Optional[int] = None
    ) -> bool:
        """
        Download a single segment file.

        Args:
            client: The httpx async client
            url: The segment URL
            progress: Optional Rich progress instance
            task_id: Optional task ID for progress tracking

        Returns:
            True if download was successful, False otherwise
        """
        # Skip if already downloaded
        if url in self.downloaded_urls:
            return True

        # Download the segment
        data = await self._download_with_retry(client, url, is_binary=True)
        if data is None:
            if self.verbose:
                self.console.print(f"[red]✗ Failed to download segment:[/red] {url}")
            return False

        # Save the segment file
        local_path = url_to_local_path(url, self.output_dir)
        ensure_directory(local_path)
        local_path.write_bytes(data)
        self.downloaded_urls.add(url)

        # Update progress if provided
        if progress and task_id is not None:
            progress.update(task_id, advance=0)  # Just refresh display

        return True

    async def _download_with_retry(
        self,
        client: httpx.AsyncClient,
        url: str,
        is_binary: bool = False
    ) -> Optional[str | bytes]:
        """
        Download content with retry logic.

        Args:
            client: The httpx async client
            url: The URL to download
            is_binary: Whether to return binary content (for segments)

        Returns:
            The downloaded content (text or bytes), or None if failed
        """
        last_error = None

        for attempt in range(self.max_retries):
            try:
                response = await client.get(url)
                response.raise_for_status()

                if is_binary:
                    return response.content
                else:
                    return response.text

            except httpx.HTTPError as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    if self.verbose:
                        self.console.print(
                            f"[yellow]Retry {attempt + 1}/{self.max_retries} "
                            f"for {url} (waiting {wait_time}s)[/yellow]"
                        )
                    await asyncio.sleep(wait_time)
                continue

        if self.verbose and last_error:
            self.console.print(f"[red]Failed after {self.max_retries} attempts:[/red] {last_error}")

        return None

    def get_stats(self) -> dict:
        """
        Get download statistics.

        Returns:
            Dictionary with download statistics
        """
        return {
            'total_downloads': len(self.downloaded_urls),
            'output_dir': str(self.output_dir),
        }

