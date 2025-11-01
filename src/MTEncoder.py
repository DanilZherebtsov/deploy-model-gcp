import pandas as pd
from typing import Dict

class MTEncoder:
    def __init__(self):
        self.mapping: Dict[str, float] = {} # type: ignore

    def fit(self, column: pd.Series, y: pd.Series):
        merged = pd.concat([column, y], axis=1)
        self.mapping = merged.groupby(column.name)[y.name].mean().to_dict() # type: ignore

    def fit_transform(self, column: pd.Series, y: pd.Series):
        self.fit(column, y)
        return self.transform(column)

    def transform(self, column: pd.Series):
        return column.map(self.mapping)