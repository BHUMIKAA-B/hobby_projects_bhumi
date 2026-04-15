import json

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from .models import CompanionMessage, LearnerSession, TopicAttemptState
from .services import (
    build_story_for_topic,
    companion_reply,
    map_concepts_from_text,
    simplify_text,
    tree_stage,
)

LBIS_THRESHOLD = 2
PROGRESS_CORRECT = 5
PROGRESS_WRONG_PENALTY = 2


def _session_key(request):
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key


def _get_learner(request):
    key = _session_key(request)
    obj, _ = LearnerSession.objects.get_or_create(session_key=key)
    return obj


@ensure_csrf_cookie
@require_GET
def home(request):
    return render(request, "app.html", {"learner": _get_learner(request)})


@require_POST
def api_simplify(request):
    try:
        body = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    text = body.get("text", "")
    lang = body.get("lang", "en")
    if lang not in ("en", "kn"):
        lang = "en"
    return JsonResponse({"simplified": simplify_text(text, lang), "lang": lang})


@require_POST
def api_concepts(request):
    ocr_text = request.POST.get("ocr_text", "")
    caption = request.POST.get("caption", "")
    merged = f"{ocr_text}\n{caption}"
    concepts = map_concepts_from_text(merged)
    return JsonResponse({"concepts": concepts, "source_preview": merged[:500]})


@require_POST
def api_quiz_answer(request):
    try:
        body = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    topic_id = str(body.get("topic_id", "default"))
    correct = bool(body.get("correct"))
    learner = _get_learner(request)
    state, _ = TopicAttemptState.objects.get_or_create(
        session=learner, topic_id=topic_id
    )
    if correct:
        state.consecutive_wrong = 0
        learner.total_correct += 1
        learner.progress_points = min(100, learner.progress_points + PROGRESS_CORRECT)
    else:
        state.consecutive_wrong = min(20, state.consecutive_wrong + 1)
        learner.total_wrong += 1
        learner.progress_points = max(0, learner.progress_points - PROGRESS_WRONG_PENALTY)
    state.save()
    learner.clamp_progress()
    learner.save()
    lbis = state.consecutive_wrong >= LBIS_THRESHOLD
    hint = (
        "Last Bench mode: shorter steps + listen with audio. "
        "Try the idea as a tiny example in your own words."
        if lbis
        else "Nice try — read the hint and attempt once more."
    )
    return JsonResponse(
        {
            "lbis_active": lbis,
            "consecutive_wrong": state.consecutive_wrong,
            "support_hint": hint,
            "progress": tree_stage(learner.progress_points),
        }
    )


@require_POST
def api_companion(request):
    try:
        body = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    text = (body.get("message") or "").strip()
    learner = _get_learner(request)
    if text:
        CompanionMessage.objects.create(session=learner, role="user", content=text)
    reply = companion_reply(text)
    CompanionMessage.objects.create(session=learner, role="assistant", content=reply)
    return JsonResponse({"reply": reply})


@require_GET
def api_progress(request):
    learner = _get_learner(request)
    return JsonResponse(
        {
            "progress": tree_stage(learner.progress_points),
            "totals": {
                "correct": learner.total_correct,
                "wrong": learner.total_wrong,
            },
        }
    )


@require_POST
def api_story(request):
    try:
        body = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    topic = body.get("topic", "")
    story = build_story_for_topic(topic)
    return JsonResponse({"topic": topic, "story": story})


@require_POST
def api_reset_topic(request):
    """Optional: reset wrong streak for a topic (for demos)."""
    try:
        body = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    topic_id = str(body.get("topic_id", "default"))
    learner = _get_learner(request)
    TopicAttemptState.objects.filter(session=learner, topic_id=topic_id).update(
        consecutive_wrong=0
    )
    return JsonResponse({"ok": True, "topic_id": topic_id})
