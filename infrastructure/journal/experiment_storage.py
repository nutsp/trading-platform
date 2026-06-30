from datetime import datetime, timezone
from pathlib import Path

import yaml

from core.journal.experiment import ExperimentArtifacts, ExperimentId, next_experiment_id


def _list_existing_experiment_ids(base_path: Path) -> list[str]:
    if not base_path.exists():
        return []

    from core.journal.experiment import EXPERIMENT_ID_PATTERN

    return sorted(
        path.name
        for path in base_path.iterdir()
        if path.is_dir() and EXPERIMENT_ID_PATTERN.match(path.name)
    )


def get_next_experiment_id(base_path: str) -> str:
    existing = _list_existing_experiment_ids(Path(base_path))
    return next_experiment_id(existing).value


def create_experiment(base_path: str) -> Path:
    root = Path(base_path)
    experiment_id = get_next_experiment_id(base_path)
    folder = root / experiment_id

    if folder.exists():
        raise FileExistsError(f"Experiment folder already exists: {folder}")

    folder.mkdir(parents=True, exist_ok=False)
    return folder


class ExperimentFolderGenerator:
    DEFAULT_NOTES = """# Experiment Notes

## Objective

Describe the hypothesis and parameters tested in this experiment.

## Observations

- 

## Next Steps

- 
"""

    def __init__(self, experiments_root: str | Path) -> None:
        self.experiments_root = Path(experiments_root)

    def create(
        self,
        config: dict,
        experiment_id: ExperimentId | None = None,
        dataset: dict | None = None,
    ) -> tuple[Path, ExperimentArtifacts]:
        if experiment_id is not None:
            folder = self.experiments_root / experiment_id.value
            if folder.exists():
                raise FileExistsError(f"Experiment folder already exists: {folder}")
            folder.mkdir(parents=True, exist_ok=False)
        else:
            folder = create_experiment(str(self.experiments_root))

        resolved_id = ExperimentId.parse(folder.name)
        artifacts = ExperimentArtifacts(experiment_id=resolved_id)

        config_payload = {
            **config,
            "experiment_id": resolved_id.value,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        config_path = folder / artifacts.config_file
        with config_path.open("w", encoding="utf-8") as handle:
            yaml.safe_dump(config_payload, handle, sort_keys=False)

        if dataset is not None:
            import json

            dataset_path = folder / artifacts.dataset_file
            with dataset_path.open("w", encoding="utf-8") as handle:
                json.dump(dataset, handle, indent=2)

        notes_path = folder / artifacts.notes_file
        notes_path.write_text(self.DEFAULT_NOTES, encoding="utf-8")

        return folder, artifacts
