"""Convert HSL colors to CIE XY color space for Philips Hue."""

import colorsys
import numpy as np


class ColorConverter:
    """Convert HSL to CIE XY color space."""

    @staticmethod
    def hsl_to_xy_brightness(hue: float, saturation: float, lightness: float) -> tuple:
        """
        Convert HSL to CIE XY + brightness.

        Args:
            hue: 0.0-1.0
            saturation: 0.0-1.0
            lightness: 0.0-1.0

        Returns:
            (x, y, brightness) tuple where x, y are CIE coordinates and brightness is 0.0-1.0
        """
        # Convert HSL to RGB
        r, g, b = colorsys.hls_to_rgb(hue, lightness, saturation)

        # Convert RGB to XYZ
        # Apply gamma correction
        r = ColorConverter._gamma_correct(r)
        g = ColorConverter._gamma_correct(g)
        b = ColorConverter._gamma_correct(b)

        # RGB to XYZ using sRGB D65 matrix
        X = r * 0.4124 + g * 0.3576 + b * 0.1805
        Y = r * 0.2126 + g * 0.7152 + b * 0.0722
        Z = r * 0.0193 + g * 0.1192 + b * 0.9505

        # XYZ to xy
        total = X + Y + Z
        if total == 0:
            # Default to white point if black
            x, y = 0.3127, 0.3290
        else:
            x = X / total
            y = Y / total

        # Brightness from Y (luminance)
        brightness = Y

        return (x, y, brightness)

    @staticmethod
    def _gamma_correct(channel: float) -> float:
        """Apply gamma correction to RGB channel."""
        if channel > 0.04045:
            return ((channel + 0.055) / 1.055) ** 2.4
        else:
            return channel / 12.92
