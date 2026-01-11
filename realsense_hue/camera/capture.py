"""RealSense camera capture in dedicated thread."""

import threading
import queue
import time
import pyrealsense2 as rs
import numpy as np
from ..types import CameraFrame


class CameraCapture:
    """Threaded RealSense camera capture."""

    def __init__(self, frame_queue: queue.Queue, config: dict):
        """
        Initialize camera capture.

        Args:
            frame_queue: Queue to write frames to
            config: Camera config dict (width, height, fps)
        """
        self.frame_queue = frame_queue
        self.config = config
        self._stop_event = threading.Event()
        self._thread = None

    def start(self):
        """Start capture thread."""
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()

    def stop(self):
        """Stop capture thread."""
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=2.0)

    def _capture_loop(self):
        """Main capture loop running in thread."""
        # Setup pipeline (adapted from real_sense_test.py)
        pipeline = rs.pipeline()
        config = rs.config()

        width = self.config.get('width', 640)
        height = self.config.get('height', 480)
        fps = self.config.get('fps', 30)

        config.enable_stream(rs.stream.color, width, height, rs.format.bgr8, fps)
        config.enable_stream(rs.stream.depth, width, height, rs.format.z16, fps)

        pipeline.start(config)
        align = rs.align(rs.stream.color)

        try:
            while not self._stop_event.is_set():
                frames = pipeline.wait_for_frames()
                frames = align.process(frames)

                color_frame = frames.get_color_frame()
                depth_frame = frames.get_depth_frame()

                if not color_frame or not depth_frame:
                    continue

                # Convert to numpy
                color_img = np.asanyarray(color_frame.get_data())
                depth_img = np.asanyarray(depth_frame.get_data()).astype(np.float32)
                depth_img *= depth_frame.get_units()  # Convert to meters

                frame = CameraFrame(
                    color=color_img,
                    depth=depth_img,
                    timestamp=time.perf_counter()
                )

                # Non-blocking put (drop frame if queue full - fail loudly)
                try:
                    self.frame_queue.put_nowait(frame)
                except queue.Full:
                    # Drop frame silently, keep moving at 30fps
                    pass

        finally:
            pipeline.stop()
