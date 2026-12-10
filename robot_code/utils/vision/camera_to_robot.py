import yaml
import numpy as np
from main import MAIN_CONFIG_PATH


class CameraToRobot:
    def __init__(self) -> None:
        with open(MAIN_CONFIG_PATH, 'r') as stream:
            R = yaml.safe_load(stream)['camera']['camera_extrinsics']['R']
            t = yaml.safe_load(stream)['camera']['camera_extrinsics']['t']


        if R is None or t is None:
            raise Exception("'camera_extrinsics' is empty on the main_config.yaml")

        self.camera_extrinsics = np.zeros(shape=(4,4))
        self.camera_extrinsics[:3,:3] = R['data'].reshape((3,3))
        self.camera_extrinsics[:3,3] = t['data'].reshape((1,3))
        self.camera_extrinsics[3,3] = 1

    def __call__(self, camera_positions):
        positions = np.ones(shape=(4,camera_positions.shape[1]))
        positions[:3,:] = camera_positions
        positions = self.camera_extrinsics @ positions
        return positions[:3,:]
