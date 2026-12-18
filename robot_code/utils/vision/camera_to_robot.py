import numpy as np
from ruamel.yaml import YAML
import yaml
from main import MAIN_CONFIG_PATH


class CameraToRobot:
    Y_OFFSET = 21
    X_OFFSET = -1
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
    IDS = np.array([39, 42, 45, 48, 38, 41, 44, 47, 37,40,43,46])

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
        self.t = t

    def __call__(self, markers):
        ids, camera_positions, cov_camera = self._split_markers(markers)
        positions = self._get_positions(camera_positions)
        errors = self._get_errors(cov_camera)
        return ids, positions, errors

    def calibrate(self, camera_points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Calculate the optimal rigid transformation."""
        robot_points = self._get_robot_point_calibration()
        self._validate_points(robot_points, camera_points)
        # 1. Calculate centroids
        robot_mean = robot_points.mean(axis=0)
        camera_mean = camera_points.mean(axis=0)

        # 2. Center the points
        A = robot_points - robot_mean
        B = camera_points - camera_mean

        # 3. Calculate cross-covariance matrix
        H = A.T @ B

        if np.linalg.matrix_rank(H) < 2:
            raise ValueError("Degenerate point configuration.")

        # 4. Singular value decomposition
        U, _, Vt = np.linalg.svd(H)

        # 5. Calculate rotation
        R = Vt.T @ U.T

        # Prevent reflections
        if np.linalg.det(R) < 0:
            Vt[-1, :] *= -1
            R = Vt.T @ U.T

        # 6. Calculate translation
        t = camera_mean - R @ robot_mean

        return R, t

    def save_extrinsics(self):
        yaml = YAML()
        yaml.preserve_quotes = True

        with open(MAIN_CONFIG_PATH, "r") as stream:
            config = yaml.load(stream)

        extrinsics = config["camera"].setdefault("camera_extrinsics", {})

        extrinsics.setdefault("R", {}).update({
            "rows": 3,
            "cols": 3,
            "dt": "d",
            "data": self.R.tolist(),
        })

        extrinsics.setdefault("t", {}).update({
            "rows": 1,
            "cols": 3,
            "dt": "d",
            "data": self.t.tolist(),
        })

        with open(MAIN_CONFIG_PATH, "w") as stream:
            yaml.dump(config, stream)

    def _split_markers(self, markers):
        ids = [a["id"] for a in markers]
        pos = [a["position"] for a in markers]
        cov = [a["covariance"] for a in markers]
        return np.array(ids), np.array(pos).T, np.array(cov)

    def _get_positions(self, camera_positions, is_3d = False):
        positions = np.ones(shape=(4, camera_positions.shape[1]))
        positions[:3, :] = camera_positions
        positions = self.camera_extrinsics @ positions
        if is_3d:
            return positions[:3, :].T
        else:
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

    def _validate_points(self,robot_points,camera_points):
        if (
            robot_points.shape != camera_points.shape
            or robot_points.ndim != 2
            or robot_points.shape[1] != 3
            or len(robot_points) < 3
        ):
            raise ValueError("Expected matching (N, 3) arrays with N >= 3.")

        if not (
            np.isfinite(robot_points).all()
            and np.isfinite(camera_points).all()
        ):
            raise ValueError("Points must be finite.")

    def _get_robot_point_calibration(self):
        offset = np.array([self.X_OFFSET,self.Y_OFFSET,0],dtype=float)
        return self.POSITIONS_CENTER + offset

    def extract_camera_points(self, markers):
        ids, camera_positions, _ = self._split_markers(markers)
        positions = self._get_positions(camera_positions,is_3d=True)
        return len(ids), ids, positions
