"""
M3U8 Downloader - A Python tool for downloading HLS (m3u8) playlists and segments.

This package provides both a command-line interface and a Python library for
downloading HLS content from remote servers.
"""

from .downloader import M3U8Downloader
from .parser import M3U8Parser, M3U8Playlist, M3U8Segment, M3U8Stream, PlaylistType

__version__ = "0.1.0"

__all__ = [
    "M3U8Downloader",
    "M3U8Parser",
    "M3U8Playlist",
    "M3U8Segment",
    "M3U8Stream",
    "PlaylistType",
]
