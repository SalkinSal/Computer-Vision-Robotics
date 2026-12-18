import numpy as np

from nodes.node import Node
from utils.print_utils import print_locked as print, configure_printing

class TestCalibrationInRotationNode(Node):

    ROTATION_ANGLE = np.deg2rad(5)

    def __init__(
        self,
        read_landmark_poses,
        rotate_robot,
        *args,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)

        self.read_landmark_poses = read_landmark_poses
        self.rotate_robot = rotate_robot

        self.positions_before = {}
        self.positions_after = {}

        self.distances_before = {}
        self.distances_after = {}

        self.rotation_axis = None
        self.deviation_radius = None

    def capture_landmarks(self):
        data = np.asarray(
            self.read_landmark_poses()
        ).reshape(-1)[0]

        count = int(data["count"])

        positions = {
            int(marker_id): np.array(position, dtype=float)
            for marker_id, position in zip(
                data["ids"][:count],
                data["positions"][:count],
            )
            if np.all(np.isfinite(position))
        }

        distances = {
            marker_id: np.linalg.norm(position)
            for marker_id, position in positions.items()
        }

        return positions, distances

    @staticmethod
    def rotation_matrix(theta):
        c = np.cos(theta)
        s = np.sin(theta)

        return np.array([
            [c, -s],
            [s,  c],
        ])

    def estimate_rotation_axis(self, theta):
        common_ids = sorted(
            self.positions_before.keys()
            & self.positions_after.keys()
        )

        if not common_ids:
            raise RuntimeError("No common landmarks detected.")

        R = self.rotation_matrix(theta)

        translations = np.array([
            self.positions_before[i]
            - R @ self.positions_after[i]
            for i in common_ids
        ])

        translation = translations.mean(axis=0)

        self.rotation_axis = np.linalg.solve(
            np.eye(2) - R,
            translation,
        )

        self.deviation_radius = np.linalg.norm(
            self.rotation_axis
        )

        return common_ids

    def run(self):
        # 1. Capture initial landmark positions
        (
            self.positions_before,
            self.distances_before,
        ) = self.capture_landmarks()

        # 2. Rotate the robot and wait until it stops
        actual_angle = self.rotate_robot(self.ROTATION_ANGLE)

        theta = (
            self.ROTATION_ANGLE
            if actual_angle is None
            else actual_angle
        )

        (
            self.positions_after,
            self.distances_after,
        ) = self.capture_landmarks()

        # 3. Estimate rotation axis
        common_ids = self.estimate_rotation_axis(theta)

        # 4. Print results
        for marker_id in common_ids:
            d1 = self.distances_before[marker_id]
            d2 = self.distances_after[marker_id]

            print(
                f"Landmark {marker_id}: "
                f"before={d1:.4f} m, "
                f"after={d2:.4f} m, "
                f"delta={d2 - d1:+.4f} m"
            )

        print(f"Landmarks used: {len(common_ids)}")
        print(f"Rotation axis: {self.rotation_axis} m")
        print(f"Deviation radius: {self.deviation_radius:.6f} m")

    def run_step(self):
        return super().run_step()
