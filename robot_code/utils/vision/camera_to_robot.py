import numpy as np
import yaml
from main import MAIN_CONFIG_PATH


class CameraToRobot:
    OFFSET = 10
    POSITIONS_CENTER = np.array([
        [-10.5,6.5,0],
        [-3.5,6.5,0],
        [3.5,6.5,0],
        [10.5,6.5,0],
        [-10.5,0,0],
        [-3.5,0,0],
        [3.5,0,0],
        [10.5,0,0],
        [-10.5,-6.5,0],
        [-3.5,-6.5,0],
        [3.5,-6.5,0],
        [10.5,-6.5,0],
    ])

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

    def __call__(self, markers):
        camera_positions = self._extract_camera_postions(markers)
        positions = np.ones(shape=(4, camera_positions.shape[1]))
        positions[:3, :] = camera_positions
        positions = self.camera_extrinsics @ positions
        return positions[:3, :]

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

    def _extract_camera_postions(self,markers):
        return markers
