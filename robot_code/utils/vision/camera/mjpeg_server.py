import threading

from flask import Flask, Response
from werkzeug.serving import make_server

from .frame_buffer import FrameBuffer


class MJPEGServer:
    def __init__(self, buffer: FrameBuffer, host="0.0.0.0", port=8080):
        self._buffer = buffer
        self._host = host
        self._port = port

        self._app = Flask(__name__)
        self._server = None
        self._thread = None

        self._app.add_url_rule(
            "/video",
            "video",
            self._video_feed,
        )

    def _video_feed(self):
        return Response(
            self._generate_frames(),
            mimetype="multipart/x-mixed-replace; boundary=frame",
        )

    def _generate_frames(self):
        last_id = 0

        while True:
            result = self._buffer.wait_next(last_id)

            if result is None:
                break

            last_id, frame = result

            yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame + b"\r\n")

    def start(self):
        self._server = make_server(
            self._host,
            self._port,
            self._app,
            threaded=True,
        )

        self._thread = threading.Thread(
            target=self._server.serve_forever,
            daemon=True,
        )

        self._thread.start()

    def stop(self):
        if self._server is None:
            return

        self._server.shutdown()
        self._server.server_close()
        self._thread.join()

        self._server = None
        self._thread = None
