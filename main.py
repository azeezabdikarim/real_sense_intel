#!/usr/bin/env python3
"""Main pipeline for RealSense-Hue light instrument."""

import queue
import time
import signal
import sys
from realsense_hue.config import Config
from realsense_hue.camera.capture import CameraCapture
from realsense_hue.trackers.hand_tracker import HandTracker
from realsense_hue.mappers.spatial_color_mapper import SpatialColorMapper
from realsense_hue.hue.color_converter import ColorConverter
from realsense_hue.hue.streaming import HueStreamer
from realsense_hue.visualization.debug_window import DebugWindow
from realsense_hue.types import HueCommand


def main():
    """Run main pipeline."""
    # Load config
    config = Config('config/config.yaml', 'config/hue_credentials.yaml')

    # Setup queues
    frame_queue = queue.Queue(maxsize=2)  # Drop old frames
    command_queue = queue.Queue(maxsize=10)

    # Setup components
    camera = CameraCapture(frame_queue, config.get('camera'))
    hand_tracker = HandTracker(config.get('tracking').get('hand'))
    spatial_mapper = SpatialColorMapper(config.get('mapping'))
    color_converter = ColorConverter()
    hue_streamer = HueStreamer(command_queue, config.get('hue').get('bridge'))
    debug_window = DebugWindow(config.get('visualization'))

    # Latency tracking
    latencies = []
    frame_count = 0
    start_time = time.perf_counter()

    # Graceful shutdown
    def signal_handler(sig, frame_arg):
        print("\nShutting down...")
        camera.stop()
        hue_streamer.stop()
        hand_tracker.cleanup()
        debug_window.cleanup()

        # Print stats
        if latencies:
            print(f"\nPerformance Statistics:")
            print(f"  Average latency: {sum(latencies)/len(latencies):.1f}ms")
            print(f"  Max latency: {max(latencies):.1f}ms")
            print(f"  Min latency: {min(latencies):.1f}ms")
            elapsed = time.perf_counter() - start_time
            print(f"  Average FPS: {frame_count / elapsed:.1f}")

        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)

    # Start threads
    print("Starting camera...")
    camera.start()

    print("Starting Hue streamer...")
    hue_streamer.start()

    print("\nLight instrument ready! Move your hand to control the lights.")
    print("Press Ctrl+C to stop.\n")

    # Main processing loop
    while True:
        try:
            frame = frame_queue.get(timeout=1.0)
            frame_count += 1

            # Track hands
            hands = hand_tracker.process(frame)

            # Only process if we have a primary hand
            if hands.primary_hand:
                # Map hand to color
                color_result = spatial_mapper.map(hands.primary_hand)

                # Convert to CIE XY
                x, y, brightness = color_converter.hsl_to_xy_brightness(
                    color_result.hue,
                    color_result.saturation,
                    color_result.brightness
                )

                # Create commands for all lights (broadcast same color)
                timestamp = time.perf_counter()
                for light_id in range(4):  # 4 lights in entertainment area
                    command = HueCommand(
                        light_id=light_id,
                        x=x,
                        y=y,
                        brightness=brightness,
                        timestamp=timestamp
                    )
                    command_queue.put_nowait(command)

                # Calculate latency
                latency_ms = (time.perf_counter() - frame.timestamp) * 1000
                latencies.append(latency_ms)
                if len(latencies) > 100:
                    latencies.pop(0)  # Keep last 100

                # Calculate FPS
                elapsed = time.perf_counter() - start_time
                fps = frame_count / elapsed if elapsed > 0 else 0

                # Visualize
                debug_window.render(frame, hands, color_result, latency_ms, fps)

                # Log occasionally
                if frame_count % 30 == 0:
                    print(f"FPS: {fps:.1f} | Latency: {latency_ms:.1f}ms | "
                          f"Hand: {hands.primary_hand.hand_label} | "
                          f"Openness: {hands.primary_hand.openness:.2f}")

            else:
                # No hand detected, still render
                elapsed = time.perf_counter() - start_time
                fps = frame_count / elapsed if elapsed > 0 else 0
                # Use default ColorResult for visualization
                from realsense_hue.types import ColorResult
                color_result = ColorResult(hue=0, saturation=0, brightness=0)
                debug_window.render(frame, hands, color_result, 0, fps)

        except queue.Empty:
            continue


if __name__ == '__main__':
    main()
