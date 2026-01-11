"""Map spatial hand dimensions to color dimensions."""

import numpy as np
from ..types import HandData, ColorResult


class SpatialColorMapper:
    """Maps 4 spatial dimensions (x, y, depth, openness) to 3 color dimensions (H, S, L)."""

    def __init__(self, config: dict):
        """
        Initialize mapper with configuration.

        Args:
            config: Mapping config dict with spatial_to_color, spatial_ranges, color_ranges
        """
        self.spatial_to_color = config['spatial_to_color']
        self.spatial_ranges = config['spatial_ranges']
        self.color_ranges = config['color_ranges']

        # Build reverse mapping: color_dim -> spatial_dim
        self.color_to_spatial = {}
        for spatial_dim, color_dim in self.spatial_to_color.items():
            if color_dim:  # Skip null mappings
                self.color_to_spatial[color_dim] = spatial_dim

    def map(self, hand: HandData) -> ColorResult:
        """
        Map hand data to color result.

        Args:
            hand: HandData with x, y, depth, openness

        Returns:
            ColorResult with hue, saturation, brightness
        """
        # Extract spatial values
        spatial_values = {
            'x': hand.centroid_x,
            'y': hand.centroid_y,
            'depth': hand.depth,
            'openness': hand.openness
        }

        # Initialize color values to mid-range
        color_values = {
            'hue': 0.5,
            'saturation': 0.5,
            'brightness': 0.5
        }

        # Map each color dimension
        for color_dim in ['hue', 'saturation', 'brightness']:
            if color_dim in self.color_to_spatial:
                spatial_dim = self.color_to_spatial[color_dim]
                spatial_val = spatial_values[spatial_dim]

                # Normalize spatial value to 0-1
                spatial_min, spatial_max = self.spatial_ranges[spatial_dim]
                normalized = (spatial_val - spatial_min) / (spatial_max - spatial_min)
                normalized = np.clip(normalized, 0.0, 1.0)

                # Map to color range
                color_min, color_max = self.color_ranges[color_dim]
                color_val = color_min + normalized * (color_max - color_min)
                color_values[color_dim] = color_val

        return ColorResult(
            hue=color_values['hue'],
            saturation=color_values['saturation'],
            brightness=color_values['brightness'],
            metadata={
                'hand_x': hand.centroid_x,
                'hand_y': hand.centroid_y,
                'hand_depth': hand.depth,
                'hand_openness': hand.openness
            }
        )
