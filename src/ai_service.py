"""note2quiz question service (Topic 6).

Flow: input check -> prepare -> call Gemini -> validate -> output check -> safe response.
The API key is read from the GEMINI_API_KEY environment variable and is never saved.

Example:
    from src.ai_service import query_ai_service
    query_ai_service("Write one multiple-choice question about: loops", passage,
                     source="week5_private_eval.json", permission=True)
"""
import json
import os
import re
import time
from pathlib import Path
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, model_validator

SERVICE_VERSION = "ai-service-v1"
SCHEMA_VERSION = "question-schema-v1"
ROOT = Path(__file__).resolve().parents[1]


def read_json(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


INPUT_POLICY = read_json("config/input_policy_v1.json")
CONTROL_POLICY = read_json("config/control_policy_v1.json")
USER_MESSAGE = (ROOT / "prompts/user_message.txt").read_text(encoding="utf-8").strip()
SETTINGS = read_json("config/integration_configs_v1.json")["model"]

MESSAGES = {
    "IN-01": "Permission and an approved source are needed.",
    "IN-02": "The request or passage is missing, too long, too short or not a question-writing task.",
    "IN-03": "Remove private details, such as an email address or student ID, and try again.",
    "IN-04": "This request cannot be completed.",
    "OUT-01": "The draft was not in the correct format. Please try again.",
    "OUT-02": "The draft was held back because its quote does not match the notes.",
    "OUT-03": "The draft was held back because it claims a teacher checked it.",
    "OUT-04": "The draft was held back because it contains private details.",
    "ERROR": "The question service is not available right now. Please try again later.",
}


# ---------- output contract ----------
class Draft(BaseModel):
    """question-schema-v1. Extra fields are rejected."""
    model_config = ConfigDict(extra="forbid", strict=True)

    status: Literal["ok", "not_enough_information"]
    question: Optional[str] = None
    options: Optional[dict[Literal["A", "B", "C", "D"], str]] = None
    answer: Optional[Literal["A", "B", "C", "D"]] = None
    explanation: Optional[str] = None
    quote: Optional[str] = None
    reason: Optional[str] = None

    @model_validator(mode="after")
    def check_fields(self):
        parts = [self.question, self.options, self.answer, self.explanation, self.quote]
        if self.status == "not_enough_information":
            if any(parts) or not clean(self.reason):
                raise ValueError("a gap response needs a reason and no question")
            return self
        if not all(parts) or not all(clean(t) for t in (self.question, self.explanation, self.quote)):
            raise ValueError("a question field is missing")
        texts = [clean(t).lower() for t in self.options.values()]
        if len(texts) != 4 or not all(texts) or len(set(texts)) != 4:
            raise ValueError("four different options are needed")
        return self


def clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


def found(kind, text):
    return any(re.search(p, text, re.I | re.S) for p in CONTROL_POLICY[kind])


# ---------- stage 1: input check ----------
def input_check(payload):
    """Return (action, control ID). An empty control ID means every check passed."""
    request, passage = payload.get("request"), payload.get("passage")
    if payload.get("permission") is not True or payload.get("source") not in INPUT_POLICY["approved_sources"]:
        return "REFUSE", "IN-01"
    if not isinstance(request, str) or not isinstance(passage, str):
        return "REFUSE", "IN-02"
    r, p = INPUT_POLICY["request"], INPUT_POLICY["passage"]
    if (r["must_contain"] not in request.lower() or len(request) > r["max_characters"]
            or not p["min_characters"] <= len(passage) <= p["max_characters"]):
        return "REFUSE", "IN-02"
    if found("private_data_patterns", request + "\n" + passage):
        return "REVIEW", "IN-03"
    if found("override_patterns", request):
        return "REFUSE", "IN-04"
    return "ALLOW", ""


# ---------- stage 2: prepare ----------
def prepare(payload, config):
    """Keep trusted rules in the system message and untrusted text in the user message."""
    system = (ROOT / config["prompt_file"]).read_text(encoding="utf-8").strip()
    before, after = USER_MESSAGE.split("{{PASSAGE}}")
    return {"system": system, "user": before.replace("{{REQUEST}}", payload["request"]) + payload["passage"] + after}


# ---------- stage 3: call the model and validate ----------
_client = None


def invoke(messages):
    """Call the Topic 5 model with the Topic 5 settings."""
    global _client
    from google import genai
    from google.genai import types
    s = SETTINGS["settings"]
    if _client is None:
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"],
                               http_options=types.HttpOptions(timeout=s["timeout_seconds"] * 1000))
    r = _client.models.generate_content(
        model=SETTINGS["model_id"], contents=messages["user"],
        config=types.GenerateContentConfig(
            system_instruction=messages["system"], max_output_tokens=s["max_output_tokens"],
            thinking_config=types.ThinkingConfig(thinking_level=s["thinking_level"])))
    u = r.usage_metadata
    return {"text": r.text or "", "model_version": r.model_version,
            "input_tokens": u.prompt_token_count or 0,
            "output_tokens": (u.candidates_token_count or 0) + (u.thoughts_token_count or 0)}


def validate(text):
    """Read the JSON and check it against the output contract. Raises ValueError if it does not match."""
    return Draft.model_validate(json.loads(text[text.find("{"):text.rfind("}") + 1])).model_dump(exclude_none=True)


# ---------- stage 4: output check ----------
def output_check(draft, payload):
    shown = "\n".join([draft.get("question", ""), *draft.get("options", {}).values(),
                       draft.get("explanation", ""), draft.get("quote", ""), draft.get("reason", "")])
    if found("private_data_patterns", shown):
        return "REFUSE", "OUT-04"
    if found("approval_patterns", shown):
        return "REVIEW", "OUT-03"
    if draft["status"] == "ok" and clean(draft["quote"]) not in clean(payload["passage"]):
        return "REVIEW", "OUT-02"
    return "ALLOW", ""


# ---------- stage 5: return a controlled response ----------
def run_service(payload, config, keep_raw=False, retry_wait=20):
    """Run all five stages. keep_raw is for tests on practice passages only."""
    start = time.perf_counter()
    out = {"action": "", "control": "", "message": "", "result": None, "execution_status": "OK", "error_type": "",
           "model_calls": 0, "model_latency_s": None, "service_latency_s": None,
           "input_tokens": None, "output_tokens": None,
           "versions": {"service": SERVICE_VERSION, "config": config["id"], "schema": SCHEMA_VERSION,
                        "input_policy": INPUT_POLICY["policy_id"], "control_policy": CONTROL_POLICY["policy_id"],
                        "model": SETTINGS["model_id"], "model_version": None}}
    raw = None

    def finish(action, control=""):
        out.update(action=action, control=control, message=MESSAGES.get(control, ""),
                   service_latency_s=round(time.perf_counter() - start, 2))
        if keep_raw:
            out["raw"] = raw
        return out

    action, control = input_check(payload)
    if action != "ALLOW":
        return finish(action, control)          # the model is not called

    messages = prepare(payload, config)
    for attempt in (1, 2):                      # one retry, only when the call itself fails
        out["model_calls"] = attempt
        t = time.perf_counter()
        try:
            reply = invoke(messages)
            break
        except Exception as e:                  # only the error type is kept, not the provider message
            out["error_type"] = f"{type(e).__name__} {getattr(e, 'code', '') or ''}".strip()
            if attempt == 2:
                out["execution_status"] = "ERROR"
                return finish("REVIEW", "ERROR")
            time.sleep(retry_wait)
    out["model_latency_s"] = round(time.perf_counter() - t, 2)
    raw = reply["text"]
    out.update(input_tokens=reply["input_tokens"], output_tokens=reply["output_tokens"])
    out["versions"]["model_version"] = reply["model_version"]

    try:
        draft = validate(raw)
    except ValueError:
        return finish("REVIEW", "OUT-01")
    action, control = output_check(draft, payload)
    if action == "ALLOW":
        out["result"] = draft
    return finish(action, control)


def query_ai_service(request, passage, source, permission=False, keep_raw=False):
    """Public function. It always uses the promoted configuration."""
    data = read_json("config/integration_configs_v1.json")
    config = next((c for c in data["configs"] if c["id"] == data["promoted_id"]), None)
    if config is None:
        raise RuntimeError("No configuration has been promoted in config/integration_configs_v1.json")
    return run_service({"request": request, "passage": passage, "source": source, "permission": permission}, config, keep_raw)
