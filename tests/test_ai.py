import pytest

from studio.ai.base import AIError, BudgetExceeded, GenerationParams, LLMResponse, UsageTracker
from studio.ai.jsonio import call_validated, extract_json
from studio.content.llm import SlidesOut


def test_extract_json_variants():
    assert extract_json('Voici :\n```json\n{"a": 1}\n```') == {"a": 1}
    assert extract_json('blabla {"a": [1, 2,], } fin') == {"a": [1, 2]}
    with pytest.raises(ValueError):
        extract_json("pas de json")


class Scripted:
    name, model = "fake", "claude-opus-5-5"

    def __init__(self, answers):
        self.answers, self.prompts = list(answers), []

    def complete(self, system, prompt, params):
        self.prompts.append(prompt)
        a = self.answers.pop(0)
        if isinstance(a, Exception):
            raise a
        return LLMResponse(text=a, input_tokens=1000, output_tokens=500, model=self.model)


def tracker(tmp_path, budget=0):
    return UsageTracker(prices={"claude-opus-5-5": [4.0, 20.0]}, budget_usd=budget, log_path=tmp_path / "ai.jsonl")


def test_invalid_json_triggers_corrective_retry(tmp_path):
    good = '{"slides": [{"id": "S1-1", "title": "Titre", "notes": {"script": "x"}}]}'
    prov = Scripted(["oups", good])
    t = tracker(tmp_path)
    out = call_validated(prov, t, "test", "sys", "prompt", SlidesOut, GenerationParams())
    assert out.slides[0].title == "Titre"
    assert "n'était pas valide" in prov.prompts[1]
    assert t.calls == 2 and t.cost_usd == pytest.approx(2 * (1000 * 4 + 500 * 20) / 1e6)
    assert len((tmp_path / "ai.jsonl").read_text().splitlines()) == 2


def test_business_check_failure_is_retried_then_raises(tmp_path):
    prov = Scripted(['{"slides": []}'] * 3)
    with pytest.raises(AIError):
        call_validated(prov, tracker(tmp_path), "t", "s", "p", SlidesOut, GenerationParams(), max_retries=2,
                       extra_check=lambda o: ["il manque des diapositives"] if not o.slides else [])
    assert len(prov.prompts) == 3


def test_retryable_error_then_success(tmp_path, monkeypatch):
    monkeypatch.setattr("studio.ai.jsonio.time.sleep", lambda s: None)
    prov = Scripted([AIError("réseau", retryable=True), '{"slides": []}'])
    out = call_validated(prov, tracker(tmp_path), "t", "s", "p", SlidesOut, GenerationParams())
    assert out.slides == []


def test_non_retryable_error_stops(tmp_path):
    prov = Scripted([AIError("clé invalide"), '{"slides": []}'])
    with pytest.raises(AIError, match="clé invalide"):
        call_validated(prov, tracker(tmp_path), "t", "s", "p", SlidesOut, GenerationParams())


def test_budget_is_enforced(tmp_path):
    t = tracker(tmp_path, budget=0.001)
    t.cost_usd = 0.002
    with pytest.raises(BudgetExceeded):
        call_validated(Scripted(['{"slides": []}']), t, "t", "s", "p", SlidesOut, GenerationParams())


def test_provider_factory():
    from studio.ai.providers import OpenAICompatibleProvider, make_provider
    from studio.config import AISettings
    assert make_provider(AISettings(provider="none")) is None
    assert isinstance(make_provider(AISettings(provider="openai_compatible", model="mistral")), OpenAICompatibleProvider)
    with pytest.raises(AIError):
        make_provider(AISettings(provider="inconnu"))


def test_prompts_render():
    from studio.ai import prompts
    txt = prompts.render("system", organisation="Mind Impact", slogan="S", tone="t", level="l", difficulty="d", banned=["peur"])
    assert "peur" in txt and "JSON" in txt
