from cv2 import aruco
from flask import Flask, Response
from nodes.node import Node
import threading


class VisionNode(Node):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.latest_frame = None
        self.app = Flask(__name__)

        @self.app.route('/')
        def video_feed():
            return Response(self.generate(), mimetype='multipart/x-mixed-replace; boundary=frame')

        self.server_thread = threading.Thread(target=self.run_server, daemon=True)
        self.server_thread.start()

    def run_server(self):
        self.app.run(host='0.0.0.0', port=8080)

    def generate(self):
        while True:
            if self.latest_frame is not None:
                ret, jpeg = cv2.imencode('.jpg', self.latest_frame)
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n\r\n')


    def detect_aruco_markers(self,frame):
        #camera_matrix = np.array(camera_intrinsics["camera_matrix"]["data"]).reshape((3,3))
        #distortion_coefficients = np.array(camera_intrinsics["distortion_coefficients"]["data"])
        camera_matrix= [[635.93,0.0,444.27],[0.0,634.263,256.835],[0.0,0.0,1.0]]
        distortion_coefficients=[-0.372403, 0.157163,-0.00424357,-0.00231644, -0.0522724]
        img_undistorted = cv2.undistort(frame,camera_matrix,distortion_coefficients)
        
        #Set up for aruco detector
        
        aruco_dict = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_ARUCO_ORIGINAL)
        aruco_params = cv2.aruco.DetectorParameters()
        detector = cv2.aruco.ArucoDetector(aruco_dict, aruco_params)
        
        # detect markers
        
        marker_corners, marker_ids, rejected = detector.detectMarkers(img_undistorted)

        return  marker_corners, marker_ids

    def sort_markers(self,frame):
        marker_corners, marker_ids= self.detect_aruco_markers(frame)
        block_found=[]
        if marker:
            centers=3
        if small_id not in centers or large_id not in centers:
            return


    """
    
    
    def get_block_pair(self, marker_id):
    
    Returns (color, small_id, large_id) if the ID belongs to a block pair, else None.
    if 421 <= marker_id <= 450:
        color = "red"
    elif 521 <= marker_id <= 550:
        color = "blue"
    else:
        return None
    small_id = marker_id if marker_id % 2 == 1 else marker_id - 1   # odd = smaller ID
    return color, small_id, small_id + 1


def detect_blocks(self, frame):
    marker_corners, marker_ids = self.detect_aruco_markers(frame)
    blocks = []
    if marker_ids is None:
        return blocks

    # ID -> marker center in pixels
    centers = {int(mid): mc[0].mean(axis=0)
               for mc, mid in zip(marker_corners, marker_ids.ravel())}

    seen_pairs = set()
    for mid in centers:
        pair = self.get_block_pair(mid)
        if pair is None:
            continue                      # border, obstacle, gate or unused marker
        color, small_id, large_id = pair

        if (small_id, large_id) in seen_pairs:
            continue                      # pair already handled
        if small_id not in centers or large_id not in centers:
            continue                      # only one marker of the pair visible
        seen_pairs.add((small_id, large_id))

        p_small = centers[small_id]
        p_large = centers[large_id]
        direction = p_large - p_small     # points toward the block

        blocks.append({
            "color": color,
            "marker_ids": (small_id, large_id),
            "marker_small": p_small,
            "marker_large": p_large,
            "direction": direction / np.linalg.norm(direction),
        })

    return blocks
    
    
    
    def detect_blocks(self, frame):
        marker_corners, marker_ids = self.detect_aruco_markers(frame)

        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        H, W = hsv.shape[:2]
        block_colors = {}
        sample_points = {}

        if marker_ids is None:
            return block_colors, sample_points

        for mc, mid in zip(marker_corners, marker_ids.ravel()):
            c = mc[0]
            center = c.mean(axis=0)
            up = ((c[0] + c[1]) / 2) - ((c[2] + c[3]) / 2)
            px, py = (center + 1.0 * up).astype(int)

            if not (5 <= px < W - 5 and 5 <= py < H - 5):
                continue

            patch = hsv[py-5:py+5, px-5:px+5].reshape(-1, 3)
            h, s, v = np.median(patch, axis=0)

            block_colors[int(mid)] = self.classify_hue(h, s, v)   # or classify_hue(...) if outside the class
            sample_points[int(mid)] = (px, py)

        return block_colors, sample_points
"""
    def run_step(self):
        msgs = self.read_topic(topic_name="camera_capture", max_msgs=1, new_only=True)
        if msgs is None:
            return
        timestamp, frame, cam_fps = msgs[0]
        self.latest_frame = frame

    # NEU: ArUco-Erkennung
        #corners, ids, rejected = self.detector.detectMarkers(frame)
        if ids is not None:
            self.publish_to_topic(
                topic_name="marker_detections",
                msg=(len(ids), ids.flatten().tolist(), corners),
                pad_arrays=True
            )

