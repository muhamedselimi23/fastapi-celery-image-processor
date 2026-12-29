import glob
import os
import socket
import time

from PIL import Image, ImageFilter, ImageOps

from app.celery_app import celery_app

UPLOAD_DIR = "/data/uploads"
RESULT_DIR = "/data/results"
DELAY = float(os.getenv("SIMULATED_DELAY", "0"))


def apply_operation(img: Image.Image, operation: str) -> Image.Image:
    if operation == "grayscale":
        return ImageOps.grayscale(img)
    if operation == "thumbnail":
        img = img.copy()
        img.thumbnail((128, 128))
        return img
    if operation == "resize":
        return img.resize((img.width // 2, img.height // 2))
    if operation == "blur":
        return img.filter(ImageFilter.GaussianBlur(5))
    raise ValueError(f"unknown operation: {operation}")


@celery_app.task(
    bind=True,
    autoretry_for=(Exception,),   # any failure -> retry
    retry_backoff=True,           # wait 1s, 2s, 4s... between attempts
    retry_kwargs={"max_retries": 3},
)
def process_image(self, job_id: str, operation: str) -> dict:
    # Idempotent: reads the same input, writes to a fixed output path.
    # Running it twice (e.g. after a crash) gives the same result.
    src = glob.glob(f"{UPLOAD_DIR}/{job_id}.*")[0]
    os.makedirs(RESULT_DIR, exist_ok=True)
    out = f"{RESULT_DIR}/{job_id}.png"

    time.sleep(DELAY)  # simulate heavy processing

    with Image.open(src) as img:
        result = apply_operation(img.convert("RGB"), operation)
        result.save(out, "PNG")

    return {"operation": operation, "worker": socket.gethostname()}
