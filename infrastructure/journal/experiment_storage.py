from datetime import datetime, timezone
from pathlib import Path

import yaml

from core.journal.experiment import ExperimentArtifacts, ExperimentId, create_experiment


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

        notes_path = folder / artifacts.notes_file
        notes_path.write_text(self.DEFAULT_NOTES, encoding="utf-8")

        return folder, artifacts
