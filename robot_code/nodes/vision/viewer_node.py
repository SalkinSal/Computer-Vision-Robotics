from nodes.node import Node

from utils.vision.camera.frame_buffer import FrameBuffer
from utils.vision.camera.jpeg_encoder import JPEGEncoder
from utils.vision.camera.mjpeg_server import MJPEGServer
from utils.vision.acuro_detector_util import AcuroDetectorUtil


class ViewerNode(Node):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._acuro = AcuroDetectorUtil(marker_size=5)
        self._buffer = FrameBuffer()
        self._encoder = JPEGEncoder(quality=80)
        self._server = MJPEGServer(self._buffer)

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
        self._publish_markers(markers=markers)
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

    def _stop_streaming(self):
        self._buffer.close()
        self._server.stop()

    def shut_down(self):
        self.running = False
        self._stop_streaming()
        super().shut_down()

    def _publish_markers(self,markers):
        pass
