import pickle
from typing import Dict
import pandas as pd 
from sklearn.preprocessing import LabelEncoder
from lightgbm import LGBMClassifier
from MTEncoder import MTEncoder

df = pd.read_csv('train_data.csv', sep=';')
target = 'Attrition'

X = df.drop(columns=[target])
y = df[target]
y = y.map({'Yes': 1, 'No': 0})
# ----------------------------------------------------------------------------------------

# data processing
categorical_features = X.select_dtypes(include='object').columns
categorical_encoders: Dict[str, LabelEncoder] = {}

for col in categorical_features:
    encoder = LabelEncoder()
    X[col] = encoder.fit_transform(X[col])
    categorical_encoders[col] = encoder
# ----------------------------------------------------------------------------------------

# feature engineering
X['AgeGroup'] = pd.cut(X['Age'], bins=[0, 25, 35, 45, 55, 65], labels=['<25', '25-35', '35-45', '45-55', '55-65'])

mt_encoder = MTEncoder()
X['AgeGroup'] = mt_encoder.fit_transform(X['AgeGroup'], y)
# ----------------------------------------------------------------------------------------

# train model
model = LGBMClassifier()
model.fit(X, y)
# ----------------------------------------------------------------------------------------

# Save the encoders and model
with open('cat_encoders.p', 'wb') as f:
    pickle.dump(categorical_encoders, f)

with open('mt_encoder.p', 'wb') as f:
    pickle.dump(mt_encoder, f)

with open('model.p', 'wb') as f:
    pickle.dump(model, f)
