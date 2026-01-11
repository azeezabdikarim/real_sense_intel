# conda acitvate real_sense
# gotta run with sudo 

import pyrealsense2 as rs
import numpy as np
import cv2

pipeline = rs.pipeline()
config = rs.config()
config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)

profile = pipeline.start(config)
align = rs.align(rs.stream.color)
colorizer = rs.colorizer()

try:
    while True:
        frames = pipeline.wait_for_frames()
        frames = align.process(frames)
        color = frames.get_color_frame()
        depth = frames.get_depth_frame()
        if not color or not depth:
            continue

        color_img = np.asanyarray(color.get_data())
        depth_color = np.asanyarray(colorizer.colorize(depth).get_data())

        cv2.imshow("Color", color_img)
        cv2.imshow("Depth (colored)", depth_color)
        if cv2.waitKey(1) == 27:  # Esc
            break
finally:
    pipeline.stop()
    cv2.destroyAllWindows()