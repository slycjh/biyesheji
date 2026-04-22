from django.contrib import admin

from .models import InterviewSession, JobPost, MatchResult, ResumeProfile


admin.site.register(JobPost)
admin.site.register(ResumeProfile)
admin.site.register(MatchResult)
admin.site.register(InterviewSession)
