# SuperKart sales prediction

Flask prediction API and Streamlit interface, deployed as two Docker containers in GitHub Codespaces.
The fitted model is included; retraining is not required to start the application.

## Where we are stopping today

Deployment files are prepared. Create the Codespace and run the commands below together in the next session.
No Codespace or hosted service is started by the notebook's file-generation cells.

## Next session: Codespace setup and deployment

1. In this repository, open **Code > Codespaces > Create codespace on main**.
2. In the Codespace terminal, create a network:

   ```bash
   docker network create superkart-network
   ```

3. Build and start the backend:

   ```bash
   docker build -t superkart-backend ./backend_files
   docker run -d --name superkart-backend --network superkart-network -p 7860:7860 superkart-backend
   ```

4. Check the backend before starting the frontend:

   ```bash
   curl --fail http://localhost:7860/
   ```

   The response should contain `"status":"ok"`. If it is still starting, wait briefly and retry.
   For errors, inspect `docker logs superkart-backend`.

5. Build and start the frontend:

   ```bash
   docker build -t superkart-frontend ./frontend_files
   docker run -d --name superkart-frontend --network superkart-network -p 8501:8501 -e BACKEND_URL=http://superkart-backend:7860 superkart-frontend
   ```

6. In the **Ports** panel, open port **8501** in the browser. The frontend can remain private.
   Try a single prediction and upload the sample CSV for a batch prediction.
7. Set backend port **7860** visibility to **Public** for the local notebook's HTTP requests.
   Copy its HTTPS forwarded URL into `model_root_url` in the notebook, without a trailing slash.
   Run the online and batch inference cells. The frontend uses the internal Docker address;
   it does not need the public forwarded URL.
8. When finished, stop both containers with `docker stop superkart-frontend superkart-backend`,
   then stop the Codespace from GitHub to stop consuming compute time.
   To repeat the `docker run` commands later, first remove the stopped containers with
   `docker container rm superkart-frontend superkart-backend`, or use `docker start` to reuse them.

## API

- `GET /`: health check.
- `POST /v1/predict`: one JSON product record; returns `{"prediction": <sales>}`.
- `POST /v1/predictbatch`: CSV multipart upload in field `file`; returns predictions keyed by zero-based row position.

The frontend includes `frontend_files/sample_batch.csv` as a downloadable example.
The model accepts the ten engineered features listed in `model_metadata.json`.
Store age uses **2025 minus establishment year**, consistently with training.
`Product_Allocated_Area` is a ratio from 0 to 1, not a percentage from 0 to 100.
The pipeline includes categorical encoding; do not encode inputs again.
Model dependency versions are recorded in `backend_files/requirements.txt`.

## Credentials

A GitHub PAT is needed only for the notebook's upload cell. Enter it in the hidden prompt.
Do not put it in these files, notebook source, saved outputs, or Docker build arguments.
The deployed app does not need a GitHub PAT.
