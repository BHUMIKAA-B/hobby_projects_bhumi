from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("api/simplify/", views.api_simplify, name="api_simplify"),
    path("api/concepts/", views.api_concepts, name="api_concepts"),
    path("api/quiz/answer/", views.api_quiz_answer, name="api_quiz_answer"),
    path("api/companion/", views.api_companion, name="api_companion"),
    path("api/progress/", views.api_progress, name="api_progress"),
    path("api/story/", views.api_story, name="api_story"),
    path("api/reset-topic/", views.api_reset_topic, name="api_reset_topic"),
]
