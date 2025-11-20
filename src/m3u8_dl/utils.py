"""Utility functions for URL and path handling."""

from pathlib import Path
from urllib.parse import urljoin, urlparse, parse_qs, urlunparse
from typing import Tuple


def resolve_url(base_url: str, url: str) -> str:
    """
    Resolve a URL (absolute or relative) against a base URL.

    Args:
        base_url: The base URL to resolve against
        url: The URL to resolve (can be absolute or relative)

    Returns:
        The resolved absolute URL
    """
    return urljoin(base_url, url)


def url_to_local_path(url: str, output_dir: Path) -> Path:
    """
    Convert a remote URL to a local file path, preserving the URL structure.

    Examples:
        https://example.com/videos/720p/segment.ts -> output_dir/example.com/videos/720p/segment.ts
        https://cdn.example.com/playlist.m3u8 -> output_dir/cdn.example.com/playlist.m3u8

    Args:
        url: The remote URL
        output_dir: The base output directory

    Returns:
        A Path object representing the local file path
    """
    parsed = urlparse(url)

    # Get the hostname
    hostname = parsed.netloc or 'local'

    # Get the path (without leading slash)
    path = parsed.path.lstrip('/')

    # Handle query parameters by including them in the filename
    # This ensures unique files for URLs with different query strings
    if parsed.query:
        # Sanitize query string for filesystem
        query_safe = _sanitize_query_string(parsed.query)
        # Split path into directory and filename
        if '/' in path:
            dir_part, file_part = path.rsplit('/', 1)
            path = f"{dir_part}/{file_part}_{query_safe}"
        else:
            path = f"{path}_{query_safe}"

    # Combine output_dir with hostname and path
    local_path = output_dir / hostname / path

    return local_path


def _sanitize_query_string(query: str) -> str:
    """
    Sanitize a query string to make it filesystem-safe.

    Args:
        query: The query string (e.g., "key=value&foo=bar")

    Returns:
        A sanitized string safe for use in filenames
    """
    # Replace problematic characters with safe alternatives
    safe = query.replace('/', '_').replace('\\', '_').replace(':', '_')
    safe = safe.replace('*', '_').replace('?', '_').replace('"', '_')
    safe = safe.replace('<', '_').replace('>', '_').replace('|', '_')

    # Limit length to avoid filesystem issues
    if len(safe) > 100:
        safe = safe[:100]

    return safe


def get_base_url(url: str) -> str:
    """
    Get the base URL (everything up to the last slash).

    Args:
        url: The full URL

    Returns:
        The base URL

    Examples:
        https://example.com/videos/playlist.m3u8 -> https://example.com/videos/
        https://example.com/playlist.m3u8 -> https://example.com/
    """
    if '/' in url:
        return url.rsplit('/', 1)[0] + '/'
    return url


def is_absolute_url(url: str) -> bool:
    """
    Check if a URL is absolute (has a scheme like http:// or https://).

    Args:
        url: The URL to check

    Returns:
        True if the URL is absolute, False otherwise
    """
    parsed = urlparse(url)
    return bool(parsed.scheme)


def normalize_url(url: str) -> str:
    """
    Normalize a URL by removing fragments and normalizing the structure.

    Args:
        url: The URL to normalize

    Returns:
        The normalized URL
    """
    parsed = urlparse(url)
    # Remove fragment (the part after #)
    normalized = urlunparse((
        parsed.scheme,
        parsed.netloc,
        parsed.path,
        parsed.params,
        parsed.query,
        ''  # Remove fragment
    ))
    return normalized


def ensure_directory(path: Path) -> None:
    """
    Ensure that the directory for a file path exists.

    Args:
        path: The file path (the parent directory will be created)
    """
    path.parent.mkdir(parents=True, exist_ok=True)


def get_file_extension(url: str) -> str:
    """
    Get the file extension from a URL.

    Args:
        url: The URL

    Returns:
        The file extension (including the dot), or empty string if none
    """
    parsed = urlparse(url)
    path = parsed.path

    if '.' in path:
        return path[path.rfind('.'):]

    return ''

