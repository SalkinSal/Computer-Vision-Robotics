import numpy as np
import yaml
from main import MAIN_CONFIG_PATH


class CameraToRobot:
    OFFSET = 10
    POSITIONS_CENTER = np.array(
        [
            [-10.5, 6.5, 0],
            [-3.5, 6.5, 0],
            [3.5, 6.5, 0],
            [10.5, 6.5, 0],
            [-10.5, 0, 0],
            [-3.5, 0, 0],
            [3.5, 0, 0],
            [10.5, 0, 0],
            [-10.5, -6.5, 0],
            [-3.5, -6.5, 0],
            [3.5, -6.5, 0],
            [10.5, -6.5, 0],
        ]
    )

    def __init__(self) -> None:
        with open(MAIN_CONFIG_PATH, "r") as stream:
            camera_conf = yaml.safe_load(stream)["camera"]["camera_extrinsics"]
            R = camera_conf["R"]["data"]
            R = np.array(R).reshape((3, 3))
            t = camera_conf["t"]["data"]
            t = np.array(t).reshape((1, 3))

        if R is None or t is None:
            raise Exception("'camera_extrinsics' is empty on the main_config.yaml")

        self.camera_extrinsics = np.zeros(shape=(4, 4))
        self.camera_extrinsics[:3, :3] = R
        self.camera_extrinsics[:3, 3] = t
        self.camera_extrinsics[3, 3] = 1
        self.R = R

    def __call__(self, markers):
        ids, camera_positions, cov_camera = self._split_markers(markers)
        positions = self._get_positions(camera_positions)
        errors = self._get_errors(cov_camera)
        return ids, positions, errors

    def calibrate(self):
        pass

    def save_extrinsics(self):
        with open(MAIN_CONFIG_PATH, "r") as stream:
            config = yaml.safe_load(stream)

        R = self.camera_extrinsics[:3, :3]
        t = self.camera_extrinsics[:3, 3]
        config_extr = {
            "R": {"rows": 3, "cols": 3, "dt": "d", "data": R.tolist()},
            "t": {"rows": 1, "cols": 3, "dt": "d", "data": t.tolist()},
        }
        config["camera_extrinsics"] = config_extr

        with open(MAIN_CONFIG_PATH, "w") as stream:
            yaml.safe_dump(config, stream, sort_keys=False)

    def _split_markers(self, markers):
        ids = [a["id"] for a in markers]
        pos = [a["position"] for a in markers]
        cov = [a["covariance"] for a in markers]
        return np.array(ids), np.array(pos).T, np.array(cov)

    def _get_positions(self, camera_positions):
        positions = np.ones(shape=(4, camera_positions.shape[1]))
        positions[:3, :] = camera_positions
        positions = self.camera_extrinsics @ positions
        return positions[:2, :].T

    def _get_errors(self, cov_camera):
        errors = []
        for cov in cov_camera:
            cov_robot = self.R @ cov @ self.R.T
            errors.append(
                [
                    cov_robot[0, 0],
                    cov_robot[0, 1],
                    cov_robot[1, 1],
                ]
            )
        return np.array(errors)
