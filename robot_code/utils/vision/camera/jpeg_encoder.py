import cv2


class JPEGEncoder:
    def __init__(self, quality: int = 80):
        self._quality = quality

    def encode(self, frame) -> bytes | None:
        success, encoded = cv2.imencode(
            ".jpg",
            frame,
            [cv2.IMWRITE_JPEG_QUALITY, self._quality],
        )

        return encoded.tobytes() if success else None
