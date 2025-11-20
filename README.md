# M3U8 Downloader

A Python tool for downloading HLS (m3u8) playlists and segments from remote servers. This tool supports both command-line usage and programmatic usage as a Python library.

## Features

- **Recursive Downloads**: Automatically downloads master playlists, sub-playlists, and all media segments
- **Concurrent Downloads**: Fast parallel downloading of segments with configurable concurrency
- **Progress Tracking**: Beautiful progress bars and status updates using Rich
- **Structure Preservation**: Maintains the remote URL structure in the local filesystem
- **Original Content**: Preserves original playlist content without URL rewriting
- **Retry Logic**: Automatic retry with exponential backoff for failed downloads
- **Dual Interface**: Use as a CLI tool or Python library

## Requirements

- Python 3.9 or higher
- uv (for dependency management)

## Installation

### Using uv (Recommended)

```bash
# Clone the repository
git clone <repository-url>
cd m3u8-dl

# Install with uv
uv sync

# The tool will be available as m3u8-dl command
```

### Development Installation

```bash
# Install in development mode
uv pip install -e .
```

## Usage

### Command Line Interface

#### Basic Usage

```bash
# Download a playlist to the current directory
m3u8-dl https://example.com/playlist.m3u8

# Download to a specific directory
m3u8-dl https://example.com/playlist.m3u8 -o ./downloads

# Download with custom concurrency
m3u8-dl https://example.com/playlist.m3u8 -c 20

# Enable verbose output
m3u8-dl https://example.com/playlist.m3u8 -v
```

#### Available Options

- `--output-dir, -o`: Output directory for downloaded files (default: current directory)
- `--max-concurrent, -c`: Maximum number of concurrent downloads (default: 10, range: 1-100)
- `--verbose, -v`: Enable verbose output with detailed progress information
- `--max-retries`: Maximum number of retries for failed downloads (default: 3, range: 1-10)
- `--version`: Show version information
- `--help`: Show help message

#### Examples

```bash
# Download with maximum concurrency and verbose output
m3u8-dl https://example.com/master.m3u8 -c 50 -v -o ./my-downloads

# Download with custom retry settings
m3u8-dl https://example.com/playlist.m3u8 --max-retries 5

# Quick download to current directory
m3u8-dl https://example.com/playlist.m3u8
```

### Python Library

You can also use m3u8-dl as a Python library in your own projects:

```python
import asyncio
from m3u8_dl import M3U8Downloader

async def download_playlist():
    # Create a downloader instance
    downloader = M3U8Downloader(
        output_dir='./downloads',
        max_concurrent=10,
        verbose=True
    )

    # Download the playlist
    await downloader.download('https://example.com/playlist.m3u8')

    # Get download statistics
    stats = downloader.get_stats()
    print(f"Downloaded {stats['total_downloads']} files")

# Run the download
asyncio.run(download_playlist())
```

#### Advanced Usage

```python
import asyncio
from m3u8_dl import M3U8Downloader

async def download_with_callback():
    def progress_callback(url, current, total):
        print(f"Progress: {current}/{total} - {url}")

    downloader = M3U8Downloader(
        output_dir='./my-videos',
        max_concurrent=20,
        verbose=False,
        max_retries=5,
        progress_callback=progress_callback
    )

    await downloader.download('https://example.com/master.m3u8')

asyncio.run(download_with_callback())
```

## How It Works

1. **Playlist Download**: The tool downloads the master/sub playlist from the provided URL
2. **Parsing**: Parses the M3U8 format to identify:
   - Master playlists (containing multiple stream variants)
   - Media playlists (containing actual segment files)
3. **Recursive Processing**:
   - For master playlists: Downloads each referenced sub-playlist
   - For media playlists: Downloads all segment files concurrently
4. **Local Storage**: Files are saved with a directory structure that matches the remote URLs:
   - `https://example.com/videos/720p/segment.ts` → `./output/example.com/videos/720p/segment.ts`
5. **Content Preservation**: Original playlist content is preserved without modification (no URL rewriting)

## File Structure

When you download a playlist, the tool creates a directory structure matching the remote URLs:

```
output_directory/
├── cdn.example.com/
│   ├── master.m3u8
│   ├── 720p/
│   │   ├── playlist.m3u8
│   │   ├── segment0.ts
│   │   ├── segment1.ts
│   │   └── ...
│   └── 1080p/
│       ├── playlist.m3u8
│       ├── segment0.ts
│       └── ...
```

## Limitations

- **Static Files Only**: This tool is designed for downloading static HLS content and does not support live streaming
- **No Merging**: Downloaded segments are kept as separate files; this tool does not merge them into a single video file (e.g., MP4)
- **No DRM Support**: Does not support encrypted or DRM-protected content

## Dependencies

- **httpx**: Async HTTP client for downloading
- **click**: Command-line interface framework
- **rich**: Terminal formatting and progress bars

## Development

### Project Structure

```
m3u8-dl/
├── pyproject.toml          # Project configuration and dependencies
├── README.md               # This file
├── src/
│   └── m3u8_dl/
│       ├── __init__.py     # Package exports
│       ├── parser.py       # M3U8 playlist parser
│       ├── downloader.py   # Core download logic with concurrency
│       ├── utils.py        # URL handling and path utilities
│       └── cli.py          # CLI interface
└── .gitignore
```

### Running Tests

```bash
# Run with uv
uv run m3u8-dl --help
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

