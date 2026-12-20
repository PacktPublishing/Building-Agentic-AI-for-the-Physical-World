# Industrial Pump Anomaly Detection

This folder contains the notebook used to train the pump anomaly model and the FastAPI service used to serve it.

## What is here

- `industrial-pump-sound-classification-sklearn.ipynb`: trains the model using MFCC features and an Isolation Forest.
- `if_model.joblib`: saved trained model.
- `pump_anomaly_api.py`: FastAPI app that accepts an audio file and returns the anomaly prediction.
- `Dockerfile`: builds the API in Docker.

## Train with Jupyter

Open the notebook in Jupyter and run all cells. At the end, save the model:

```python
import joblib
joblib.dump(model, "if_model.joblib")
```

## Serve with Docker

Build the image:

```bash
docker build -t pump-anomaly-api .
```

Run it:

```bash
docker run -p 8000:8000 pump-anomaly-api
```

Example request:

```bash
curl -X 'POST' \
  'http://localhost:8000/predict' \
  -H 'accept: */*' \
  -H 'Content-Type: multipart/form-data' \
  -F 'file=@00000000.wav;type=audio/wav'
```

Example response:

```json
{
  "prediction": "anomaly",
  "is_anomaly": true,
  "score": -0.17230763053977738,
  "model": "IsolationForest-MFCC-v1",
  "feature_count": 13
}
```
