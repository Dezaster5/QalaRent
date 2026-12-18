"""One-month-ahead backtests for change size and direction."""

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score, balanced_accuracy_score, confusion_matrix, f1_score, mean_absolute_error,
    precision_score, r2_score, recall_score, roc_auc_score, root_mean_squared_error,
)
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.data import SEED

NUMERIC = ["month_sin", "month_cos", "last_rent", "last_change", "last_three_change"]
FEATURES = ["city", *NUMERIC]
TEST_START = 2024


def make_pipeline(model):
    preprocess = ColumnTransformer([
        ("city", OneHotEncoder(handle_unknown="ignore", sparse_output=False), ["city"]),
        ("numbers", StandardScaler(), NUMERIC),
    ])
    return Pipeline([("prepare", preprocess), ("model", model)])


def regression_scores(actual, predicted):
    return {
        "mae": float(mean_absolute_error(actual, predicted)),
        "rmse": float(root_mean_squared_error(actual, predicted)),
        "r2": float(r2_score(actual, predicted)),
    }


def classification_scores(actual, predicted, scores):
    return {
        "accuracy": float(accuracy_score(actual, predicted)),
        "balanced_accuracy": float(balanced_accuracy_score(actual, predicted)),
        "precision": float(precision_score(actual, predicted, zero_division=0)),
        "recall": float(recall_score(actual, predicted, zero_division=0)),
        "f1": float(f1_score(actual, predicted, zero_division=0)),
        "roc_auc": float(roc_auc_score(actual, scores)),
        "confusion": confusion_matrix(actual, predicted, labels=[0, 1]).tolist(),
    }


def fit_and_score(data, update):
    train = data[data["year"] < TEST_START].reset_index(drop=True)
    test = data[data["year"] >= TEST_START].reset_index(drop=True)
    if train[FEATURES].isna().any().any() or test[FEATURES].isna().any().any():
        raise ValueError("Missing past information in the model period.")
    folds = [
        (np.flatnonzero(train["year"] < year), np.flatnonzero(train["year"] == year))
        for year in range(2021, TEST_START)
    ]
    x_train = train[FEATURES]
    ridge = GridSearchCV(
        make_pipeline(Ridge()), {"model__alpha": [0.1, 1, 10, 100]},
        scoring="neg_mean_absolute_error", cv=folds,
    ).fit(x_train, train["change_pct"])
    logistic = GridSearchCV(
        make_pipeline(LogisticRegression(random_state=SEED, max_iter=1000)),
        {"model__C": [0.03, 0.1, 1, 10]}, scoring="f1", cv=folds,
    ).fit(x_train, train["rose"])
    dummy = DummyClassifier(strategy="most_frequent", random_state=SEED).fit(x_train, train["rose"])
    results, outcomes = evaluate(test, ridge, logistic, dummy)
    results.update({
        "train_n": len(train),
        "ridge_alpha": float(ridge.best_params_["model__alpha"]),
        "logistic_c": float(logistic.best_params_["model__C"]),
        "ridge_cv_mae": float(-ridge.best_score_), "logistic_cv_f1": float(logistic.best_score_),
    })
    # Use the same fitted models for the new releases. No tuning on either test window.
    results["update"], later = evaluate(update, ridge, logistic, dummy)
    return results, outcomes, later


def evaluate(test, ridge, logistic, dummy):
    x_test = test[FEATURES]
    change_prediction = ridge.predict(x_test)
    rise_prediction = logistic.predict(x_test)
    probability = logistic.predict_proba(x_test)[:, 1]
    outcomes = test[["date", "city", "change_pct", "rose"]].assign(
        prediction=change_prediction,
        residual=test["change_pct"] - change_prediction,
        predicted_rise=rise_prediction,
        rise_score=probability,
    )
    results = {
        "test_n": len(test),
        "positive_in_test": int(test["rose"].sum()), "base_class": int(dummy.predict(x_test)[0]),
        "regression": regression_scores(test["change_pct"], change_prediction),
        "regression_baseline": regression_scores(test["change_pct"], np.zeros(len(test))),
        "classification": classification_scores(test["rose"], rise_prediction, probability),
        "classification_baseline": classification_scores(test["rose"], dummy.predict(x_test), dummy.predict_proba(x_test)[:, 1]),
        "always_rise": classification_scores(test["rose"], np.ones(len(test)), np.ones(len(test))),
    }
    return results, outcomes
