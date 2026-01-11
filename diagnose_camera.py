#!/usr/bin/env python3
"""Diagnostic script for RealSense camera issues."""

import pyrealsense2 as rs
import sys

def main():
    print("=== RealSense Diagnostic ===\n")

    # 1. Check context and devices
    ctx = rs.context()
    devices = ctx.query_devices()
    print(f"Devices found: {len(devices)}")

    if len(devices) == 0:
        print("ERROR: No devices found!")
        return 1

    # 2. Get device info
    dev = devices[0]
    print(f"\nDevice info:")
    try:
        print(f"  Name: {dev.get_info(rs.camera_info.name)}")
        print(f"  Serial: {dev.get_info(rs.camera_info.serial_number)}")
        print(f"  Firmware: {dev.get_info(rs.camera_info.firmware_version)}")
        print(f"  USB Type: {dev.get_info(rs.camera_info.usb_type_descriptor)}")
    except Exception as e:
        print(f"  Error getting info: {e}")

    # 3. List supported stream profiles
    print("\n=== Supported Color Streams ===")
    for sensor in dev.query_sensors():
        for profile in sensor.get_stream_profiles()[:20]:  # First 20
            if profile.stream_type() == rs.stream.color:
                vp = profile.as_video_stream_profile()
                print(f"  {vp.width()}x{vp.height()} @ {vp.fps()}fps ({vp.format()})")

    print("\n=== Supported Depth Streams ===")
    for sensor in dev.query_sensors():
        for profile in sensor.get_stream_profiles()[:20]:
            if profile.stream_type() == rs.stream.depth:
                vp = profile.as_video_stream_profile()
                print(f"  {vp.width()}x{vp.height()} @ {vp.fps()}fps ({vp.format()})")

    # 4. Try simple pipeline start (no config)
    print("\n=== Testing Pipeline (auto config) ===")
    pipeline = rs.pipeline()
    try:
        profile = pipeline.start()
        print("Pipeline started successfully with auto config!")

        # Try to get a frame
        print("Waiting for frames (10 second timeout)...")
        try:
            frames = pipeline.wait_for_frames(10000)  # 10 sec timeout
            print(f"Got frames! Color: {frames.get_color_frame()}, Depth: {frames.get_depth_frame()}")
        except Exception as e:
            print(f"Frame wait failed: {e}")

        pipeline.stop()
        print("Pipeline stopped.")
    except Exception as e:
        print(f"Pipeline start failed: {e}")

    # 5. Try with explicit 640x480@30
    print("\n=== Testing Pipeline (640x480@30) ===")
    pipeline = rs.pipeline()
    config = rs.config()
    config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
    config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)

    try:
        profile = pipeline.start(config)
        print("Pipeline started with 640x480@30!")

        print("Waiting for frames (10 second timeout)...")
        try:
            frames = pipeline.wait_for_frames(10000)
            print(f"Got frames! Color: {frames.get_color_frame()}, Depth: {frames.get_depth_frame()}")
        except Exception as e:
            print(f"Frame wait failed: {e}")

        pipeline.stop()
    except Exception as e:
        print(f"Pipeline start failed: {e}")

    return 0

if __name__ == "__main__":
    sys.exit(main())
