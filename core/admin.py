from django.contrib import admin

from .models import CompanionMessage, LearnerSession, TopicAttemptState


class TopicAttemptStateInline(admin.TabularInline):
    model = TopicAttemptState
    extra = 0


@admin.register(LearnerSession)
class LearnerSessionAdmin(admin.ModelAdmin):
    list_display = ("session_key", "progress_points", "total_correct", "total_wrong", "updated_at")
    inlines = [TopicAttemptStateInline]


@admin.register(CompanionMessage)
class CompanionMessageAdmin(admin.ModelAdmin):
    list_display = ("session", "role", "created_at")
    list_filter = ("role",)
