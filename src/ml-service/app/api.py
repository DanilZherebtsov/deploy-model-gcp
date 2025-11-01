from typing import Dict, Any
from fastapi import FastAPI
from pydantic import BaseModel
from .model_inference import process_predict


class InputData(BaseModel):
    features: Dict[str, Any]

main = FastAPI()

@main.post("/predict")
def predict(data: InputData) -> Dict[str, Any]:
    pred = process_predict(data.features)
    return {"prediction": pred}

