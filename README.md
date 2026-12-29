# Async Image Processing Platform

An image processing API that queues work and returns immediately, while separate workers do the processing in the background.

Built with FastAPI, Celery, Redis, Pillow, Flower and Docker Compose.

## How it works

```mermaid
flowchart LR
    C[Client] -->|upload| A[FastAPI]
    A -->|job| R[(Redis)]
    R --> W[Celery workers]
    W -->|status| R
    A --- V[(Shared volume)]
    W --- V
```

1. `POST /jobs` validates the image, saves it, queues a job and returns `202` with a `job_id`.
2. A worker picks up the job and writes the result to the shared volume.
3. The client polls `GET /jobs/{job_id}`, then downloads from `GET /jobs/{job_id}/result`.

## Run it

```bash
docker compose up --build --scale worker=3
```

- API docs: http://localhost:8000/docs
- Flower dashboard: http://localhost:5555

## Try it

```bash
curl -F "file=@photo.jpg" -F "operation=thumbnail" http://localhost:8000/jobs
curl http://localhost:8000/jobs/JOB_ID
curl -o result.png http://localhost:8000/jobs/JOB_ID/result
```

Operations: `grayscale` (default), `thumbnail` (fits within 128x128), `resize` (half size), `blur`. Maximum upload size is 10 MB.

## More commands

Change the number of workers while the app is running (use a second terminal):

```bash
docker compose up -d --scale worker=5
```

To try other operations (`blur`, `resize`, `grayscale`, `thumbnail`), use the API docs at http://localhost:8000/docs.

Stop everything:

```bash
docker compose down
```

## Load test

```bash
pip install requests pillow
python loadtest.py 50
```

It reports throughput and how many jobs each worker handled. Docker Compose sets a 1 second `SIMULATED_DELAY` per job to mimic heavy processing, so that the effect of adding workers is visible.

## Design choices

- One job per worker at a time (`prefetch_multiplier=1`, `concurrency=1`) for fair distribution.
- Failed tasks are retried up to 3 times with exponential backoff.
- Tasks write to a fixed output path, so running one twice is safe.

## Limitations

- Recovery from a crashed worker is not tested. Late acknowledgement is on, but redelivery with Redis can be delayed (1 hour by default), and a killed child process needs `task_reject_on_worker_lost`.
- Local volume storage instead of object storage such as S3.
- No authentication or cleanup of old files.
- Unknown job IDs show as `PENDING`.
