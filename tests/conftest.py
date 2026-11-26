import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from studio import config  # noqa: E402
from studio.models import TrainingInput  # noqa: E402


@pytest.fixture(autouse=True)
def isolated_data(tmp_path, monkeypatch):
    """Chaque test travaille dans un dossier de données vierge, IA désactivée."""
    monkeypatch.setattr(config, "DATA_DIR", tmp_path / "data")
    monkeypatch.delenv("STUDIO_AI_PROVIDER", raising=False)
    yield tmp_path


@pytest.fixture
def inputs():
    return TrainingInput(
        title="Manager avec l'IA générative",
        objectives=["Comprendre les usages de l'IA générative en management",
                    "Rédiger des prompts structurés pour les tâches managériales",
                    "Évaluer la fiabilité d'une réponse produite par l'IA",
                    "Concevoir un plan d'intégration de l'IA dans son équipe"],
        audience="managers de PME", participants=10, duration_hours=7, days=1, slides_target=30,
        tools_concepts=["prompt", "hallucination"])


@pytest.fixture
def demo_project():
    from demo.demo_course import build_demo_project
    return build_demo_project()
