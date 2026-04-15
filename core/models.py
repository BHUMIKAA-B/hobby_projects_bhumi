from django.db import models


class LearnerSession(models.Model):
    """Anonymous learner tied to Django session key (cached in default DB)."""

    session_key = models.CharField(max_length=64, unique=True, db_index=True)
    progress_points = models.PositiveSmallIntegerField(default=0)
    total_correct = models.PositiveIntegerField(default=0)
    total_wrong = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-updated_at"]

    def clamp_progress(self):
        self.progress_points = min(100, max(0, self.progress_points))


class TopicAttemptState(models.Model):
    """Tracks consecutive wrong answers per topic for LBIS (Last Bench mode)."""

    session = models.ForeignKey(
        LearnerSession, on_delete=models.CASCADE, related_name="topic_states"
    )
    topic_id = models.CharField(max_length=128, db_index=True)
    consecutive_wrong = models.PositiveSmallIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["session", "topic_id"], name="unique_session_topic"
            )
        ]


class CompanionMessage(models.Model):
    """Chat history for the student companion."""

    session = models.ForeignKey(
        LearnerSession, on_delete=models.CASCADE, related_name="companion_messages"
    )
    role = models.CharField(max_length=16)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
