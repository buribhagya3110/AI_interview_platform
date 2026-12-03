"""
modules/gemini_module.py
------------------------
All Google Gemini API interactions live here.

Responsibilities:
  1. generate_questions()  — returns 5 interview questions for a domain/difficulty
  2. evaluate_answer()     — scores a single Q&A pair and returns structured feedback

Design: pure functions, no Flask imports. Can be tested independently.
"""

import json
import re
import google.generativeai as genai
from config import ActiveConfig

# ── Configure Gemini client once ──────────────────────────────────────────
genai.configure(api_key=ActiveConfig.GEMINI_API_KEY)
_model = genai.GenerativeModel(ActiveConfig.GEMINI_MODEL)


# ─────────────────────────────────────────────────────────────────────────────
#  QUESTION GENERATION
# ─────────────────────────────────────────────────────────────────────────────

def generate_questions(domain: str, difficulty: str) -> list[dict]:
    """
    Ask Gemini to generate QUESTIONS_PER_SESSION interview questions.

    Returns a list of dicts:
        [{"question_id": 1, "question_text": "..."}, ...]

    Raises RuntimeError if Gemini call fails or JSON is malformed.
    """
    n = ActiveConfig.QUESTIONS_PER_SESSION

    prompt = f"""You are a senior technical interviewer conducting a {difficulty}-level
interview for the topic: {domain}.

Generate exactly {n} distinct interview questions.

Rules:
- Questions must be appropriate for {difficulty} difficulty.
- Mix conceptual, practical, and scenario-based questions.
- Do NOT include answers.
- Return ONLY a valid JSON array — no markdown, no extra text.

Format:
[
  {{"question_id": 1, "question_text": "Your question here?"}},
  {{"question_id": 2, "question_text": "Your question here?"}},
  ...
]
"""
    try:
        try:
         response = _model.generate_content(prompt)

         print("=" * 60)
         print("Gemini Question Generation Response:")
         print(response)
         print("=" * 60)

         raw = response.text.strip()

        except Exception as e:
            print("=" * 60)
            print("Gemini Question Generation Error:")
            print(repr(e))
            print("=" * 60)
            raise RuntimeError(f"Question generation failed: {e}")

        # Strip markdown code fences if Gemini wraps in ```json ... ```
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

        questions = json.loads(raw)

        # Validate structure
        if not isinstance(questions, list) or len(questions) == 0:
            raise ValueError("Gemini returned empty or non-list JSON.")

        # Ensure required keys
        validated = []
        for i, q in enumerate(questions[:n], start=1):
            validated.append({
                "question_id":   q.get("question_id", i),
                "question_text": q.get("question_text", q.get("question", str(q))),
                "user_answer":   "",
                "answer_type":   "typed",
                "evaluation":    None,
            })
        return validated

    except json.JSONDecodeError as e:
        raise RuntimeError(f"Gemini returned invalid JSON: {e}\nRaw: {raw[:300]}")
    except Exception as e:
        raise RuntimeError(f"Question generation failed: {e}")


# ─────────────────────────────────────────────────────────────────────────────
#  ANSWER EVALUATION
# ─────────────────────────────────────────────────────────────────────────────

def evaluate_answer(
    domain: str,
    difficulty: str,
    question: str,
    answer: str,
    answer_type: str = "typed",
) -> dict:
    """
    Ask Gemini to evaluate the candidate's answer.

    Returns a dict:
    {
        "technical_score":     int (0-100),
        "communication_score": int (0-100),
        "confidence_score":    int (0-100),
        "overall_score":       int (0-100),
        "feedback":            str,
        "strengths":           [str, ...],
        "improvements":        [str, ...],
        "ideal_answer_hints":  str
    }
    """
    voice_note = (
        "Note: This answer was given verbally (speech-to-text). "
        "Be lenient with minor grammar issues."
        if answer_type == "voice"
        else ""
    )

    prompt = f"""You are an expert technical interviewer evaluating a candidate's answer.

Domain: {domain}
Difficulty: {difficulty}
Question: {question}
Candidate's Answer: {answer}
{voice_note}

Evaluate the answer on three dimensions and provide detailed feedback.
Return ONLY a valid JSON object — no markdown, no extra text.

JSON format:
{{
  "technical_score":     <integer 0-100>,
  "communication_score": <integer 0-100>,
  "confidence_score":    <integer 0-100>,
  "overall_score":       <integer 0-100>,
  "feedback":            "<2-3 sentence overall feedback>",
  "strengths":           ["<strength 1>", "<strength 2>"],
  "improvements":        ["<improvement 1>", "<improvement 2>"],
  "ideal_answer_hints":  "<key points a perfect answer would include>"
}}

Scoring guidelines:
- technical_score:     accuracy, depth, correctness of technical content (0-100)
- communication_score: clarity, structure, articulation (0-100)
- confidence_score:    completeness, assertiveness, no hedging (0-100)
- overall_score:       weighted average (technical 50%, communication 30%, confidence 20%)
- If the answer is empty or "I don't know", score everything 0-15.
"""
    try:
        try:
            response = _model.generate_content(prompt)

            print("=" * 60)
            print("Gemini Evaluation Response:")
            print(response)
            print("=" * 60)

            raw = response.text.strip()

        except Exception as e:
            print("=" * 60)
            print("Gemini Evaluation Error:")
            print(repr(e))
            print("=" * 60)
            raise RuntimeError(f"Answer evaluation failed: {e}")

        # Strip markdown fences
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

        evaluation = json.loads(raw)

        # Ensure all required keys with sensible defaults
        return {
            "technical_score":     _clamp(evaluation.get("technical_score", 50)),
            "communication_score": _clamp(evaluation.get("communication_score", 50)),
            "confidence_score":    _clamp(evaluation.get("confidence_score", 50)),
            "overall_score":       _clamp(evaluation.get("overall_score", 50)),
            "feedback":            evaluation.get("feedback", "No feedback available."),
            "strengths":           evaluation.get("strengths", []),
            "improvements":        evaluation.get("improvements", []),
            "ideal_answer_hints":  evaluation.get("ideal_answer_hints", ""),
        }

    except json.JSONDecodeError as e:
        raise RuntimeError(f"Gemini returned invalid JSON for evaluation: {e}")
    except Exception as e:
        raise RuntimeError(f"Answer evaluation failed: {e}")


def _clamp(value, lo: int = 0, hi: int = 100) -> int:
    """Clamp a numeric value to [lo, hi] and convert to int."""
    try:
        return max(lo, min(hi, int(value)))
    except (TypeError, ValueError):
        return 50
