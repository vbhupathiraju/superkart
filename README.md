# SuperKart sales prediction

An end-to-end machine learning coursework project for estimating product-store sales revenue. It includes exploratory analysis, feature preparation, model comparison and tuning, and a Flask API with a Streamlit interface.

The notebook and its HTML export contain the saved analysis and successful deployment results. The demo Codespace was deleted after validation; create a new Codespace to run the application again. Forwarded URLs recorded in the notebook belong to the previous deployment.

## Results

The tuned Random Forest was selected using five-fold cross-validation on the training set, before evaluating the held-out test set.

| Candidate | Cross-validation RMSE |
| --- | ---: |
| Random Forest, tuned | 281.18 |
| XGBoost, tuned | 284.25 |
| Random Forest, baseline | 286.52 |
| XGBoost, baseline | 310.05 |
| Gradient Boosting, baseline | 315.22 |

| Selected model: held-out test metric | Value |
| --- | ---: |
| RMSE | 277.18 |
| MAE | 107.71 |
| R² | 0.933 |
| MAPE | 3.92% |

Single-product and ten-record batch predictions were verified through both the Streamlit interface and direct notebook API requests. The serialized pipeline contains the fitted encoder and Random Forest; the application does not need to retrain it.

## Project files

- `Full_Code_Notebook_SuperKart.ipynb`: completed notebook with saved outputs and business recommendations.
- `Full_Code_Notebook_SuperKart.html`: HTML export for reviewing the notebook without running Python.
- `data/SuperKart.csv`: source dataset, with 8,763 rows and 12 columns.
- `data/Batch_Data_SuperKart.csv`: supplied ten-record batch inference sample.
- `backend_files/`: Flask application, model, pinned dependencies, and Dockerfile.
- `frontend_files/`: Streamlit application, downloadable sample CSV, pinned dependencies, and Dockerfile.
- `model_metadata.json`: model type, feature schema, package versions, and feature definitions.

## How the application connects

```text
Browser -> Streamlit frontend (:8501)
                  |
                  | JSON record or uploaded CSV, over the Docker network
                  v
           Flask backend (:7860) -> fitted encoder -> Random Forest
                  |
                  +-> prediction response -> Streamlit -> browser

Local notebook -> Codespace forwarded backend URL -> Flask backend
```

GitHub stores the deployment files. The Codespace runs both Docker containers. Uploaded prediction data is processed in memory; the application does not save it to the repository or a database.

## Reproduce the analysis

Use Python 3.11 and run the notebook's dependency-installation cell. Restart the kernel when installation succeeds, then run the analysis cells in order. Dataset loading supports running from this project directory or the original coursework workspace root.

The notebook includes file-generation and GitHub-upload cells. Run those only when regenerating or publishing deployment files. The upload cell prompts for a GitHub PAT without displaying or saving it. The model and deployment files already included here can be used without rerunning training or the upload cell.

## Run in GitHub Codespaces

1. Open **Code > Codespaces > Create codespace on main** in this repository.
2. In the Codespace terminal, create the network:

   ```bash
   docker network create superkart-network
   ```

3. Build and start the backend:

   ```bash
   docker build -t superkart-backend ./backend_files
   docker run -d --name superkart-backend --network superkart-network -p 7860:7860 superkart-backend
   ```

4. Check the backend:

   ```bash
   curl --fail http://localhost:7860/
   ```

   The response should contain `"status":"ok"`. If it is still starting, wait briefly and retry. For errors, inspect `docker logs superkart-backend`.

5. Build and start the frontend:

   ```bash
   docker build -t superkart-frontend ./frontend_files
   docker run -d --name superkart-frontend --network superkart-network -p 8501:8501 -e BACKEND_URL=http://superkart-backend:7860 superkart-frontend
   ```

6. In the **Ports** panel, open **8501** in the browser. The frontend can remain private. Try a single prediction and upload the sample CSV for batch predictions.
7. For requests from the local notebook, set backend port **7860** visibility to **Public**. Copy its HTTPS forwarded URL into `model_root_url` in the notebook, without a trailing slash, and run the online and batch inference cells. The frontend uses the internal Docker address and does not need that public URL.

To reuse existing containers, use `docker start superkart-backend superkart-frontend`. Before repeating the `docker run` commands, remove any stopped containers with the same names using `docker container rm superkart-frontend superkart-backend`.

Save and push any changes before deleting the Codespace. Deleting it removes its local files, images, and containers; the repository remains available for a new deployment.

## API and inputs

- `GET /`: health check.
- `POST /v1/predict`: one JSON product record; returns `{"prediction": <sales>}`.
- `POST /v1/predictbatch`: CSV multipart upload in field `file`; returns predictions keyed by zero-based row position.

Use the ten engineered features listed in `model_metadata.json`. Store age is **2025 minus establishment year**. `Product_Allocated_Area` is a ratio from 0 to 1. Preserve the product-category definitions used in training. The pipeline handles categorical encoding; do not encode inputs again. The app accepts requests up to 5 MB.

## Business interpretation and limits

Use estimates to support store-level assortment and revenue reviews, with human review for unusual inputs. Pricing and display-space changes need controlled business trials; observed associations do not establish causal effects.

The data covers four stores and has no dated sales history or explicit reporting-period labels. A random row holdout does not establish next-quarter accuracy or performance at new stores. Predictions estimate revenue, not unit demand or profit. Inventory quantities require unit-sales, lead-time, and stock data. Collect dated actuals and evaluate chronologically before using this as an operational next-quarter forecast.

## Credentials

Keep PATs, `.env` files, and virtual environments out of the repository. The deployed application does not require a GitHub PAT. The local `.gitignore` excludes common environment and cache files.
