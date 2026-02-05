"""Machine learning based valuation logic.

This module demonstrates a simple hedonic pricing model using
scikit‑learn.  It trains a linear regression on historical listing
data to predict property price based on area, bedrooms, bathrooms,
parking and age.  In a production environment you might use more
sophisticated models (RandomForest, XGBoost) and include
geospatial features and macroeconomic data.  The purpose here is to
illustrate how to encapsulate model training and inference.
"""

from __future__ import annotations

from typing import Tuple, Optional
import numpy as np

from sqlalchemy.orm import Session
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score

from ..models import Property


def _extract_features(prop: Property) -> Tuple[float, float, float, float, float]:
    """Convert a Property into a feature tuple.

    Returns (area, bedrooms, bathrooms, parking, age).  Missing values
    are replaced with zeros.
    """
    return (
        float(prop.area or 0),
        float(prop.bedrooms or 0),
        float(prop.bathrooms or 0),
        float(prop.parking or 0),
        float(prop.age or 0),
    )


def train_model(session: Session) -> Tuple[LinearRegression, float]:
    """Train a linear regression model on historical data.

    Only properties with a defined list_price are used.  The function
    returns the trained model and the R² score on a hold‑out test set.
    """
    properties = session.query(Property).filter(Property.list_price.isnot(None)).all()
    X = np.array([_extract_features(p) for p in properties])
    y = np.array([p.list_price for p in properties])
    if len(y) < 10:
        # Not enough data to train a robust model
        model = LinearRegression()
        model.fit(X, y)
        return model, 0.0
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    model = LinearRegression()
    model.fit(X_train, y_train)
    r2 = r2_score(y_test, model.predict(X_test))
    return model, r2


def predict_price(model: LinearRegression, target: Property) -> float:
    """Predict the price for a given property using the trained model."""
    features = np.array([_extract_features(target)])
    return float(model.predict(features)[0])
