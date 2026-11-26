"""Démonstration de bout en bout : python demo/run_demo.py

Crée le projet de démonstration, exécute tout le pipeline (plan, production,
contrôle qualité, export) et affiche l'emplacement du ZIP final.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from demo.demo_course import build_demo_project  # noqa: E402
from studio.projects import store  # noqa: E402


def main():
    p = build_demo_project(export=True)
    q = p.course.quality
    print(f"Projet : {p.name} ({p.id})")
    print(f"Diapositives : {len(p.course.slides)} · activités : {len(p.course.activities)} · cas : {len(p.course.cases)}")
    print(f"Score qualité : {q.score}/100")
    for c in q.checks:
        if c.status != "ok":
            print(f"  [{c.status}] {c.label} : {'; '.join(c.details[:2])}")
    z = store.export_dir(p.id) / f"{store.slugify(p.name)}.zip"
    print(f"ZIP : {z}")


if __name__ == "__main__":
    main()
