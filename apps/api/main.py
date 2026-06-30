import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from infrastructure.journal.experiment_reader import ExperimentReader
from core.experiment.service import ExperimentNotFoundError, ExperimentService

import yaml
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

CONFIG_PATH = ROOT / "configs" / "api" / "sample.yaml"


def load_config() -> dict:
    with CONFIG_PATH.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def create_app() -> FastAPI:
    config = load_config()
    experiments_dir = ROOT / config.get("experiments_dir", "research/experiments")
    service = ExperimentService(ExperimentReader(experiments_dir))

    app = FastAPI(
        title="Trading Research Platform — Experiment Dashboard",
        description="Read-only API for inspecting backtest, optimization, validation, and paper trading experiments.",
        version="1.0.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        allow_methods=["GET"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "experiments_dir": str(experiments_dir)}

    @app.get("/experiments")
    def list_experiments():
        return service.list_experiments()

    @app.get("/experiments/{exp_id}")
    def get_experiment(exp_id: str):
        try:
            return service.get_experiment(exp_id)
        except ExperimentNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/experiments/{exp_id}/summary")
    def get_summary(exp_id: str):
        try:
            return service.get_summary(exp_id)
        except ExperimentNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/experiments/{exp_id}/trades")
    def get_trades(exp_id: str, limit: int = Query(default=100, ge=1, le=5000)):
        try:
            return service.get_trades(exp_id, limit=limit)
        except ExperimentNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/experiments/{exp_id}/equity")
    def get_equity(exp_id: str):
        try:
            return service.get_equity(exp_id)
        except ExperimentNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/experiments/{exp_id}/optimization")
    def get_optimization(exp_id: str):
        try:
            results = service.get_optimization(exp_id)
            if not results:
                return {"message": "No optimization results found", "results": []}
            return results
        except ExperimentNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/experiments/{exp_id}/validation")
    def get_validation(exp_id: str):
        try:
            result = service.get_validation(exp_id)
            if result.validation_score is None and not result.verdict:
                return {"message": "No validation results found", "result": result}
            return result
        except ExperimentNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/compare")
    def compare_experiments(exp_ids: str = Query(..., description="Comma-separated experiment IDs")):
        ids = [item.strip() for item in exp_ids.split(",") if item.strip()]
        if not ids:
            raise HTTPException(status_code=400, detail="exp_ids query parameter is required")
        try:
            return service.compare_experiments(ids)
        except ExperimentNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return app


app = create_app()
