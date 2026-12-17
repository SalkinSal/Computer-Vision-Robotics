import threading


class FrameBuffer:
    def __init__(self):
        self._frame = None
        self._frame_id = 0
        self._condition = threading.Condition()
        self._closed = False

    def update(self, frame: bytes):
        with self._condition:
            if self._closed:
                return

            self._frame = frame
            self._frame_id += 1
            self._condition.notify_all()

    def wait_next(self, last_id: int):
        with self._condition:
            self._condition.wait_for(
                lambda: self._frame_id != last_id or self._closed
            )

            if self._closed:
                return None

            return self._frame_id, self._frame

    def close(self):
        with self._condition:
            self._closed = True
            self._condition.notify_all()
