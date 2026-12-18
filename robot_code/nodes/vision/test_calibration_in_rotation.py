import numpy as np

from nodes.node import Node
from utils.print_utils import print_locked as print, configure_printing

class TestCalibrationInRotationNode(Node):

    ROTATION_ANGLE = np.deg2rad(5)

    def __init__(self, rotate_robot, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._rotate_robot = rotate_robot

    def run_step(self):
        pass

    def display_info(self):
        messages = self.read_topic(
            topic_name="marker_detections",
            max_msgs=1,
            new_only=True,
        )

        if not messages:
            return

        _, _, count, ids, _, _, landmark_positions, _ = messages[0]

        for marker_id, (x, y) in zip(ids[:count], landmark_positions[:count]):
            print(f'"{marker_id}": ({x:.3f}, {y:.3f})')
