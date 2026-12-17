
import cv2
from matplotlib import pyplot as plt
import numpy as np

from cv2 import aruco
from nodes.node import Node

class MarkerNode(Node):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Platzhalter-Dictionary — passt ihr an, sobald klar ist, welches euer Kurs vorgibt
        self.dictionary = aruco.getPredefinedDictionary(aruco.DICT_4X4_50)
        self.detector = aruco.ArucoDetector(self.dictionary)

    def run_step(self):
        msgs = self.read_topic(
            topic_name="camera_capture",
            max_msgs=1,
            new_only=True)
        if msgs is None:
            return

        timestamp, frame, cam_fps = msgs[0]

        corners, ids, rejected = self.detector.detectMarkers(frame)

        if ids is not None:
            print("Gefundene Marker-IDs:", ids.flatten())
        else:
            print("Keine Marker gefunden")
        
        
        
    def mark_detectors(self, img: np.ndarray) -> np.ndarray:
            """Return a copy of the image with marker outlines, IDs, and axes.
    
            If ``undistort=True``, the returned annotated image is undistorted.
            The original image is never modified.
            """
            frame, markers, camera_matrix, distortion = self._detect(img)
            annotated = (
                cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
                if frame.ndim == 2
                else frame.copy()
            )
    
            for marker in markers:
                cv2.aruco.drawDetectedMarkers(
                    annotated,
                    [marker["corners"].reshape(1, 4, 2)],
                    np.array([[marker["id"]]], dtype=np.int32),
                )
                cv2.drawFrameAxes(
                    annotated,
                    camera_matrix,
                    distortion,
                    marker["rotation"].reshape(3, 1),
                    marker["position"].reshape(3, 1),
                    self.marker_size * 0.5,
                )
            return annotated
