"""MediaPipe hand tracking with depth and openness metrics."""

import time
import numpy as np
import mediapipe as mp
import cv2
from collections import deque
from ..types import CameraFrame, HandData, MultiHandData


class HandTracker:
    """Track hands using MediaPipe and extract 3D features."""

    def __init__(self, config: dict):
        """
        Initialize hand tracker.

        Args:
            config: Hand tracking config dict
        """
        self.config = config
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,  # Always track both hands
            min_detection_confidence=config.get('min_detection_confidence', 0.5),
            min_tracking_confidence=config.get('min_tracking_confidence', 0.5)
        )

        # Smoothing buffers
        self.smoothing_enabled = config.get('smoothing', {}).get('enabled', True)
        self.window_size = config.get('smoothing', {}).get('window_frames', 5)
        self.left_buffer = deque(maxlen=self.window_size)
        self.right_buffer = deque(maxlen=self.window_size)

    def process(self, frame: CameraFrame) -> MultiHandData:
        """
        Process frame and return hand tracking data.

        Args:
            frame: CameraFrame with color and depth

        Returns:
            MultiHandData with left, right, and primary hand
        """
        # Convert BGR to RGB for MediaPipe
        rgb_frame = cv2.cvtColor(frame.color, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)

        timestamp = time.perf_counter()
        left_hand = None
        right_hand = None

        if results.multi_hand_landmarks and results.multi_handedness:
            for hand_landmarks, handedness in zip(
                results.multi_hand_landmarks,
                results.multi_handedness
            ):
                # Get hand label (Left or Right)
                hand_label = handedness.classification[0].label

                # Extract hand data
                hand_data = self._extract_hand_data(
                    hand_landmarks,
                    hand_label,
                    frame.depth,
                    frame.color.shape,
                    timestamp
                )

                # Assign to left or right
                if hand_label == 'Left':
                    if self.smoothing_enabled:
                        self.left_buffer.append(hand_data)
                        hand_data = self._smooth_hand_data(self.left_buffer)
                    left_hand = hand_data
                else:  # 'Right'
                    if self.smoothing_enabled:
                        self.right_buffer.append(hand_data)
                        hand_data = self._smooth_hand_data(self.right_buffer)
                    right_hand = hand_data

        # Determine primary hand (most confident or active hand from config)
        primary_hand = self._select_primary_hand(left_hand, right_hand)

        return MultiHandData(
            left_hand=left_hand,
            right_hand=right_hand,
            primary_hand=primary_hand,
            timestamp=timestamp
        )

    def _extract_hand_data(
        self,
        landmarks,
        hand_label: str,
        depth_img: np.ndarray,
        image_shape: tuple,
        timestamp: float
    ) -> HandData:
        """Extract hand features from landmarks."""
        h, w = image_shape[:2]

        # Convert landmarks to pixel coordinates
        landmark_points = []
        for lm in landmarks.landmark:
            x_px = int(lm.x * w)
            y_px = int(lm.y * h)
            landmark_points.append((x_px, y_px))

        # Calculate centroid (average of all landmarks)
        centroid_x = np.mean([p[0] for p in landmark_points])
        centroid_y = np.mean([p[1] for p in landmark_points])

        # Get depth at centroid
        cx = int(np.clip(centroid_x, 0, w - 1))
        cy = int(np.clip(centroid_y, 0, h - 1))
        depth = float(depth_img[cy, cx])

        # Calculate openness (0.0=fist, 1.0=open palm)
        openness = self._calculate_openness(landmark_points)

        return HandData(
            hand_label=hand_label,
            centroid_x=centroid_x,
            centroid_y=centroid_y,
            depth=depth,
            openness=openness,
            landmarks=landmark_points,
            timestamp=timestamp
        )

    def _calculate_openness(self, landmark_points: list) -> float:
        """
        Calculate hand openness metric.

        Uses distance between fingertips and wrist.
        0.0 = fist (fingertips close to wrist)
        1.0 = open palm (fingertips far from wrist)
        """
        # MediaPipe hand landmark indices:
        # 0 = wrist
        # 4 = thumb tip
        # 8 = index tip
        # 12 = middle tip
        # 16 = ring tip
        # 20 = pinky tip

        wrist = np.array(landmark_points[0])
        fingertips = [
            np.array(landmark_points[4]),   # thumb
            np.array(landmark_points[8]),   # index
            np.array(landmark_points[12]),  # middle
            np.array(landmark_points[16]),  # ring
            np.array(landmark_points[20])   # pinky
        ]

        # Calculate average distance from fingertips to wrist
        distances = [np.linalg.norm(tip - wrist) for tip in fingertips]
        avg_distance = np.mean(distances)

        # Normalize to 0-1 range (empirical values)
        # Fist: ~50-100 pixels, Open: ~150-250 pixels (for 640x480)
        min_dist = 50
        max_dist = 250
        openness = (avg_distance - min_dist) / (max_dist - min_dist)
        openness = np.clip(openness, 0.0, 1.0)

        return float(openness)

    def _smooth_hand_data(self, buffer: deque) -> HandData:
        """Apply rolling average smoothing to hand data."""
        if len(buffer) == 0:
            return None

        # Average all fields except hand_label and landmarks
        avg_x = np.mean([h.centroid_x for h in buffer])
        avg_y = np.mean([h.centroid_y for h in buffer])
        avg_depth = np.mean([h.depth for h in buffer])
        avg_openness = np.mean([h.openness for h in buffer])

        # Use most recent for non-averageable fields
        recent = buffer[-1]

        return HandData(
            hand_label=recent.hand_label,
            centroid_x=avg_x,
            centroid_y=avg_y,
            depth=avg_depth,
            openness=avg_openness,
            landmarks=recent.landmarks,
            timestamp=recent.timestamp
        )

    def _select_primary_hand(
        self,
        left_hand: HandData,
        right_hand: HandData
    ) -> HandData:
        """Select primary hand based on config."""
        active_hand = self.config.get('active_hand', 'primary')

        if active_hand == 'left':
            return left_hand
        elif active_hand == 'right':
            return right_hand
        elif active_hand == 'primary':
            # Return whichever is detected (prefer right if both)
            return right_hand if right_hand else left_hand
        else:
            return None

    def cleanup(self):
        """Release resources."""
        self.hands.close()
