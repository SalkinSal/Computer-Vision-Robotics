import time
from turtle import resetscreen
from typing import Dict, List

import numpy as np
from utils.vision.acuro_detector_util import AcuroDetectorUtil
from utils.vision.camera.frame_buffer import FrameBuffer
from utils.vision.camera.jpeg_encoder import JPEGEncoder
from utils.vision.camera.mjpeg_server import MJPEGServer
from utils.vision.camera_to_robot import CameraToRobot

from nodes.node import Node


class ViewerNode(Node):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._acuro = AcuroDetectorUtil(marker_size=5)
        self._buffer = FrameBuffer()
        self._encoder = JPEGEncoder(quality=80)
        self._server = MJPEGServer(self._buffer)
        self._camera_to_robot = CameraToRobot()

    def run_step(self):
        data = self._read_from_camera()
        timestamp, frame, markers, camera_matrix, distortion = data
        ids, pos, _ = self._camera_to_robot(markers)

        frame = self._acuro.mark_detectors(
            frame, markers, camera_matrix, distortion
        )

        self._publish_markers(ids, pos, timestamp, frame)

        encoded = self._encoder.encode(frame)

        if encoded is not None:
            self._buffer.update(encoded)

    def run(self):
        self.running = True
        self._server.start()

        try:
            super().run()
        finally:
            self._stop_streaming()

    def calibrate(self):
        #Todo: if fails move to another node
        self._reset_extrinsic()
        time.sleep(1)
        camera_points = self._extract_camera_points()
        R,t = self._camera_to_robot.calibrate(camera_points)
        self._camera_to_robot.R = R
        self._camera_to_robot.t = t
        self._camera_to_robot.save_extrinsics()

    def _stop_streaming(self):
        self._buffer.close()
        self._server.stop()

    def shut_down(self):
        self.running = False
        self._stop_streaming()
        super().shut_down()

    def _convert_markers(self, ids, pos, img_timestamp, draw_img) -> list:
        ids = np.asarray(ids).reshape(-1)
        pos = np.asarray(pos, dtype=np.float64).reshape(-1, 2)

        n = min(len(ids), 50)
        pos = pos[:n]

        marker_ids = np.full(50, -1, dtype=int)
        positions = np.full((50, 2), np.nan)
        rs = np.full(50, np.nan)
        alphas = np.full(50, np.nan)

        marker_ids[:n] = ids[:n]
        positions[:n] = pos
        rs[:n] = np.linalg.norm(pos, axis=1)
        alphas[:n] = np.arctan2(pos[:, 1], pos[:, 0])

        return [
            img_timestamp,
            n,
            marker_ids.tolist(),
            rs.tolist(),
            alphas.tolist(),
            positions.tolist(),
            draw_img,
        ]

    def _publish_markers(self, ids, pos, img_timestamp, draw_img):
        topic_package = self._convert_markers(
            ids, pos, img_timestamp, draw_img
        )

        self.publish_to_topic(
            topic_name="marker_detections",
            msg=topic_package,
        )

    def _reset_extrinsic(self):
        self._camera_to_robot.R = np.identity(3)
        self._camera_to_robot.t = np.array([0,0,0])
        self._camera_to_robot.save_extrinsics()

    def _extract_camera_points(self):
        _,_, markers, _, _ = self._read_from_camera()

        count, ids, positions = self._camera_to_robot.extract_camera_points(markers=markers)

        ids = ids[:count]

        id_to_index = {id_: i for i, id_ in enumerate(ids)}

        indices = [id_to_index[id_] for id_ in self._camera_to_robot.IDS]

        return positions[indices]

    def _read_from_camera(self):
        messages = self.read_topic(
            topic_name="camera_capture",
            max_msgs=1,
            new_only=True,
        )

        if not messages:
            return None

        timestamp, frame, fps = messages[0]

        return timestamp, *self._acuro.detect(frame)
