import io
import json
import logging
import os
import re
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

from django.conf import settings

logger = logging.getLogger(__name__)

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover
    OpenAI = None


def extract_text_from_pdf(file_bytes: bytes) -> str:
    try:
        import pdfplumber
    except ImportError:
        return ""
    text_parts = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            text_parts.append(page_text)
    return "\n".join(text_parts).strip()


def extract_text_from_docx(file_bytes: bytes) -> str:
    try:
        from docx import Document
        from docx.oxml.ns import qn
    except ImportError:
        return ""

    try:
        doc = Document(io.BytesIO(file_bytes))
    except Exception:
        logger.exception("extract_text_from_docx: failed to open document")
        return ""

    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]

    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text:
                    paragraphs.append(cell_text)

    if paragraphs:
        return "\n".join(paragraphs).strip()

    try:
        xml_root = doc.part.element
        texts = []
        for node in xml_root.iter():
            if node.tag == qn("w:t") and node.text:
                texts.append(node.text)
        if texts:
            return "\n".join(texts).strip()
    except Exception:
        logger.exception("extract_text_from_docx: XML fallback failed")

    return ""


def extract_text_from_file(file_bytes: bytes, filename: str) -> str:
    lower = filename.lower()
    if lower.endswith(".pdf"):
        return extract_text_from_pdf(file_bytes)
    if lower.endswith(".docx"):
        return extract_text_from_docx(file_bytes)
    if lower.endswith(".doc"):
        logger.warning("extract_text_from_file: unsupported legacy .doc file: %s", filename)
        return "__UNSUPPORTED_DOC__"
    return ""


def parse_resume_text(raw_text: str) -> dict:
    llm_result = _parse_resume_by_qwen(raw_text)
    if llm_result:
        return llm_result

    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    full_name = _guess_name(lines)
    target_position = ""
    school = ""
    major = ""
    education = ""
    experiences = ""
    certificates = []
    self_evaluation = ""
    skills = []

    for line in lines:
        lower = line.lower()
        if any(k in line for k in ["求职意向", "意向", "目标岗位"]):
            target_position = line.split("：", 1)[-1].split(":", 1)[-1].strip()
        if any(k in line for k in ["学校", "院校", "学院", "大学"]):
            if not school:
                school = line.split("：", 1)[-1].split(":", 1)[-1].strip()
            education += f"{line}\n"
        if any(k in line for k in ["专业"]):
            if not major:
                major = line.split("：", 1)[-1].split(":", 1)[-1].strip()
            education += f"{line}\n"
        if any(k in lower for k in ["经验", "experience", "项目", "project", "实习", "internship", "工作", "work"]):
            experiences += f"{line}\n"
        elif any(k in lower for k in ["证书", "certificate", "奖学金", "竞赛", "荣誉", "普通话", "英语"]):
            certificates.extend(_split_skills(line))
        elif any(k in lower for k in ["自我评价", "评价", "profile"]):
            self_evaluation += f"{line}\n"
        elif any(k in lower for k in ["技能", "skill", "python", "java", "sql", "vue", "django", "react", "mysql"]):
            skills.extend(_split_skills(line))

    education_text = education.strip()

    return {
        "full_name": full_name,
        "target_position": target_position,
        "school": school,
        "major": major,
        "education": education_text,
        "experiences": experiences.strip(),
        "certificates": ",".join(sorted(set(certificates))),
        "self_evaluation": self_evaluation.strip(),
        "skills": ",".join(sorted(set(skills))),
        "raw_text": raw_text,
    }


def compute_match_score(resume_skills: str, job_required_skills: str) -> Tuple[float, List[str], List[str]]:
    resume_tokens = _normalize_tokens(resume_skills)
    job_tokens = _normalize_tokens(job_required_skills)
    if not job_tokens:
        return 0.0, [], []

    overlap = sorted(set(resume_tokens).intersection(job_tokens))
    missing = sorted(set(job_tokens) - set(resume_tokens))
    score = round((len(overlap) / len(set(job_tokens))) * 100, 2)
    return score, overlap, missing


def build_match_summary(score: float, overlap: List[str], missing: List[str]) -> str:
    level = "较弱"
    if score >= 75:
        level = "较强"
    elif score >= 50:
        level = "中等"
    return (
        f"当前匹配度 {score} 分，整体属于{level}。"
        f"已匹配技能: {', '.join(overlap) if overlap else '无'}。"
        f"待补齐技能: {', '.join(missing) if missing else '无'}。"
    )


def generate_interview_questions(job_title: str, required_skills: str, resume_skills: str) -> str:
    llm_questions = _generate_questions_by_qwen(job_title, required_skills, resume_skills)
    if llm_questions:
        return llm_questions

    req = _normalize_tokens(required_skills)
    res = set(_normalize_tokens(resume_skills))
    focus = [skill for skill in req if skill not in res][:3]
    if not focus:
        focus = req[:3]
    if not focus:
        focus = ["沟通", "项目协作", "问题分析"]

    questions = [
        f"请结合一个真实项目，说明你如何应用 {focus[0]} 解决问题？",
        "如果线上系统出现性能瓶颈，你会如何定位并优化？",
        "你如何在团队协作中保障交付质量与进度？",
    ]
    if len(focus) > 1:
        questions.append(f"你对 {focus[1]} 的最佳实践有哪些？")
    return "\n".join([f"{i + 1}. {q}" for i, q in enumerate(questions)])


def evaluate_interview_answer(answer: str, required_skills: str) -> Tuple[float, str]:
    llm_eval = _evaluate_answer_by_qwen(answer, required_skills)
    if llm_eval:
        return llm_eval

    tokens = _normalize_tokens(answer)
    required = _normalize_tokens(required_skills)
    if not answer.strip():
        return 0.0, "回答为空，建议先使用 STAR 模型组织案例，再补充技术细节。"

    keyword_hit = len(set(tokens).intersection(required))
    length_score = min(len(answer) / 200, 1.0) * 40
    keyword_score = (keyword_hit / max(len(set(required)), 1)) * 60
    score = round(length_score + keyword_score, 2)

    feedback = "表达较清晰。"
    if score < 60:
        feedback = "建议补充可量化结果与关键技术细节。"
    elif score >= 80:
        feedback = "回答结构完整，案例与岗位技能契合度高。"

    return score, f"得分 {score}。{feedback}"


def _to_readable_text(value) -> str:
    if isinstance(value, list):
        lines = []
        for item in value:
            if isinstance(item, dict):
                parts = []
                for key in ("school", "company", "organization", "name", "role", "major", "degree", "description"):
                    v = item.get(key)
                    if v:
                        label_map = {
                            "school": "院校", "company": "公司", "organization": "组织",
                            "name": "项目", "role": "角色", "major": "专业",
                            "degree": "学位", "description": "描述",
                        }
                        parts.append(f"{label_map.get(key, key)}：{v}")
                start = item.get("start_date", "")
                end = item.get("end_date", "")
                if start or end:
                    parts.append(f"时间：{start} ~ {end}")
                lines.append("；".join(parts))
            else:
                lines.append(str(item))
        return "\n".join(lines)
    return str(value).strip() if value else ""


def _guess_name(lines: List[str]) -> str:
    title_keywords = {
        "个人简历", "简历", "resum", "resume", "cv", "curriculum",
        "求职", "应聘", "求职意向", "自我评价", "联系方式",
        "姓名", "name", "基本信息", "个人资料", "profile",
    }
    for line in lines[:5]:
        stripped = line.strip()
        lower = stripped.lower()
        is_title = any(k in lower for k in title_keywords)
        is_short = 2 <= len(stripped) <= 10
        is_mostly_chinese = sum(1 for c in stripped if "\u4e00" <= c <= "\u9fff") >= len(stripped) * 0.5
        if not is_title and is_short and is_mostly_chinese:
            return stripped
    for line in lines[:5]:
        stripped = line.strip()
        if stripped.startswith("姓名") or stripped.startswith("Name"):
            parts = stripped.split()
            if len(parts) > 1:
                return parts[-1].strip()
            after_colon = stripped.split("：", 1)
            if len(after_colon) > 1:
                return after_colon[1].strip()
            after_colon2 = stripped.split(":", 1)
            if len(after_colon2) > 1:
                return after_colon2[1].strip()
    return lines[0] if lines else "未命名候选人"


def _split_skills(line: str) -> List[str]:
    separators = [",", "，", "、", "|", "/", ";", "；", ":"]
    temp = line
    for sep in separators:
        temp = temp.replace(sep, " ")
    tokens = [t.strip().lower() for t in temp.split() if t.strip()]
    noise = {"技能", "skill", "skills", "技术", "掌握"}
    return [t for t in tokens if t not in noise and len(t) > 1]


def _normalize_tokens(text: str) -> List[str]:
    tokens = _split_skills(text)
    counter = Counter(tokens)
    return [t for t in counter.keys()]


def _get_qwen_client():
    api_key = getattr(settings, "QWEN_API_KEY", "") or os.getenv("QWEN_API_KEY", "")
    base_url = getattr(settings, "QWEN_BASE_URL", "") or os.getenv(
        "QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"
    )
    if not api_key or OpenAI is None:
        return None
    return OpenAI(api_key=api_key, base_url=base_url)


def _thinking_enabled() -> bool:
    return False


def _chat_json(system_prompt: str, user_prompt: str) -> Optional[Dict[str, Any]]:
    client = _get_qwen_client()
    if not client:
        return None

    model = os.getenv("QWEN_MODEL") or getattr(settings, "QWEN_MODEL", "qwen3.6-plus")
    try:
        resp = client.chat.completions.create(
            model=model,
            temperature=0.2,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            extra_body={"enable_thinking": _thinking_enabled()},
        )
        raw_text = _safe_extract_visible_content(resp)
        if not raw_text:
            logger.warning("_chat_json: AI returned empty content")
            return None
        cleaned = _strip_reasoning_artifacts(raw_text)
        logger.info("_chat_json cleaned response: %s", cleaned[:500])
        return json.loads(cleaned)
    except Exception as exc:
        logger.exception("_chat_json failed: %s", exc)
        return None


def _chat_text(system_prompt: str, user_prompt: str) -> str:
    client = _get_qwen_client()
    if not client:
        return ""

    model = os.getenv("QWEN_MODEL") or getattr(settings, "QWEN_MODEL", "qwen3.6-plus")
    try:
        resp = client.chat.completions.create(
            model=model,
            temperature=0.3,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            extra_body={"enable_thinking": _thinking_enabled()},
        )
        raw_text = _safe_extract_visible_content(resp)
        result = _strip_reasoning_artifacts(raw_text).strip()
        logger.info("_chat_text response: %s", result[:500])
        return result
    except Exception as exc:
        logger.exception("_chat_text failed: %s", exc)
        return ""


def _safe_extract_visible_content(resp: Any) -> str:
    # Only return assistant final content. Never return hidden reasoning fields.
    try:
        text = (resp.choices[0].message.content or "").strip()
    except Exception:
        text = ""
    return text


def _strip_reasoning_artifacts(text: str) -> str:
    if not text:
        return ""
    # Remove common reasoning wrappers if model accidentally includes them in visible text.
    text = re.sub(r"<think>[\s\S]*?</think>", "", text, flags=re.IGNORECASE)
    text = re.sub(r"```(?:reasoning|thought|cot)[\s\S]*?```", "", text, flags=re.IGNORECASE)
    text = re.sub(r"^\s*思考过程[:：].*$", "", text, flags=re.MULTILINE)
    return text.strip()


def _parse_resume_by_qwen(raw_text: str):
    if not raw_text.strip():
        return None

    understand_prompt = (
        "你是一位资深HR，正在阅读一份简历。"
        "请先仔细阅读并理解这份简历的全部内容，然后用自己的话总结以下要点：\n"
        "1. 这位候选人的真实姓名是什么？（注意：不要把简历标题如'个人简历'、'RESUME'当成姓名）\n"
        "2. 他的学历背景和毕业院校是什么？\n"
        "3. 他的核心工作经历和项目经历有哪些？\n"
        "4. 他掌握了哪些专业技能？\n"
        "请逐条详细总结，不要遗漏关键信息。"
    )
    understanding = _chat_text(understand_prompt, f"简历原文如下：\n{raw_text}")
    if not understanding:
        logger.warning("_parse_resume_by_qwen: understanding step returned empty")
        return None

    extract_prompt = (
        "你是简历结构化助手。"
        "下面是一份简历的原文以及HR对这份简历的理解总结。"
        "请结合原文和HR总结，提取出结构化信息。"
        "严格输出JSON对象，字段为full_name, target_position, school, major, education, experiences, certificates, self_evaluation, skills, raw_text。"
        "full_name 必须是简历中真实的人名（如张三、李明），不要提取标题词（如'个人简历'、'RESUME'、'求职意向'等）。"
        "target_position 输出求职意向。"
        "school 输出毕业院校名称。"
        "major 输出所学专业。"
        "education 只输出学历时间、GPA、排名、主修课程等，不要重复学校名称。"
        "certificates 输出证书、奖项、荣誉。"
        "self_evaluation 输出自我评价。"
        "experiences 输出工作或项目经历。"
        "skills 字段输出逗号分隔的技能关键词。"
        "禁止输出思考过程。"
    )
    user_prompt = f"【简历原文】\n{raw_text}\n\n【HR理解总结】\n{understanding}"
    data = _chat_json(extract_prompt, user_prompt)
    if not data:
        logger.warning("_parse_resume_by_qwen: extract step returned no data")
        return None

    logger.info("_parse_resume_by_qwen extracted data: %s", json.dumps(data, ensure_ascii=False)[:500])
    full_name = str(data.get("full_name", "")).strip() or "未命名候选人"
    target_position = _to_readable_text(data.get("target_position", ""))
    school = _to_readable_text(data.get("school", ""))
    major = _to_readable_text(data.get("major", ""))
    education = _to_readable_text(data.get("education", ""))
    experiences = _to_readable_text(data.get("experiences", ""))
    certificates = _to_readable_text(data.get("certificates", ""))
    self_evaluation = _to_readable_text(data.get("self_evaluation", ""))
    skills = str(data.get("skills", "")).strip()
    return {
        "full_name": full_name,
        "target_position": target_position,
        "school": school,
        "major": major,
        "education": education,
        "experiences": experiences,
        "certificates": certificates,
        "self_evaluation": self_evaluation,
        "skills": skills,
        "raw_text": raw_text,
    }


def _generate_questions_by_qwen(job_title: str, required_skills: str, resume_skills: str) -> str:
    system_prompt = (
        "你是资深技术面试官。输出4道面试题，格式为编号列表，每行一题。"
        "题目围绕岗位技能缺口和候选人背景，题目可追问。"
        "不要输出思考过程。"
    )
    user_prompt = (
        f"岗位: {job_title}\n"
        f"岗位要求技能: {required_skills}\n"
        f"候选人技能: {resume_skills}\n"
        "请给出4道高质量面试题。"
    )
    return _chat_text(system_prompt, user_prompt)


def _evaluate_answer_by_qwen(answer: str, required_skills: str):
    if not answer.strip():
        return None
    system_prompt = (
        "你是面试评分助手。"
        "请按100分制打分，并给一句改进建议。"
        "严格输出JSON对象，字段: score, feedback。score为数字。"
        "不要输出思考过程。"
    )
    user_prompt = f"岗位技能要求: {required_skills}\n候选人回答: {answer}"
    data = _chat_json(system_prompt, user_prompt)
    if not data:
        return None
    try:
        score = float(data.get("score", 0))
    except Exception:
        score = 0.0
    score = max(0.0, min(100.0, round(score, 2)))
    feedback = str(data.get("feedback", "")).strip() or "回答可继续补充量化结果和技术细节。"
    return score, f"得分 {score}。{feedback}"


def _get_langchain_llm():
    from langchain_openai import ChatOpenAI
    api_key = getattr(settings, "QWEN_API_KEY", "") or os.getenv("QWEN_API_KEY", "")
    base_url = getattr(settings, "QWEN_BASE_URL", "") or os.getenv(
        "QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"
    )
    model = getattr(settings, "QWEN_MODEL", "") or os.getenv("QWEN_MODEL", "qwen3.6-plus")
    return ChatOpenAI(
        model=model,
        api_key=api_key,
        base_url=base_url,
        temperature=0.3,
    )


def get_next_interview_message(chat_history: List[Dict], resume_info: str, job_info: str) -> str:
    from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
    from langchain_core.prompts import ChatPromptTemplate

    llm = _get_langchain_llm()

    system_prompt = (
        "你是一位资深且专业的 AI 面试官。你正在对候选人进行模拟面试。\n"
        "【面试准则】\n"
        "1. 身份：你是对应岗位的技术/业务主管，语气严谨、专业、偶有追问。\n"
        "2. 依据：基于提供的【岗位要求】和【候选人简历】进行针对性提问。\n"
        "3. 策略：不要一次性抛出多个问题。每次只提问一个相关话题。如果候选人回答简洁，你应该尝试追问细节（Deep Dive）。\n"
        "4. 节奏：面试通常包含 3-5 轮对话。如果觉得考察充分，可以礼貌地结束面试并告知用户稍后将生成报告。\n"
        "5. 格式：直接输出对话内容，不要带'面试官：'等前缀，不要输出思考过程。"
    )

    context = (
        f"【岗位需求】\n{job_info}\n\n"
        f"【候选人简历】\n{resume_info}\n\n"
        f"【注意事项】请基于以上背景，结合对话历史，给出你的下一句回复。"
    )

    messages = [SystemMessage(content=system_prompt)]

    if not chat_history:
        messages.append(HumanMessage(content=context + "\n请开始面试，向候选人打招呼并提出第一个问题。"))
    else:
        messages.append(HumanMessage(content=context))
        for msg in chat_history:
            if msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))
            else:
                messages.append(HumanMessage(content=msg["content"]))
        messages.append(HumanMessage(content="面试官请继续回复："))

    response = llm.invoke(messages)
    return response.content.strip()


def conclude_interview(chat_history: List[Dict], job_skills: str) -> Tuple[float, str]:
    from langchain_core.output_parsers import JsonOutputParser
    from langchain_core.prompts import ChatPromptTemplate

    llm = _get_langchain_llm()

    system_prompt = (
        "你是资深 HR 评估专家。请回顾整场模拟面试的对话记录，给出量化评估。\n"
        "严格输出JSON对象，包含：\n"
        "1. score: 数字，0-100。\n"
        "2. feedback: 字符串，总结候选人的表现（优势、死角、改进方向）。\n"
        "禁止输出思考过程。"
    )

    history_str = "\n".join([f"{m['role']}: {m['content']}" for m in chat_history])
    user_prompt = f"【岗位技能要求】\n{job_skills}\n\n【面试全程记录】\n{history_str}"

    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("human", "{input}"),
    ])

    parser = JsonOutputParser()
    chain = prompt | llm | parser

    try:
        data = chain.invoke({"input": user_prompt})
        score = float(data.get("score", 0))
        feedback = str(data.get("feedback", "")).strip()
        return score, feedback
    except Exception as exc:
        logger.warning("conclude_interview LangChain failed: %s", exc)
        return 0, "未能生成有效评估。"


def _match_by_qwen(resume_info: str, job_info: str) -> Optional[Dict[str, Any]]:
    system_prompt = (
        "你是资深企业HR和人岗匹配分析引擎。"
        "请对比提供的简历内容和岗位需求，分别从【招聘官视角】和【应聘者视角】输出深度的人岗匹配分析。"
        "严格遵守约束：禁止任何寒暄、问候语（如'你好'、'很高兴'），无需开头结尾套话，遇到问题直击痛点，用词专业精炼。\n"
        "严格输出JSON对象，包含以下字段：\n"
        "1. score: 数字，0-100的综合匹配分数。\n"
        "2. hr_summary: 字符串。视角：招聘官（第三人称）。要求：一针见血的背调风。直接罗列该候选人的核心技术底色、与岗位硬性门槛的差距，并给出极其客观的录用/淘汰/观望建议。\n"
        "3. candidate_summary: 字符串。视角：面试教练（第二人称‘您’）。要求：直接从您的优势切入，指出您由于哪些核心技能的错位导致匹配度受损，并给出具体的恶补或求职转向建议，具有行动指导意义。\n"
        "4. missing_skills: 字符串列表，胜任该岗位所需补齐的关键技术栈或要求（限制3-5个词）。\n"
        "禁止输出思考过程。"
    )
    user_prompt = f"【简历内容】\n{resume_info}\n\n【岗位需求】\n{job_info}"
    return _chat_json(system_prompt, user_prompt)


def match_resume_and_job(resume: Any, job: Any) -> Tuple[float, str, str, List[str]]:
    # Try AI matching first
    resume_parts = [
        f"姓名: {resume.full_name}",
        f"毕业院校: {getattr(resume, 'school', '未提供')}",
        f"所学专业: {getattr(resume, 'major', '未提供')}",
        f"最高学历: {getattr(resume, 'education', '未提供')}",
        f"求职意向: {resume.target_position}",
        f"核心技能: {resume.skills}",
        f"工作/项目项目: {resume.experiences}",
        f"自我评价: {resume.self_evaluation}"
    ]
    resume_info = "\n".join(resume_parts)
    
    job_parts = [
        f"职位标题: {job.title}",
        f"工作地点: {getattr(job, 'location', '不限')}",
        f"薪资范围: {getattr(job, 'salary_range', '面议')}",
        f"经验要求: {getattr(job, 'experience', '不限')}",
        f"学历要求: {getattr(job, 'education', '不限')}",
        f"技能要求: {job.required_skills}",
        f"详情描述: {job.description}"
    ]
    job_info = "\n".join(job_parts)
    
    ai_result = _match_by_qwen(resume_info, job_info)
    if ai_result:
        try:
            score = float(ai_result.get("score", 0))
            score = max(0.0, min(100.0, round(score, 2)))
            hr_summary = str(ai_result.get("hr_summary", "")).strip()
            candidate_summary = str(ai_result.get("candidate_summary", "")).strip()
            missing = ai_result.get("missing_skills", [])
            if not isinstance(missing, (list, tuple)):
                missing = []
            if score > 0 and hr_summary:
                return score, hr_summary, candidate_summary, [str(m) for m in missing]
        except Exception as exc:
            logger.warning("match_resume_and_job: AI parsing failed: %s", exc)

    # Fallback to reliable keyword matching
    score, overlap, missing = compute_match_score(resume.skills, job.required_skills)
    hr_summary = build_match_summary(score, overlap, missing)
    candidate_summary = hr_summary # Fallback uses same for both
    return score, hr_summary, candidate_summary, missing
