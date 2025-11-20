"""M3U8 playlist parser module."""

from dataclasses import dataclass
from typing import List, Optional
from enum import Enum


class PlaylistType(Enum):
    """Type of M3U8 playlist."""
    MASTER = "master"  # Contains references to other playlists
    MEDIA = "media"    # Contains media segments


@dataclass
class M3U8Segment:
    """Represents a media segment in an M3U8 playlist."""
    uri: str
    duration: Optional[float] = None
    title: Optional[str] = None


@dataclass
class M3U8Stream:
    """Represents a stream variant in a master playlist."""
    uri: str
    bandwidth: Optional[int] = None
    resolution: Optional[str] = None
    codecs: Optional[str] = None


@dataclass
class M3U8Playlist:
    """Represents a parsed M3U8 playlist."""
    playlist_type: PlaylistType
    segments: List[M3U8Segment]
    streams: List[M3U8Stream]
    raw_content: str


class M3U8Parser:
    """Parser for M3U8 playlist files."""

    def parse(self, content: str) -> M3U8Playlist:
        """
        Parse M3U8 playlist content.

        Args:
            content: Raw M3U8 playlist content as string

        Returns:
            M3U8Playlist object containing parsed data
        """
        lines = [line.strip() for line in content.splitlines() if line.strip()]

        # Check if it's a valid M3U8 file
        if not lines or not lines[0].startswith('#EXTM3U'):
            raise ValueError("Invalid M3U8 file: missing #EXTM3U header")

        # Determine playlist type by checking for master playlist tags
        playlist_type = self._determine_playlist_type(lines)

        segments = []
        streams = []

        if playlist_type == PlaylistType.MASTER:
            streams = self._parse_master_playlist(lines)
        else:
            segments = self._parse_media_playlist(lines)

        return M3U8Playlist(
            playlist_type=playlist_type,
            segments=segments,
            streams=streams,
            raw_content=content
        )

    def _determine_playlist_type(self, lines: List[str]) -> PlaylistType:
        """Determine if this is a master or media playlist."""
        # Master playlists contain #EXT-X-STREAM-INF tags
        for line in lines:
            if line.startswith('#EXT-X-STREAM-INF'):
                return PlaylistType.MASTER
        return PlaylistType.MEDIA

    def _parse_master_playlist(self, lines: List[str]) -> List[M3U8Stream]:
        """Parse a master playlist to extract stream variants."""
        streams = []
        i = 0

        while i < len(lines):
            line = lines[i]

            if line.startswith('#EXT-X-STREAM-INF'):
                # Parse attributes
                attributes = self._parse_attributes(line)

                # Next non-comment line should be the URI
                i += 1
                while i < len(lines) and lines[i].startswith('#'):
                    i += 1

                if i < len(lines):
                    uri = lines[i]
                    stream = M3U8Stream(
                        uri=uri,
                        bandwidth=int(attributes.get('BANDWIDTH', 0)) if attributes.get('BANDWIDTH') else None,
                        resolution=attributes.get('RESOLUTION'),
                        codecs=attributes.get('CODECS')
                    )
                    streams.append(stream)

            i += 1

        return streams

    def _parse_media_playlist(self, lines: List[str]) -> List[M3U8Segment]:
        """Parse a media playlist to extract segments."""
        segments = []
        i = 0

        while i < len(lines):
            line = lines[i]

            if line.startswith('#EXTINF'):
                # Parse duration and title
                # Format: #EXTINF:duration,[title]
                parts = line[8:].split(',', 1)  # Skip '#EXTINF:'
                duration = float(parts[0]) if parts[0] else None
                title = parts[1] if len(parts) > 1 else None

                # Next non-comment line should be the URI
                i += 1
                while i < len(lines) and lines[i].startswith('#'):
                    i += 1

                if i < len(lines):
                    uri = lines[i]
                    segment = M3U8Segment(
                        uri=uri,
                        duration=duration,
                        title=title
                    )
                    segments.append(segment)

            i += 1

        return segments

    def _parse_attributes(self, line: str) -> dict:
        """
        Parse attributes from a tag line.

        Example: #EXT-X-STREAM-INF:BANDWIDTH=1280000,RESOLUTION=640x360
        Returns: {'BANDWIDTH': '1280000', 'RESOLUTION': '640x360'}
        """
        attributes = {}

        # Find the colon that separates the tag from attributes
        colon_index = line.find(':')
        if colon_index == -1:
            return attributes

        attr_string = line[colon_index + 1:]

        # Parse key=value pairs
        # Handle quoted values (e.g., CODECS="avc1.42e00a,mp4a.40.2")
        i = 0
        while i < len(attr_string):
            # Find key
            eq_index = attr_string.find('=', i)
            if eq_index == -1:
                break

            key = attr_string[i:eq_index].strip()

            # Find value
            value_start = eq_index + 1
            if value_start < len(attr_string) and attr_string[value_start] == '"':
                # Quoted value
                value_end = attr_string.find('"', value_start + 1)
                if value_end == -1:
                    value_end = len(attr_string)
                else:
                    value_end += 1
                value = attr_string[value_start + 1:value_end - 1]
                i = value_end + 1
                # Skip comma
                if i < len(attr_string) and attr_string[i] == ',':
                    i += 1
            else:
                # Unquoted value
                comma_index = attr_string.find(',', value_start)
                if comma_index == -1:
                    value = attr_string[value_start:].strip()
                    i = len(attr_string)
                else:
                    value = attr_string[value_start:comma_index].strip()
                    i = comma_index + 1

            attributes[key] = value

        return attributes

