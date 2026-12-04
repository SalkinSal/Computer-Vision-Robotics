import cv2
import threading

from flask import Flask, Response
from werkzeug.serving import make_server
from nodes.node import Node


class ViewerNode(Node):
    def __init__(
        self,
        name,
        main_config,
        node_config,
        own_queue,
        sys_queue,
        send_queues,
        topic_configs,
    ):
        super().__init__(
            name=name,
            main_config=main_config,
            node_config=node_config,
            own_queue=own_queue,
            sys_queue=sys_queue,
            send_queues=send_queues,
            topic_configs=topic_configs,
        )

        self.app = Flask(__name__)
        self.latest_frame = None
        self.frame_id = 0
        self.frame_condition = threading.Condition()
        self.server = None
        self.server_thread = None

        self.app.add_url_rule(
            "/video",
            "video",
            self.video_feed,
        )

    def video_feed(self):
        return Response(
            self.generate_frames(),
            mimetype="multipart/x-mixed-replace; boundary=frame",
        )

    def generate_frames(self):
        last_id = -1

        while self.running:
            with self.frame_condition:
                self.frame_condition.wait_for(
                    lambda: (
                        self.frame_id != last_id
                        or not self.running
                    ),
                    timeout=1.0,
                )

                if not self.running:
                    break

                frame = self.latest_frame
                last_id = self.frame_id

            if frame is None:
                continue

            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n"
                + frame
                + b"\r\n"
            )

    def run_step(self):
        messages = self.read_topic(
            topic_name="camera_capture",
            max_msgs=1,
            new_only=True,
        )

        if messages is None:
            return

        timestamp, frame, fps = messages[0]

        success, encoded = cv2.imencode(
            ".jpg",
            frame,
            [cv2.IMWRITE_JPEG_QUALITY, 80],
        )

        if success:
            with self.frame_condition:
                self.latest_frame = encoded.tobytes()
                self.frame_id += 1
                self.frame_condition.notify_all()

    def run(self):
        self.running = True

        self.server = make_server(
            "0.0.0.0",
            8080,
            self.app,
            threaded=True,
        )

        self.server_thread = threading.Thread(
            target=self.server.serve_forever,
            daemon=True,
        )
        self.server_thread.start()

        super().run()

    def shut_down(self):
        self.running = False

        with self.frame_condition:
            self.frame_condition.notify_all()

        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
            self.server_thread.join()

        super().shut_down()
