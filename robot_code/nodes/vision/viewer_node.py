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
        messages = self.read_topic(
            topic_name="camera_capture",
            max_msgs=1,
            new_only=True,
        )

        if not messages:
            return

        timestamp, frame, fps = messages[0]
        frame, markers, camera_matrix, distortion = self._acuro.detect(frame)
        ids, pos, errors = self._camera_to_robot(markers)
        self._publish_markers(ids, pos, errors)
        frame = self._acuro.mark_detectors(frame, markers, camera_matrix, distortion)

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

    def _convert_markers(self, ids, pos, errors) -> np.ndarray:
        dtype = np.dtype(
            [
                ("count", "int"),
                ("ids", "int", (550,)),
                ("positions", "float64", (550, 2)),
                ("errors", "float64", (550, 3)),
            ]
        )
        n = len(ids)
        result = np.zeros(1, dtype=dtype)
        result["count"][0] = n
        result["ids"].fill(-1)
        result["errors"].fill(np.nan)

        result["ids"][0, :n] = ids
        result["positions"][0, :n] = pos
        result["errors"][0, :n] = errors

        return [
            result["count"][0].item(),
            result["ids"][0].tolist(),
            result["positions"][0].tolist(),
            result["errors"][0].tolist(),
        ]

    def _publish_markers(self, ids, pos, errors):

        topic_package = self._convert_markers(ids, pos, errors)

        self.publish_to_topic(topic_name="landmark_poses", msg=topic_package)

    def _reset_extrinsic(self):
        self._camera_to_robot.R = np.identity(3)
        self._camera_to_robot.t = np.array([0,0,0])
        self._camera_to_robot.save_extrinsics()

    def _extract_camera_points(self):
        messages = self.read_topic(
            topic_name="landmark_poses",
            max_msgs=1,
            new_only=True,
        )

        _, count, ids, positions, _ = messages[0]
        if count < 12:
            print(f"count = {count}")
            raise Exception("Not enought points seen")

        ids = ids[:count]

        id_to_index = {id_: i for i, id_ in enumerate(ids)}

        indices = [id_to_index[id_] for id_ in self._camera_to_robot.IDS]

        return positions[indices]
