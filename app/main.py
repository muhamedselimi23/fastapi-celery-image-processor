import io
import os
import uuid

from celery.result import AsyncResult
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from PIL import Image

from app.celery_app import celery_app
from app.tasks import RESULT_DIR, UPLOAD_DIR, process_image

app = FastAPI(title="Async Image Processing Platform")
OPERATIONS = {"grayscale", "thumbnail", "resize", "blur"}
MAX_BYTES = 10 * 1024 * 1024


@app.post("/jobs", status_code=202)
async def create_job(file: UploadFile = File(...), operation: str = Form("grayscale")):
    if operation not in OPERATIONS:
        raise HTTPException(400, f"operation must be one of {sorted(OPERATIONS)}")

    data = await file.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "file too large (max 10 MB)")
    try:
        img = Image.open(io.BytesIO(data))
        img.verify()                      # reject non-images before queueing
        ext = (img.format or "png").lower()
    except Exception:
        raise HTTPException(400, "not a valid image")

    job_id = str(uuid.uuid4())
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    with open(f"{UPLOAD_DIR}/{job_id}.{ext}", "wb") as f:
        f.write(data)

    # Enqueue and return immediately. The API does NOT process the image.
    process_image.apply_async(args=[job_id, operation], task_id=job_id)
    return {"job_id": job_id, "status": "PENDING"}


@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    res = AsyncResult(job_id, app=celery_app)
    body = {"job_id": job_id, "status": res.state}
    if res.state == "SUCCESS":
        body.update(res.result)
        body["result_url"] = f"/jobs/{job_id}/result"
    elif res.state == "FAILURE":
        body["error"] = str(res.result)
    return body


@app.get("/jobs/{job_id}/result")
def get_result(job_id: str):
    path = f"{RESULT_DIR}/{job_id}.png"
    if not os.path.exists(path):
        raise HTTPException(404, "result not ready")
    return FileResponse(path, media_type="image/png")
