from django.contrib.auth.models import User
from django.db import models


ROLE_CHOICES = [
    ("candidate", "Candidate"),
    ("hr", "HR"),
]


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="candidate")

    def __str__(self) -> str:
        return f"{self.user.username} ({self.role})"


class JobPost(models.Model):
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="jobs")
    title = models.CharField(max_length=200)
    location = models.CharField(max_length=100, default='不限')
    salary_range = models.CharField(max_length=50, blank=True, default='')
    experience = models.CharField(max_length=50, blank=True, default='')
    education = models.CharField(max_length=50, blank=True, default='')
    description = models.TextField()
    required_skills = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.title


class ResumeProfile(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="resumes")
    full_name = models.CharField(max_length=120)
    target_position = models.CharField(max_length=120, blank=True)
    school = models.CharField(max_length=120, blank=True)
    major = models.CharField(max_length=120, blank=True)
    education = models.TextField(blank=True)
    experiences = models.TextField(blank=True)
    certificates = models.TextField(blank=True)
    self_evaluation = models.TextField(blank=True)
    skills = models.CharField(max_length=500, blank=True)
    raw_text = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.full_name} - {self.owner.username}"


class MatchResult(models.Model):
    candidate = models.ForeignKey(User, on_delete=models.CASCADE, related_name="matches")
    resume = models.ForeignKey(ResumeProfile, on_delete=models.CASCADE, related_name="matches")
    job = models.ForeignKey(JobPost, on_delete=models.CASCADE, related_name="matches")
    score = models.FloatField(default=0)
    hr_summary = models.TextField(blank=True, default='')
    candidate_summary = models.TextField(blank=True, default='')
    missing_skills = models.CharField(max_length=500, blank=True)
    is_invited = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("resume", "job")


class InterviewSession(models.Model):
    candidate = models.ForeignKey(User, on_delete=models.CASCADE, related_name="interviews")
    job = models.ForeignKey(JobPost, on_delete=models.CASCADE, related_name="interviews")
    resume = models.ForeignKey(ResumeProfile, on_delete=models.CASCADE, related_name="interviews")
    questions = models.TextField()
    answer = models.TextField(blank=True)
    feedback = models.TextField(blank=True)
    score = models.FloatField(default=0)
    chat_history = models.TextField(default="[]", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
