"""Real-time visualization window for debugging and exploration."""

import cv2
import numpy as np
import mediapipe as mp
from ..types import CameraFrame, MultiHandData, ColorResult


class DebugWindow:
    """OpenCV-based debug visualization."""

    def __init__(self, config: dict):
        """
        Initialize debug window.

        Args:
            config: Visualization config dict
        """
        self.config = config
        self.enabled = config.get('enabled', True)
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_hands = mp.solutions.hands

        # FPS tracking
        self.fps_history = []
        self.max_fps_history = 30

    def render(
        self,
        frame: CameraFrame,
        hands: MultiHandData,
        color_result: ColorResult,
        latency_ms: float,
        fps: float
    ):
        """
        Render debug window.

        Args:
            frame: Camera frame
            hands: Multi-hand tracking data
            color_result: Resulting color
            latency_ms: End-to-end latency
            fps: Current FPS
        """
        if not self.enabled:
            return

        # Create display image
        display = frame.color.copy()
        h, w = display.shape[:2]

        # Draw hand skeletons
        if self.config.get('show_hand_skeleton', True):
            display = self._draw_hand_skeletons(display, hands)

        # Draw hand metrics text
        display = self._draw_hand_metrics(display, hands)

        # Draw color swatch
        if self.config.get('show_color_swatch', True):
            display = self._draw_color_swatch(display, color_result)

        # Draw performance metrics
        if self.config.get('show_latency_metrics', True) or self.config.get('show_fps', True):
            display = self._draw_performance_metrics(display, latency_ms, fps)

        # Show window
        cv2.imshow("RealSense-Hue Debug", display)
        cv2.waitKey(1)

    def _draw_hand_skeletons(self, image: np.ndarray, hands: MultiHandData) -> np.ndarray:
        """Draw MediaPipe hand skeletons."""
        for hand in [hands.left_hand, hands.right_hand]:
            if hand:
                # Draw landmarks
                for lm in hand.landmarks:
                    cv2.circle(image, lm, 3, (0, 255, 0), -1)

                # Draw connections (simplified - just draw lines between adjacent points)
                for i in range(len(hand.landmarks) - 1):
                    cv2.line(image, hand.landmarks[i], hand.landmarks[i + 1], (255, 255, 255), 1)

                # Draw centroid
                centroid = (int(hand.centroid_x), int(hand.centroid_y))
                cv2.circle(image, centroid, 8, (0, 0, 255), 2)

                # Label hand
                label_pos = (int(hand.centroid_x) + 15, int(hand.centroid_y))
                cv2.putText(image, hand.hand_label, label_pos, cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        return image

    def _draw_hand_metrics(self, image: np.ndarray, hands: MultiHandData) -> np.ndarray:
        """Draw hand metrics text overlay."""
        hand = hands.primary_hand
        if not hand:
            cv2.putText(image, "No hand detected", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            return image

        y_offset = 30
        line_height = 25
        metrics = [
            f"Hand: {hand.hand_label}",
            f"X: {hand.centroid_x:.1f}",
            f"Y: {hand.centroid_y:.1f}",
            f"Depth: {hand.depth:.2f}m",
            f"Openness: {hand.openness:.2f}"
        ]

        for i, text in enumerate(metrics):
            cv2.putText(image, text, (10, y_offset + i * line_height),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        return image

    def _draw_color_swatch(self, image: np.ndarray, color_result: ColorResult) -> np.ndarray:
        """Draw large color swatch showing output color."""
        h, w = image.shape[:2]
        swatch_size = 150
        margin = 20

        # Convert HSL to BGR for display
        import colorsys
        r, g, b = colorsys.hls_to_rgb(color_result.hue, color_result.brightness, color_result.saturation)
        bgr_color = (int(b * 255), int(g * 255), int(r * 255))

        # Draw swatch in top-right corner
        x1 = w - swatch_size - margin
        y1 = margin
        x2 = w - margin
        y2 = margin + swatch_size

        cv2.rectangle(image, (x1, y1), (x2, y2), bgr_color, -1)
        cv2.rectangle(image, (x1, y1), (x2, y2), (255, 255, 255), 2)

        # Add text
        cv2.putText(image, "Output Color", (x1, y1 - 5),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

        return image

    def _draw_performance_metrics(self, image: np.ndarray, latency_ms: float, fps: float) -> np.ndarray:
        """Draw latency and FPS metrics."""
        h, w = image.shape[:2]

        metrics = [
            f"FPS: {fps:.1f}",
            f"Latency: {latency_ms:.1f}ms"
        ]

        y_offset = h - 60
        for i, text in enumerate(metrics):
            cv2.putText(image, text, (10, y_offset + i * 25),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        return image

    def cleanup(self):
        """Close windows."""
        cv2.destroyAllWindows()
