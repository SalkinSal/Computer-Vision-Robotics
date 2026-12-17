import numpy as np


class KabshCalibrator:
    def __init__(self):
        pass





    def transform(self, points: np.ndarray) -> np.ndarray:
        """Transform robot coordinates into camera coordinates."""
        return np.asarray(points) @ self.R.T + self.t

    def inverse_transform(self, points: np.ndarray) -> np.ndarray:
        """Transform camera coordinates into robot coordinates."""
        return (np.asarray(points) - self.t) @ self.R

    def rmse(self) -> float:
        """Root mean squared Euclidean calibration error."""
        residuals = self.transform(self.robot_points) - self.camera_points
        return float(np.sqrt(np.mean(np.sum(residuals**2, axis=1))))

    @property
    def T(self) -> np.ndarray:
        """Homogeneous transformation matrix."""
        T = np.eye(4)
        T[:3, :3] = self.R
        T[:3, 3] = self.t
        return T
