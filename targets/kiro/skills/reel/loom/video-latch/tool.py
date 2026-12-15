"""video-latch — revise-loop latch: carries the round's video, checks,
verdict, notes, and storyboard out of the loop region (loomv2 routes all
loop outflow through the latch)."""
from __future__ import annotations

from io_types import VideoLatchInput, VideoLatchOutput


def video_latch(inp: VideoLatchInput) -> VideoLatchOutput:
    return VideoLatchOutput.from_dict(inp.to_dict())
