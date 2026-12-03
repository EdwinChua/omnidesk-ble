"""Frame encoding and decoding for the Omnidesk Ascent controller."""

from __future__ import annotations

from dataclasses import dataclass

from .const import FOOTER, RX_HEADER, TX_HEADER


def checksum(cmd: int, data: bytes) -> int:
    """Return the frame checksum: (cmd + len + sum(data)) & 0xFF."""
    return (cmd + len(data) + sum(data)) & 0xFF


def build_frame(cmd: int, data: bytes = b"") -> bytes:
    """Build an app -> desk frame."""
    return (
        TX_HEADER
        + bytes([cmd, len(data)])
        + data
        + bytes([checksum(cmd, data), FOOTER])
    )


@dataclass
class Frame:
    """A decoded desk -> app frame."""

    cmd: int
    data: bytes


class FrameParser:
    """Reassemble desk -> app frames from a stream of notifications.

    Notifications can carry several frames, or a frame split across two
    notifications, so bytes are buffered until a whole frame is present.
    """

    def __init__(self) -> None:
        self._buf = bytearray()

    def feed(self, chunk: bytes) -> list[Frame]:
        """Add bytes and return every complete, valid frame."""
        self._buf.extend(chunk)
        frames: list[Frame] = []
        while True:
            start = self._buf.find(RX_HEADER)
            if start < 0:
                # Keep a trailing F1 in case the header is split.
                if self._buf[-1:] == RX_HEADER[:1]:
                    del self._buf[:-1]
                else:
                    self._buf.clear()
                return frames
            if start:
                del self._buf[:start]
            if len(self._buf) < 4:
                return frames
            cmd = self._buf[2]
            length = self._buf[3]
            total = 4 + length + 2
            if len(self._buf) < total:
                return frames
            data = bytes(self._buf[4 : 4 + length])
            chk = self._buf[4 + length]
            end = self._buf[5 + length]
            if end == FOOTER and chk == checksum(cmd, data):
                frames.append(Frame(cmd, data))
                del self._buf[:total]
            else:
                # Not a real frame start; skip this header and resync.
                del self._buf[:2]
