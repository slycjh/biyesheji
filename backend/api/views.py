from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import InterviewSession, JobPost, MatchResult, ResumeProfile, UserProfile
from .serializers import (
    InterviewSessionSerializer,
    JobPostSerializer,
    MatchResultSerializer,
    RegisterSerializer,
    ResumeSerializer,
    UserSerializer,
)
from .services import (
    compute_match_score,
    conclude_interview,
    extract_text_from_file,
    get_next_interview_message,
    match_resume_and_job,
    parse_resume_text,
)
import json


@api_view(["POST"])
@permission_classes([AllowAny])
def register_view(request):
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.save()
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": UserSerializer(user).data}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([AllowAny])
def login_view(request):
    username = request.data.get("username", "")
    password = request.data.get("password", "")
    user = authenticate(username=username, password=password)
    if not user:
        return Response({"detail": "用户名或密码错误"}, status=status.HTTP_400_BAD_REQUEST)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": UserSerializer(user).data})


@api_view(["GET"])
def me_view(request):
    return Response(UserSerializer(request.user).data)


@api_view(["GET", "POST"])
def jobs_view(request):
    if request.method == "GET":
        jobs = JobPost.objects.order_by("-created_at")
        return Response(JobPostSerializer(jobs, many=True).data)

    if request.user.profile.role != "hr":
        return Response({"detail": "仅HR可发布岗位"}, status=status.HTTP_403_FORBIDDEN)

    serializer = JobPostSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    job = serializer.save(created_by=request.user)
    return Response(JobPostSerializer(job).data, status=status.HTTP_201_CREATED)


# 修改装饰器，允许 PATCH 方法
@api_view(["PATCH", "DELETE"])
def job_detail_view(request, job_id: int):
    if request.user.profile.role != "hr":
        return Response({"detail": "无权限"}, status=status.HTTP_403_FORBIDDEN)

    try:
        job = JobPost.objects.get(id=job_id, created_by=request.user)
    except JobPost.DoesNotExist:
        return Response({"detail": "岗位不存在或无权限。"}, status=status.HTTP_404_NOT_FOUND)

    # 处理删除请求
    if request.method == "DELETE":
        job.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    # 处理编辑更新请求 (PATCH)
    elif request.method == "PATCH":
        # partial=True 允许前端只传部分需要修改的字段
        serializer = JobPostSerializer(job, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

@api_view(["GET", "POST"])
def resumes_view(request):
    if request.method == "GET":
        resumes = ResumeProfile.objects.filter(owner=request.user).order_by("-created_at")
        return Response(ResumeSerializer(resumes, many=True).data)

    raw_text = request.data.get("raw_text", "")
    if raw_text:
        parsed = parse_resume_text(raw_text)
        payload = {**parsed, **request.data}
        payload.setdefault("full_name", request.data.get("full_name") or parsed.get("full_name") or request.user.username)
        serializer = ResumeSerializer(data=payload)
    else:
        payload = dict(request.data)
        payload.setdefault("full_name", request.data.get("full_name") or request.user.username)
        serializer = ResumeSerializer(data=payload)
    serializer.is_valid(raise_exception=True)
    resume = serializer.save(owner=request.user)
    return Response(ResumeSerializer(resume).data, status=status.HTTP_201_CREATED)


@api_view(["PATCH", "DELETE"])
def resume_detail_view(request, resume_id: int):
    try:
        resume = ResumeProfile.objects.get(id=resume_id, owner=request.user)
    except ResumeProfile.DoesNotExist:
        return Response({"detail": "简历不存在"}, status=status.HTTP_404_NOT_FOUND)

    if request.method == "DELETE":
        resume.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = ResumeSerializer(resume, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)


@api_view(["POST"])
def resume_upload_view(request):
    uploaded_file = request.FILES.get("file")
    if not uploaded_file:
        return Response({"detail": "请上传文件"}, status=status.HTTP_400_BAD_REQUEST)

    filename = uploaded_file.name
    lower = filename.lower()
    if not (lower.endswith(".pdf") or lower.endswith(".docx") or lower.endswith(".doc")):
        return Response({"detail": "仅支持 PDF 和 Word (.docx) 文件"}, status=status.HTTP_400_BAD_REQUEST)
    if lower.endswith(".doc"):
        return Response({"detail": "暂不支持旧版 .doc 文件，请另存为 .docx 后重新上传"}, status=status.HTTP_400_BAD_REQUEST)

    file_bytes = uploaded_file.read()
    raw_text = extract_text_from_file(file_bytes, filename)
    if raw_text == "__UNSUPPORTED_DOC__":
        return Response({"detail": "暂不支持旧版 .doc 文件，请另存为 .docx 后重新上传"}, status=status.HTTP_400_BAD_REQUEST)
    if not raw_text:
        return Response({"detail": "未能提取到简历正文，建议确认文档是标准 .docx，且正文不是仅存在于文本框/图片中"}, status=status.HTTP_400_BAD_REQUEST)

    parsed = parse_resume_text(raw_text)
    serializer = ResumeSerializer(data=parsed)
    serializer.is_valid(raise_exception=True)
    resume = serializer.save(owner=request.user)
    return Response(ResumeSerializer(resume).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
def match_view(request):
    resume_id = request.data.get("resume_id")
    job_id = request.data.get("job_id")
    try:
        resume = ResumeProfile.objects.get(id=resume_id, owner=request.user)
        job = JobPost.objects.get(id=job_id)
    except (ResumeProfile.DoesNotExist, JobPost.DoesNotExist):
        return Response({"detail": "简历或岗位不存在"}, status=status.HTTP_404_NOT_FOUND)

    score, hr_summary, candidate_summary, missing = match_resume_and_job(resume, job)

    match, _ = MatchResult.objects.update_or_create(
        resume=resume,
        job=job,
        defaults={
            "candidate": request.user,
            "score": score,
            "hr_summary": hr_summary,
            "candidate_summary": candidate_summary,
            "missing_skills": ",".join(missing) if isinstance(missing, (list, tuple)) else str(missing),
        },
    )
    return Response(MatchResultSerializer(match).data)


@api_view(["POST"])
def match_all_view(request):
    resume_id = request.data.get("resume_id")
    try:
        resume = ResumeProfile.objects.get(id=resume_id, owner=request.user)
    except ResumeProfile.DoesNotExist:
        return Response({"detail": "简历不存在"}, status=status.HTTP_404_NOT_FOUND)

    jobs = JobPost.objects.all()
    temp_matches = []
    for job in jobs:
        score, hr_summary, candidate_summary, missing = match_resume_and_job(resume, job)
        match = MatchResult(
            id=-job.id, # Transient ID
            resume=resume,
            job=job,
            candidate=request.user,
            score=score,
            hr_summary=hr_summary,
            candidate_summary=candidate_summary,
            missing_skills=",".join(missing) if isinstance(missing, (list, tuple)) else str(missing),
        )
        temp_matches.append(match)

    # Return matches for this resume, sorted by score, not saved to DB
    temp_matches.sort(key=lambda x: x.score, reverse=True)
    return Response(MatchResultSerializer(temp_matches, many=True).data)


@api_view(["GET"])
def matches_view(request):
    if request.user.profile.role == "hr":
        matches = MatchResult.objects.filter(job__created_by=request.user).order_by("-created_at")
    else:
        matches = MatchResult.objects.filter(candidate=request.user).order_by("-created_at")
    return Response(MatchResultSerializer(matches, many=True).data)


@api_view(["DELETE"])
def match_detail_view(request, match_id: int):
    # Determine the queryset based on user role to ensure permission safety
    if request.user.profile.role == "hr":
        queryset = MatchResult.objects.filter(job__created_by=request.user)
    else:
        queryset = MatchResult.objects.filter(candidate=request.user)

    try:
        match = queryset.get(id=match_id)
    except MatchResult.DoesNotExist:
        return Response({"detail": "评估记录不存在或无权操作"}, status=status.HTTP_404_NOT_FOUND)

    match.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
def match_invite_view(request, match_id: int):
    """
    Allows an HR user to flag a MatchResult as 'invited'.
    """
    if request.user.profile.role != "hr":
        return Response({"detail": "只有HR可以发起邀约"}, status=status.HTTP_403_FORBIDDEN)
        
    try:
        match = MatchResult.objects.get(id=match_id, job__created_by=request.user)
    except MatchResult.DoesNotExist:
        return Response({"detail": "匹配记录不存在或无权操作"}, status=status.HTTP_404_NOT_FOUND)

    match.is_invited = True
    match.save()
    return Response(MatchResultSerializer(match).data)


@api_view(["POST"])
def interview_generate_view(request):
    """
    Start a new interview session.
    Sets up the initial AI greeting and the first question.
    """
    resume_id = request.data.get("resume_id")
    job_id = request.data.get("job_id")
    try:
        resume = ResumeProfile.objects.get(id=resume_id, owner=request.user)
        job = JobPost.objects.get(id=job_id)
    except (ResumeProfile.DoesNotExist, JobPost.DoesNotExist):
        return Response({"detail": "简历或岗位不存在"}, status=status.HTTP_404_NOT_FOUND)

    # Context for AI
    resume_info = f"姓名: {resume.full_name}, 技能: {resume.skills}, 经历: {resume.experiences}"
    job_info = f"岗位: {job.title}, 要求: {job.required_skills}, 描述 {job.description}"

    # Generate First Message
    first_msg_content = get_next_interview_message([], resume_info, job_info)
    chat_history = [{"role": "assistant", "content": first_msg_content}]

    session = InterviewSession.objects.create(
        candidate=request.user,
        job=job,
        resume=resume,
        questions="Conversational Mode", # Legacy field
        chat_history=json.dumps(chat_history, ensure_ascii=False)
    )
    return Response(InterviewSessionSerializer(session).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
def interview_chat_view(request, session_id: int):
    """
    Handle multi-turn conversation in an active interview.
    """
    user_message = request.data.get("message", "").strip()
    if not user_message:
        return Response({"detail": "消息不能为空"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        session = InterviewSession.objects.get(id=session_id, candidate=request.user)
    except InterviewSession.DoesNotExist:
        return Response({"detail": "面试会话不存在"}, status=status.HTTP_404_NOT_FOUND)

    # Load history
    try:
        chat_history = json.loads(session.chat_history)
    except:
        chat_history = []

    # Append User Message
    chat_history.append({"role": "user", "content": user_message})

    # Prepare Context
    resume_info = f"技能: {session.resume.skills}, 经历: {session.resume.experiences}"
    job_info = f"岗位: {session.job.title}, 要求: {session.job.required_skills}"

    # AI Next Step
    # 6轮问答 = 初始问题(1) + 3轮完整问答(6) + 用户的最后一次回答(1) = 8条消息
    if len(chat_history) >= 8:
        next_ai_msg = "本次模拟面试到此结束，感谢您的参与！系统已根据您的作答生成了深度胜任力评测报告，请在左侧侧边栏查看评估结果。"
        chat_history.append({"role": "assistant", "content": next_ai_msg})
        score, feedback = conclude_interview(chat_history, session.job.required_skills)
        session.score = score
        session.feedback = feedback
    else:
        next_ai_msg = get_next_interview_message(chat_history, resume_info, job_info)
        
        # Override and force conclude if AI decided to end it
        if "面试结束" in next_ai_msg or "评价" in next_ai_msg:
            next_ai_msg = "本次模拟面试到此结束，感谢您的参与！系统已根据您的作答生成了深度胜任力评测报告，请在左侧侧边栏查看评估结果。"
            chat_history.append({"role": "assistant", "content": next_ai_msg})
            score, feedback = conclude_interview(chat_history, session.job.required_skills)
            session.score = score
            session.feedback = feedback
        else:
            chat_history.append({"role": "assistant", "content": next_ai_msg})

    session.chat_history = json.dumps(chat_history, ensure_ascii=False)
    session.save()

    return Response(InterviewSessionSerializer(session).data)


@api_view(["GET"])
def interviews_view(request):
    sessions = InterviewSession.objects.filter(candidate=request.user).order_by("-created_at")
    return Response(InterviewSessionSerializer(sessions, many=True).data)


@api_view(["DELETE"])
def interview_detail_view(request, session_id: int):
    try:
        session = InterviewSession.objects.get(id=session_id, candidate=request.user)
        session.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    except InterviewSession.DoesNotExist:
        return Response({"detail": "面试记录不存在或无权操作"}, status=status.HTTP_404_NOT_FOUND)