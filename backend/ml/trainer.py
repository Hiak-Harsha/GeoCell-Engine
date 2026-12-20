from dataclasses import dataclass

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.multioutput import MultiOutputRegressor
from xgboost import XGBRegressor

from backend.evaluation.splits import ErrorMetrics, compute_geodesic_metrics
from backend.geospatial.coordinates import LocalUTMProjector
from backend.ml.features import FEATURE_NAMES, LabeledSample, build_feature_matrix


@dataclass(frozen=True)
class ModelBenchmarkResult:
    model_name: str
    metrics: ErrorMetrics
    feature_importances: dict[str, float] | None = None


def run_residual_benchmark(
    train_samples: list[LabeledSample],
    test_samples: list[LabeledSample],
    *,
    random_seed: int = 42,
) -> list[ModelBenchmarkResult]:
    """
    Train Linear Regression, Random Forest, and XGBoost residual-correction models
    and compare against the mathematical Weighted Centroid baseline.
    """
    if not train_samples or not test_samples:
        raise ValueError("Both train_samples and test_samples must be non-empty.")

    projector = LocalUTMProjector(train_samples[0].true_lat, train_samples[0].true_lon)
    X_train, y_train_res, _ = build_feature_matrix(train_samples, projector)
    X_test, _, base_test_xy = build_feature_matrix(test_samples, projector)

    true_test_coords = [(s.true_lat, s.true_lon) for s in test_samples]
    base_test_coords = [projector.to_lat_lon(float(x), float(y)) for x, y in base_test_xy]

    results: list[ModelBenchmarkResult] = [
        ModelBenchmarkResult(
            model_name="baseline_weighted_centroid",
            metrics=compute_geodesic_metrics(true_test_coords, base_test_coords),
        )
    ]

    estimators = {
        "linear_regression_residual": LinearRegression(),
        "random_forest_residual": RandomForestRegressor(
            n_estimators=100, max_depth=8, random_state=random_seed
        ),
        "xgboost_residual": MultiOutputRegressor(
            XGBRegressor(
                n_estimators=100,
                max_depth=4,
                learning_rate=0.08,
                random_state=random_seed,
                verbosity=0,
            )
        ),
    }

    for name, est in estimators.items():
        est.fit(X_train, y_train_res)
        pred_res = est.predict(X_test)
        pred_xy = base_test_xy + pred_res
        pred_coords = [projector.to_lat_lon(float(x), float(y)) for x, y in pred_xy]

        importances: dict[str, float] | None = None
        if hasattr(est, "feature_importances_"):
            importances = {
                fname: round(float(val), 4)
                for fname, val in zip(FEATURE_NAMES, est.feature_importances_, strict=True)
            }
        elif hasattr(est, "estimators_") and hasattr(est.estimators_[0], "feature_importances_"):
            avg_imp = np.mean([e.feature_importances_ for e in est.estimators_], axis=0)
            importances = {
                fname: round(float(val), 4)
                for fname, val in zip(FEATURE_NAMES, avg_imp, strict=True)
            }

        results.append(
            ModelBenchmarkResult(
                model_name=name,
                metrics=compute_geodesic_metrics(true_test_coords, pred_coords),
                feature_importances=importances,
            )
        )

    return results
