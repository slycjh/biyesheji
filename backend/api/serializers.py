from django.contrib.auth.models import User
from rest_framework import serializers

from .models import InterviewSession, JobPost, MatchResult, ResumeProfile, UserProfile


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, min_length=6)
    role = serializers.ChoiceField(choices=["candidate", "hr"])

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data["username"],
            password=validated_data["password"],
        )
        user.profile.role = validated_data["role"]
        user.profile.save()
        return user


class UserSerializer(serializers.ModelSerializer):
    role = serializers.CharField(source="profile.role")

    class Meta:
        model = User
        fields = ["id", "username", "role"]


class JobPostSerializer(serializers.ModelSerializer):
    created_by = serializers.IntegerField(source="created_by_id", read_only=True)

    class Meta:
        model = JobPost
        fields = [
            "id", 
            "title", 
            "location", 
            "salary_range", 
            "experience", 
            "education", 
            "description", 
            "required_skills", 
            "created_by", 
            "created_at"
        ]


class ResumeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResumeProfile
        fields = [
            "id",
            "full_name",
            "target_position",
            "school",
            "major",
            "education",
            "experiences",
            "certificates",
            "self_evaluation",
            "skills",
            "raw_text",
            "created_at",
        ]


class MatchResultSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source="job.title", read_only=True)
    resume_name = serializers.CharField(source="resume.full_name", read_only=True)
    candidate_name = serializers.CharField(source="candidate.username", read_only=True)
    interview_record = serializers.SerializerMethodField()

    def get_interview_record(self, obj):
        from .models import InterviewSession
        session = InterviewSession.objects.filter(
            candidate=obj.candidate, 
            resume=obj.resume, 
            job=obj.job
        ).order_by('-created_at').first()
        if session:
            return {
                "id": session.id,
                "score": session.score,
                "feedback": session.feedback,
                "created_at": session.created_at
            }
        return None

    class Meta:
        model = MatchResult
        fields = [
            "id",
            "job",
            "job_title",
            "resume",
            "resume_name",
            "candidate_name",
            "score",
            "hr_summary",
            "candidate_summary",
            "missing_skills",
            "is_invited",
            "interview_record",
            "created_at",
        ]


class InterviewSessionSerializer(serializers.ModelSerializer):
    job_title = serializers.CharField(source="job.title", read_only=True)
    chat_history = serializers.SerializerMethodField()

    class Meta:
        model = InterviewSession
        fields = [
            "id",
            "job",
            "job_title",
            "resume",
            "questions",
            "answer",
            "feedback",
            "score",
            "chat_history",
            "created_at",
        ]

    def get_chat_history(self, obj):
        import json
        if not obj.chat_history:
            return []
        if isinstance(obj.chat_history, list):
            return obj.chat_history
        try:
            return json.loads(obj.chat_history)
        except:
            return []

