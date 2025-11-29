import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score
from sklearn.model_selection import train_test_split


LOGGER = logging.getLogger(__name__)


class CropYieldModel:
    """
    Train and serve a crop yield regression model with helper utilities
    for alternative crop recommendation.
    """

    def __init__(
        self,
        dataset_path: Path,
        model_dir: Path,
        model_filename: str = "crop_yield_model.joblib",
        metadata_filename: str = "model_metadata.json",
        test_size: float = 0.2,
        random_state: int = 42,
    ) -> None:
        self.dataset_path = dataset_path
        self.model_dir = model_dir
        self.model_path = model_dir / model_filename
        self.metadata_path = model_dir / metadata_filename
        self.test_size = test_size
        self.random_state = random_state

        self.model_dir.mkdir(parents=True, exist_ok=True)

        self.model: Optional[RandomForestRegressor] = None
        self.metadata: Dict[str, Any] = {}
        self.training_frame: Optional[pd.DataFrame] = None
        self.feature_columns: List[str] = []

    # --------------------------------------------------------------------- #
    # Public API                                                            #
    # --------------------------------------------------------------------- #
    def ensure_model(self, force_retrain: bool = False) -> None:
        """
        Load existing model from disk or trigger a training run when missing.
        """
        if not force_retrain and self.model_path.exists():
            LOGGER.info("Loading crop yield model from %s", self.model_path)
            self.model = joblib.load(self.model_path)
            self.metadata = self._load_metadata()
            self.feature_columns = self.metadata.get("feature_columns", [])
            self._load_training_frame()
            return

        LOGGER.info("Training crop yield model from dataset: %s", self.dataset_path)
        self._train_model()

    def predict(self, payload: Dict[str, Any]) -> float:
        """
        Predict yield tonnage for the provided payload.
        """
        if self.model is None:
            raise RuntimeError("Model not initialised. Call ensure_model() first.")

        frame = pd.DataFrame([payload])
        frame_processed = self._prepare_features(frame)
        prediction = float(self.model.predict(frame_processed)[0])
        LOGGER.debug("Prediction result: %.4f", prediction)
        return prediction

    def recommend_alternatives(
        self,
        baseline_payload: Dict[str, Any],
        exclude_baseline_crop: bool = True,
        top_n: int = 3,
    ) -> List[Tuple[str, float]]:
        """
        Recommend alternative crops based on predicted yield using the same
        environmental parameters as the baseline payload.
        """
        if self.model is None or self.training_frame is None:
            raise RuntimeError("Model or training frame not initialised.")

        unique_crops = sorted(self.training_frame["crop"].unique())
        baseline_crop = baseline_payload.get("crop")

        candidate_payloads = []
        for crop in unique_crops:
            if exclude_baseline_crop and crop == baseline_crop:
                continue

            payload = baseline_payload.copy()
            payload["crop"] = crop
            candidate_payloads.append(payload)

        if not candidate_payloads:
            return []

        frame = pd.DataFrame(candidate_payloads)
        processed = self._prepare_features(frame)
        predictions = self.model.predict(processed)

        ranked = sorted(
            zip(frame["crop"].tolist(), predictions.tolist()),
            key=lambda entry: entry[1],
            reverse=True,
        )
        return ranked[:top_n]

    # --------------------------------------------------------------------- #
    # Internal helpers                                                      #
    # --------------------------------------------------------------------- #
    def _train_model(self) -> None:
        dataset = self._load_dataset()
        features = dataset.drop(columns=["yield_tonnes"])
        target = dataset["yield_tonnes"]

        features_prepared = self._prepare_features(features)
        X_train, X_test, y_train, y_test = train_test_split(
            features_prepared,
            target,
            test_size=self.test_size,
            random_state=self.random_state,
        )

        model = RandomForestRegressor(
            n_estimators=200,
            max_depth=None,
            random_state=self.random_state,
            n_jobs=-1,
        )
        model.fit(X_train, y_train)

        y_pred = model.predict(X_test)
        score = r2_score(y_test, y_pred)

        joblib.dump(model, self.model_path)
        self.model = model
        self.training_frame = dataset

        self.metadata = {
            "feature_columns": self.feature_columns,
            "test_size": self.test_size,
            "random_state": self.random_state,
            "r2_score": score,
        }
        self._save_metadata()
        LOGGER.info("Model trained and stored at %s (R^2=%.3f)", self.model_path, score)

    def _prepare_features(self, frame: pd.DataFrame) -> pd.DataFrame:
        """
        Convert raw features into model-ready dataframe, applying one-hot encoding.
        """
        working_frame = frame.copy()

        categorical_columns = ["crop"]
        numeric_columns = [
            "soil_moisture",
            "temperature",
            "humidity",
            "rainfall",
            "area_hectares",
            "soil_ph",
        ]

        for column in numeric_columns:
            if column not in working_frame.columns:
                working_frame[column] = 0

        working_frame = pd.get_dummies(working_frame, columns=categorical_columns)

        if not self.feature_columns:
            self.feature_columns = sorted(working_frame.columns.tolist())

        # Ensure consistent column order between training and inference
        for column in self.feature_columns:
            if column not in working_frame.columns:
                working_frame[column] = 0

        working_frame = working_frame[self.feature_columns]
        return working_frame

    def _load_dataset(self) -> pd.DataFrame:
        if not self.dataset_path.exists():
            raise FileNotFoundError(f"Dataset not found at {self.dataset_path}")

        dataset = pd.read_csv(self.dataset_path)
        self.training_frame = dataset
        return dataset

    def _load_training_frame(self) -> None:
        if self.dataset_path.exists():
            self.training_frame = pd.read_csv(self.dataset_path)
        else:
            LOGGER.warning("Dataset path %s not found. Alternative recommendations disabled.", self.dataset_path)

    def _save_metadata(self) -> None:
        with self.metadata_path.open("w", encoding="utf-8") as handle:
            json.dump(self.metadata, handle, indent=2)

    def _load_metadata(self) -> Dict[str, Any]:
        if self.metadata_path.exists():
            with self.metadata_path.open("r", encoding="utf-8") as handle:
                return json.load(handle)
        return {}


def build_default_model(base_dir: Path) -> CropYieldModel:
    dataset_path = base_dir / "dataset" / "sample_crop_data.csv"
    model_dir = base_dir / "backend" / "ml_model"
    model = CropYieldModel(dataset_path=dataset_path, model_dir=model_dir)
    model.ensure_model()
    return model


