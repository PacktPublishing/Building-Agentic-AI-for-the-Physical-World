from __future__ import annotations

# Author: Giacomo Veneri
# Date: 2026-09-01
# Copyright: 2026 Packt Publishing Ltd.

import io
import math
from typing import Literal
import joblib
import librosa
import numpy as np
import soundfile as sf
from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sklearn.ensemble import IsolationForest

# Resposne class for the /predict endpoint
class PredictionResponse(BaseModel):
    prediction: Literal["normal", "anomaly"] = Field(..., description="Predicted health state")
    is_anomaly: bool = Field(..., description="Whether the audio is classified as anomalous")
    score: float = Field(..., description="IsolationForest anomaly score")
    model: str = Field(default="IsolationForest-MFCC-v1", description="Model name")
    feature_count: int = Field(default=13, description="Number of MFCC features computed")

# The model class that encapsulates the MFCC extraction and IsolationForest prediction logic
class PumpAnomalyPredictor:
    """Mirror the notebook's MFCC + IsolationForest anomaly detection workflow."""

    MODEL_NAME = "IsolationForest-MFCC-v1"
    N_MFCC = 13

    def __init__(self) -> None:
        self.model = self._load_reference_model()

    def _load_reference_model(self) -> IsolationForest:
        return joblib.load('if_model.joblib')

    def extract_mfcc(self, audio: np.ndarray, sample_rate: int) -> np.ndarray:
        mfcc = librosa.feature.mfcc(y=audio.astype(np.float32), sr=sample_rate, n_mfcc=self.N_MFCC)
        return np.mean(mfcc.T, axis=0, dtype=np.float32).reshape(1, -1)

    def predict_from_bytes(self, audio_bytes: bytes) -> dict:
        try:
            audio, sample_rate = sf.read(io.BytesIO(audio_bytes), dtype="float32", always_2d=False)
        except Exception:
            audio, sample_rate = librosa.load(io.BytesIO(audio_bytes), sr=16000, mono=True)

        if audio.size == 0:
            raise ValueError("Audio file is empty.")

        if audio.ndim > 1:
            audio = np.mean(audio, axis=1)

        features = self.extract_mfcc(audio, sample_rate)
        prediction = int(self.model.predict(features)[0])
        score = float(self.model.decision_function(features)[0])
        is_anomaly = prediction == -1

        return {
            "prediction": "anomaly" if is_anomaly else "normal",
            "is_anomaly": is_anomaly,
            "score": score,
            "model": self.MODEL_NAME,
            "feature_count": features.shape[1]
        }


predictor = PumpAnomalyPredictor()
app = FastAPI(title="Industrial Pump Anomaly Detection API", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "model": predictor.MODEL_NAME}


@app.post("/predict", response_model=PredictionResponse)
async def predict_audio(file: UploadFile = File(...)) -> PredictionResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file name provided.")

    if not file.filename.lower().endswith((".wav", ".flac", ".mp3", ".ogg")):
        raise HTTPException(status_code=400, detail="Only audio files are supported.")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        result = predictor.predict_from_bytes(content)
    except Exception as exc:  # pragma: no cover - dependency on audio validity
        raise HTTPException(status_code=400, detail=f"Invalid audio input: {exc}") from exc

    return PredictionResponse(
        prediction=result["prediction"],
        is_anomaly=result["is_anomaly"],
        score=result["score"],
        model=result["model"],
        feature_count=result["feature_count"],
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("pump_anomaly_api:app", host="0.0.0.0", port=8000, reload=False)
