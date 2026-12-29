import logging
import os
from pathlib import Path

EXPERIMENT_NAME = "classement"

logger = logging.getLogger("uvicorn.error")


def log_training(
    params: dict[str, float], metrics: dict[str, float], model_path: Path | None
) -> None:
    """Enregistre un entraînement dans MLflow, si MLFLOW_TRACKING_URI est définie."""
    if not os.getenv("MLFLOW_TRACKING_URI"):
        return

    # Un serveur MLflow arrêté ne doit pas ralentir l'API : une seule tentative.
    os.environ.setdefault("MLFLOW_HTTP_REQUEST_MAX_RETRIES", "0")
    os.environ.setdefault("MLFLOW_HTTP_REQUEST_TIMEOUT", "5")
    # Import différé : MLflow est lourd à charger et reste facultatif.
    import mlflow
    from mlflow.exceptions import MlflowException

    try:
        mlflow.set_experiment(EXPERIMENT_NAME)
        with mlflow.start_run():
            mlflow.log_params(params)
            mlflow.log_metrics(metrics)
            if model_path:
                mlflow.log_artifact(str(model_path))
    except MlflowException as error:
        logger.warning("Entraînement non enregistré dans MLflow : %s", error)
