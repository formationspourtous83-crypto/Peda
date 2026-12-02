"""Modèle de données unique du studio.

Tous les moteurs (pédagogique, génération, qualité, rendu) lisent et écrivent
ces objets. Les liens entre éléments passent par des identifiants courts
(O1 = objectif, S1 = séquence, A1 = activité, C1 = cas, E-final = évaluation),
ce qui rend la cohérence calculable.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


# ---------------------------------------------------------------- énumérations
class Modality(str, Enum):
    presentiel = "presentiel"
    distanciel = "distanciel"
    hybride = "hybride"


class ContentNature(str, Enum):
    """Nature d'un contenu, pour ne jamais présenter un exemple comme un fait."""
    fait = "fait"                # information factuelle : à vérifier par un humain
    exemple = "exemple"          # illustration plausible, non sourcée
    hypothese = "hypothese"      # hypothèse de travail
    fiction = "fiction"          # situation ou entreprise fictive
    pedagogique = "pedagogique"  # consigne, méthode, structure


class Layout(str, Enum):
    cover = "cover"
    agenda = "agenda"
    objectives = "objectives"
    section = "section"
    bullets = "bullets"
    two_columns = "two_columns"
    table = "table"
    matrix = "matrix"
    process = "process"
    timeline = "timeline"
    example = "example"
    case = "case"
    question = "question"
    exercise = "exercise"
    quiz = "quiz"
    roleplay = "roleplay"
    synthesis = "synthesis"
    closing = "closing"


class ActivityModality(str, Enum):
    individuel = "réflexion individuelle"
    binome = "travail en binôme"
    sous_groupes = "sous-groupes"
    brainstorming = "brainstorming"
    etude_cas = "étude de cas"
    resolution = "résolution de problème"
    jeu_role = "jeu de rôle"
    simulation = "simulation"
    quiz = "quiz"
    analyse = "analyse de situation"
    debat = "débat"
    pratique = "mise en pratique"


class EvalKind(str, Enum):
    diagnostic = "diagnostic"
    formative = "formative"
    final = "final"
    satisfaction = "satisfaction"
    qcm = "qcm"                    # QCM de validation des compétences (30 à 50 questions)


class SourceMode(str, Enum):
    """Point de départ de la conception."""
    theme = "theme"          # thème + durée + public : tout est conçu par le studio
    pdf = "pdf"              # programme existant en PDF
    pptx = "pptx"            # PowerPoint existant : le support est conservé
    manuel = "manuel"        # saisie détaillée de tous les paramètres


class QuestionType(str, Enum):
    mcq = "qcm"
    multi = "qcm_multiple"
    true_false = "vrai_faux"
    open = "ouverte"
    scale = "echelle"
    choice = "choix"


# ---------------------------------------------------------------- saisie
class TrainingInput(BaseModel):
    title: str = ""
    objectives: list[str] = Field(default_factory=list)
    audience: str = ""
    level: str = "intermédiaire"            # débutant / intermédiaire / avancé
    participants: int = 10
    duration_hours: float = 7.0
    slides_target: int = 30
    days: float = 1.0                       # 0.5 = une demi-journée
    sector: str = ""
    context: str = ""
    modality: Modality = Modality.presentiel
    difficulty: str = "standard"            # accessible / standard / exigeant
    tone: str = "professionnel et concret"
    visual_style: str = "sobre et structuré"
    imposed_methods: list[str] = Field(default_factory=list)
    tools_concepts: list[str] = Field(default_factory=list)
    start_time: str = "09:00"
    # point de départ et livrables
    source_mode: SourceMode = SourceMode.manuel
    auto_objectives: bool = False           # objectifs proposés par le studio s'ils ne sont pas fournis
    source_text: str = ""                   # texte extrait du programme PDF ou du PowerPoint importé
    source_outline: list[str] = Field(default_factory=list)   # contenus / chapitres extraits de la source
    source_file: str = ""                   # nom du fichier source conservé dans le projet
    cases_target: int = 10                  # nombre de cas pratiques / mises en situation
    qcm_target: int = 40                    # nombre de questions du QCM de validation (30 à 50)
    # informations administratives (Qualiopi, indicateur 1)
    price: str = ""
    access_delay: str = ""
    contact: str = ""
    handicap_referent: str = ""
    location: str = ""


class MissingInfoQuestion(BaseModel):
    field: str
    question: str
    blocking: bool = True
    suggestion: str = ""


# ---------------------------------------------------------------- analyse & objectifs
class NeedsAnalysis(BaseModel):
    summary: str = ""
    stakes: list[str] = Field(default_factory=list)          # enjeux métier
    audience_profile: str = ""
    prerequisites: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)     # hypothèses retenues
    vigilance: list[str] = Field(default_factory=list)       # points de vigilance
    subject_kind: str = "mixte"                             # savoir-faire / savoir-être / mixte / technique
    practice_ratio_target: float = 0.65


class Objective(BaseModel):
    id: str
    text: str
    original: str = ""
    verb: str = ""
    bloom_level: int = 3                 # 1 mémoriser … 6 créer
    bloom_label: str = "appliquer"
    criterion: str = ""                  # critère observable de réussite
    operational: list[str] = Field(default_factory=list)
    competency: str = ""


class MethodChoice(BaseModel):
    name: str
    rationale: str
    imposed: bool = False


class ProgramItem(BaseModel):
    sequence_id: str
    title: str
    duration_min: int
    contents: list[str] = Field(default_factory=list)
    methods: list[str] = Field(default_factory=list)


class Program(BaseModel):
    title: str = ""
    context: str = ""
    audience: str = ""
    prerequisites: list[str] = Field(default_factory=list)
    general_objectives: list[str] = Field(default_factory=list)
    operational_objectives: list[str] = Field(default_factory=list)
    competencies: list[str] = Field(default_factory=list)
    duration_text: str = ""
    modalities: str = ""
    methods: list[MethodChoice] = Field(default_factory=list)
    detailed: list[ProgramItem] = Field(default_factory=list)
    evaluation_modalities: list[str] = Field(default_factory=list)
    resources: list[str] = Field(default_factory=list)
    expected_results: list[str] = Field(default_factory=list)
    accessibility: str = (
        "Formation accessible aux personnes en situation de handicap : "
        "contacter le référent handicap pour étudier les adaptations nécessaires."
    )


# ---------------------------------------------------------------- architecture
class Session(BaseModel):
    id: str                       # J1-AM
    label: str                    # Jour 1 - matin
    start: str = "09:00"
    duration_min: int = 210
    break_min: int = 15


class Sequence(BaseModel):
    id: str
    title: str
    session_id: str
    objective_ids: list[str] = Field(default_factory=list)
    duration_min: int = 60
    practice_min: int = 0
    methods: list[str] = Field(default_factory=list)
    key_messages: list[str] = Field(default_factory=list)
    kind: str = "core"            # opening / core / closing
    slide_budget: int = 4
    layout_plan: list[Layout] = Field(default_factory=list)


# ---------------------------------------------------------------- diapositives
class TrainerNotes(BaseModel):
    script: str = ""                  # ce que le formateur dit
    introduction: str = ""
    key_points: list[str] = Field(default_factory=list)
    examples: list[str] = Field(default_factory=list)
    questions: list[str] = Field(default_factory=list)
    expected_answers: list[str] = Field(default_factory=list)
    pitfalls: list[str] = Field(default_factory=list)
    transition: str = ""
    timing_min: float = 0


class Quadrant(BaseModel):
    title: str
    text: str = ""


class Slide(BaseModel):
    id: str
    number: int = 0
    sequence_id: str = ""
    layout: Layout = Layout.bullets
    title: str
    subtitle: str = ""
    items: list[str] = Field(default_factory=list)                 # puces, étapes, jalons
    columns: list[list[str]] = Field(default_factory=list)          # two_columns
    column_titles: list[str] = Field(default_factory=list)
    table: list[list[str]] = Field(default_factory=list)            # 1re ligne = en-tête
    quadrants: list[Quadrant] = Field(default_factory=list)         # matrix (4)
    axis_labels: list[str] = Field(default_factory=list)            # matrix (x, y)
    options: list[str] = Field(default_factory=list)                # quiz
    correct: list[int] = Field(default_factory=list)
    example: str = ""
    visual: str = ""                                                # suggestion visuelle
    activity_id: str = ""
    case_id: str = ""
    instruction: str = ""                                           # consigne affichée
    nature: ContentNature = ContentNature.pedagogique
    objective_ids: list[str] = Field(default_factory=list)
    duration_min: float = 0
    notes: TrainerNotes = Field(default_factory=TrainerNotes)
    needs_review: bool = False
    imported: bool = False                                          # diapositive issue du PowerPoint fourni
    source_number: int = 0                                          # numéro dans le fichier d'origine


# ---------------------------------------------------------------- activités & cas
class Activity(BaseModel):
    id: str
    sequence_id: str
    objective_ids: list[str] = Field(default_factory=list)
    title: str
    modality: ActivityModality = ActivityModality.pratique
    goal: str = ""
    duration_min: int = 20
    organisation: str = ""
    instruction: str = ""
    materials: list[str] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)
    expected_output: str = ""
    restitution: str = ""
    debrief: str = ""
    key_takeaways: list[str] = Field(default_factory=list)
    success_criteria: list[str] = Field(default_factory=list)
    case_id: str = ""


class CaseLevel(BaseModel):
    level: str                      # découverte / standard / expert
    variation: str
    extra_constraints: list[str] = Field(default_factory=list)


class FacilitatorGuide(BaseModel):
    """Rôle de l'animateur pendant une mise en situation."""
    preparation: list[str] = Field(default_factory=list)     # avant : matériel, salle, rôles à distribuer
    launch: str = ""                                          # mots exacts pour lancer la situation
    timeline: list[str] = Field(default_factory=list)        # déroulé minuté côté animateur
    posture: list[str] = Field(default_factory=list)         # pendant : attitude, ce qu'il fait / ne fait pas
    observation_points: list[str] = Field(default_factory=list)
    relaunch_questions: list[str] = Field(default_factory=list)   # relances si le groupe bloque
    debrief_questions: list[str] = Field(default_factory=list)
    pitfalls: list[str] = Field(default_factory=list)
    adaptation: list[str] = Field(default_factory=list)     # adaptation au niveau / au handicap / au distanciel


class CaseStudy(BaseModel):
    id: str
    sequence_id: str
    objective_ids: list[str] = Field(default_factory=list)
    title: str
    fictitious: bool = True
    kind: str = "étude de cas"       # étude de cas / mise en situation / jeu de rôle
    context: str = ""
    company: str = ""
    characters: list[str] = Field(default_factory=list)
    problem: str = ""
    data: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    goal: str = ""
    participant_instruction: str = ""
    duration_min: int = 30
    deliverable: str = ""
    steps: list[str] = Field(default_factory=list)
    solution: list[str] = Field(default_factory=list)
    debrief: str = ""
    evaluation_criteria: list[str] = Field(default_factory=list)
    levels: list[CaseLevel] = Field(default_factory=list)
    roles: list[str] = Field(default_factory=list)                 # jeu de rôle / observateur
    facilitator: FacilitatorGuide = Field(default_factory=FacilitatorGuide)
    in_session: bool = True          # utilisé pendant la session (lié à une diapositive) ou banque complémentaire


# ---------------------------------------------------------------- évaluations
class Question(BaseModel):
    id: str
    type: QuestionType = QuestionType.mcq
    text: str
    options: list[str] = Field(default_factory=list)
    correct: list[int] = Field(default_factory=list)
    explanation: str = ""
    expected_answer: str = ""
    objective_id: str = ""
    points: float = 1
    category: str = ""               # questionnaire à chaud : rubrique ; QCM : compétence
    difficulty: str = ""             # QCM : facile / moyen / difficile


class Evaluation(BaseModel):
    id: str
    kind: EvalKind
    title: str
    instructions: str = ""
    duration_min: int = 10
    questions: list[Question] = Field(default_factory=list)
    pass_threshold: float = 0.0        # en % du total des points
    grading: list[str] = Field(default_factory=list)
    case_id: str = ""


# ---------------------------------------------------------------- documents complémentaires
class MemoSection(BaseModel):
    title: str
    points: list[str] = Field(default_factory=list)


class RoadmapStep(BaseModel):
    horizon: str          # J+7, J+30, J+90
    action: str
    indicator: str = ""


class MemoCard(BaseModel):
    """Fiche mémo publiée sur le mini-site participant."""
    id: str
    title: str
    sequence_ids: list[str] = Field(default_factory=list)
    objective_ids: list[str] = Field(default_factory=list)
    essential: str = ""                                    # l'essentiel en 2 phrases
    key_points: list[str] = Field(default_factory=list)   # à retenir
    how_to: list[str] = Field(default_factory=list)       # comment faire (étapes)
    pitfalls: list[str] = Field(default_factory=list)     # pièges à éviter
    example: str = ""                                      # exemple (fictif) ou situation type
    action: str = ""                                       # mon défi pour la semaine
    keywords: list[str] = Field(default_factory=list)


class Supplementary(BaseModel):
    cards: list[MemoCard] = Field(default_factory=list)
    memo: list[MemoSection] = Field(default_factory=list)
    roadmap: list[RoadmapStep] = Field(default_factory=list)
    action_plan_prompts: list[str] = Field(default_factory=list)
    glossary: list[list[str]] = Field(default_factory=list)       # [terme, définition]


# ---------------------------------------------------------------- qualité
class CheckResult(BaseModel):
    code: str
    label: str
    status: str            # ok / warning / error
    score: float           # 0..1
    weight: float = 1.0
    details: list[str] = Field(default_factory=list)


class QualiopiItem(BaseModel):
    indicator: int
    criterion: int
    label: str
    status: str            # couvert / partiel / a_fournir
    evidence: list[str] = Field(default_factory=list)
    todo: list[str] = Field(default_factory=list)


class QualityReport(BaseModel):
    score: float = 0
    generated_at: str = Field(default_factory=now_iso)
    checks: list[CheckResult] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)
    corrections: list[str] = Field(default_factory=list)
    human_validation: list[str] = Field(default_factory=list)
    coverage: dict[str, dict[str, int]] = Field(default_factory=dict)
    qualiopi: list[QualiopiItem] = Field(default_factory=list)


# ---------------------------------------------------------------- formation & projet
class GenerationMeta(BaseModel):
    generator: str = "rules"
    provider: str = ""
    model: str = ""
    completed_stages: list[str] = Field(default_factory=list)
    cost_usd: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    updated_at: str = Field(default_factory=now_iso)


class Course(BaseModel):
    inputs: TrainingInput = Field(default_factory=TrainingInput)
    analysis: NeedsAnalysis = Field(default_factory=NeedsAnalysis)
    objectives: list[Objective] = Field(default_factory=list)
    program: Program = Field(default_factory=Program)
    sessions: list[Session] = Field(default_factory=list)
    sequences: list[Sequence] = Field(default_factory=list)
    slides: list[Slide] = Field(default_factory=list)
    activities: list[Activity] = Field(default_factory=list)
    cases: list[CaseStudy] = Field(default_factory=list)
    evaluations: list[Evaluation] = Field(default_factory=list)
    documents: Supplementary = Field(default_factory=Supplementary)
    quality: Optional[QualityReport] = None
    imported_deck: list["ImportedSlide"] = Field(default_factory=list)
    meta: GenerationMeta = Field(default_factory=GenerationMeta)

    # -- accès pratiques
    def objective(self, oid: str) -> Optional[Objective]:
        return next((o for o in self.objectives if o.id == oid), None)

    def sequence(self, sid: str) -> Optional[Sequence]:
        return next((s for s in self.sequences if s.id == sid), None)

    def slide(self, sid: str) -> Optional[Slide]:
        return next((s for s in self.slides if s.id == sid), None)

    def activity(self, aid: str) -> Optional[Activity]:
        return next((a for a in self.activities if a.id == aid), None)

    def case(self, cid: str) -> Optional[CaseStudy]:
        return next((c for c in self.cases if c.id == cid), None)

    def evaluation(self, kind: EvalKind | str) -> Optional[Evaluation]:
        k = EvalKind(kind)
        return next((e for e in self.evaluations if e.kind == k), None)

    def renumber_slides(self) -> None:
        for i, s in enumerate(self.slides, start=1):
            s.number = i


class ImportedSlide(BaseModel):
    """Diapositive lue dans un PowerPoint fourni par l'utilisateur."""
    number: int
    title: str = ""
    texts: list[str] = Field(default_factory=list)
    notes: str = ""


class VersionInfo(BaseModel):
    number: int
    created_at: str = Field(default_factory=now_iso)
    label: str = ""


class Project(BaseModel):
    id: str
    name: str
    created_at: str = Field(default_factory=now_iso)
    updated_at: str = Field(default_factory=now_iso)
    status: str = "brouillon"   # brouillon / programme / produit / exporté
    template: str = "mind_impact"
    generator: str = "auto"     # auto / rules / llm
    course: Course = Field(default_factory=Course)
    versions: list[VersionInfo] = Field(default_factory=list)


Course.model_rebuild()
