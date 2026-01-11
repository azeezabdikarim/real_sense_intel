"""Core data types for RealSense-Hue integration."""

from dataclasses import dataclass, field
from typing import Optional
import numpy as np


@dataclass
class CameraFrame:
    """Container for RealSense frame data."""
    color: np.ndarray  # (H, W, 3) BGR8
    depth: np.ndarray  # (H, W) float32 in meters
    timestamp: float   # From time.perf_counter()


@dataclass
class HandData:
    """3D hand tracking data with openness metric."""
    hand_label: str       # 'Left', 'Right', or 'Unknown'
    centroid_x: float     # Pixel coordinate (0-640)
    centroid_y: float     # Pixel coordinate (0-480)
    depth: float          # Meters at centroid (0.3-10.0)
    openness: float       # How open the hand is (0.0=fist, 1.0=fully open)
    landmarks: list       # MediaPipe hand landmarks (21 points)
    timestamp: float


@dataclass
class MultiHandData:
    """Container for multi-hand tracking results."""
    left_hand: Optional[HandData] = None
    right_hand: Optional[HandData] = None
    primary_hand: Optional[HandData] = None  # Most confident detection
    timestamp: float = 0.0


@dataclass
class ColorResult:
    """HSL color values (all 0.0-1.0)."""
    hue: float
    saturation: float
    brightness: float      # Luminance
    metadata: dict = field(default_factory=dict)


@dataclass
class HueCommand:
    """Command to send to Hue streaming API."""
    light_id: int
    x: float              # CIE color space x coordinate
    y: float              # CIE color space y coordinate
    brightness: float     # 0.0-1.0
    timestamp: float
