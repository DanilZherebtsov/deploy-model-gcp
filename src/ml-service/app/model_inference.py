from typing import Dict, Any
import pickle
import pandas as pd
import sys
from pathlib import Path
from sklearn.preprocessing import LabelEncoder
from .MTEncoder import MTEncoder  # For using in the function below

# For pickle compatibility - make MTEncoder available under different module paths
sys.modules['MTEncoder'] = sys.modules[__name__.replace('model_inference', 'MTEncoder')]

current_dir = Path(__file__).parent
if (current_dir.parent / 'artefacts').exists():
    # Running locally from ml-service directory
    artefacts_path = current_dir.parent / 'artefacts'
else:
    # Running in Docker where artefacts is at /app/artefacts
    artefacts_path = Path('/app/artefacts')

# import our encoders and model
with open(artefacts_path / 'cat_encoders.p', 'rb') as f:
    categorical_encoders = pickle.load(f)

with open(artefacts_path / 'mt_encoder.p', 'rb') as f:
    mt_encoder = pickle.load(f)

with open(artefacts_path / 'model.p', 'rb') as f:
    model = pickle.load(f)


def process_test(
        df: pd.DataFrame, 
        cat_encoders: Dict[str, LabelEncoder], 
        mt_encoder: MTEncoder
        ) -> pd.DataFrame:
    
    X_test = df.copy()
    
    # Apply label encoding to categorical features
    for col, encoder in cat_encoders.items():
        if col in X_test.columns:
            X_test[col] = encoder.transform(X_test[col])
    
    # Feature engineering for AgeGroup
    if 'Age' in X_test.columns:
        X_test['AgeGroup'] = pd.cut(X_test['Age'], bins=[0, 25, 35, 45, 55, 65], labels=['<25', '25-35', '35-45', '45-55', '55-65'])
        X_test['AgeGroup'] = mt_encoder.transform(X_test['AgeGroup'])
    
    return X_test


def process_predict(df: Dict[str, Any]) -> float:
    input_df = pd.DataFrame([df])
    processed_df = process_test(input_df, categorical_encoders, mt_encoder)
    prediction = model.predict(processed_df).tolist()
    return prediction
