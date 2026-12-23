import re

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponseForbidden
from django.shortcuts import render

from .models import Job

from resumes.models import Resume
from resumes.analyzer import (
    extract_resume_text,
    detect_skills,
)


def normalize_skill(skill):
    """Normalize skill names for consistent comparison."""

    skill = skill.lower().strip()
    skill = re.sub(r"\s+", " ", skill)

    aliases = {
        "js": "javascript",
        "html5": "html",
        "css3": "css",
        "py": "python",
        "rest apis": "rest api",
        "restful api": "rest api",
        "restful apis": "rest api",
        "postgresql": "postgres",
        "scikit-learn": "scikit learn",
    }

    return aliases.get(skill, skill)


def extract_skills(text):
    """Extract skills from comma, semicolon or line-separated text."""

    if not text:
        return []

    skills = re.split(r"[,;\n|]+", text)

    result = []
    seen = set()

    for skill in skills:
        skill = skill.strip()

        if not skill:
            continue

        normalized = normalize_skill(skill)

        if normalized and normalized not in seen:
            result.append(skill)
            seen.add(normalized)

    return result


def combine_skills(*skill_lists):
    """Combine skill lists without duplicates."""

    result = []
    seen = set()

    for skill_list in skill_lists:
        for skill in skill_list:

            skill = str(skill).strip()

            if not skill:
                continue

            normalized = normalize_skill(skill)

            if normalized not in seen:
                result.append(skill)
                seen.add(normalized)

    return result


def get_job_required_skills(job):
    """
    Get required skills from the recruiter's skills field.
    If that field is empty, detect known skills from job details.
    """

    required_skills = []

    if job.skills_required:

        # Detect known skills even when they are space-separated.
        detected = detect_skills(job.skills_required)

        # Also support custom comma-separated skills.
        separated = extract_skills(job.skills_required)

        required_skills = combine_skills(
            detected,
            separated
        )

    if not required_skills:

        job_text = " ".join([
            job.title or "",
            job.description or "",
            job.requirements or "",
            job.category or "",
        ])

        required_skills = detect_skills(job_text)

    return required_skills


def calculate_match(user_skills, job):
    """Calculate candidate-job skill matching percentage."""

    user_skill_set = {
        normalize_skill(skill)
        for skill in user_skills
    }

    required_skills = get_job_required_skills(job)

    if not required_skills:
        return {
            "score": 0,
            "matched": [],
            "missing": [],
        }

    matched = []
    missing = []

    for skill in required_skills:

        normalized = normalize_skill(skill)

        if normalized in user_skill_set:
            matched.append(skill)
        else:
            missing.append(skill)

    score = round(
        (len(matched) / len(required_skills)) * 100
    )

    return {
        "score": score,
        "matched": matched,
        "missing": missing,
    }


@login_required
def recommended_jobs(request):

    # Candidate-only access.
    profile = getattr(request.user, "profile", None)

    if profile and profile.role != "candidate":
        return HttpResponseForbidden(
            "This page is available for candidates only."
        )

    # Read candidate's uploaded resume.
    resume = Resume.objects.filter(
        user=request.user
    ).first()

    resume_skills = []
    resume_error = ""

    if resume and resume.resume_file:

        try:
            resume_text = extract_resume_text(
                resume.resume_file
            )

            resume_skills = detect_skills(
                resume_text
            )

        except ValueError as error:
            resume_error = str(error)

        except Exception:
            resume_error = (
                "Unable to read your resume. "
                "Please upload a valid PDF resume."
            )

    # Optional manual skills entered by the candidate.
    manual_skills_text = request.GET.get(
        "skills",
        ""
    ).strip()

    manual_skills = extract_skills(
        manual_skills_text
    )

    # Automatically use resume skills and add manual skills.
    user_skills = combine_skills(
        resume_skills,
        manual_skills
    )

    recommendations = []

    if user_skills:

        jobs = Job.objects.filter(
            is_active=True
        ).select_related("recruiter")

        for job in jobs:

            match_result = calculate_match(
                user_skills,
                job
            )

            if match_result["score"] > 0:

                recommendations.append({
                    "job": job,
                    "score": match_result["score"],
                    "matched": match_result["matched"],
                    "missing": match_result["missing"],
                })

        # Highest matching jobs appear first.
        recommendations.sort(
            key=lambda item: (
                item["score"],
                item["job"].created_at
            ),
            reverse=True
        )

    paginator = Paginator(
        recommendations,
        6
    )

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    context = {
        # Keep existing template context variables.
        "user_skills": ", ".join(user_skills),
        "page_obj": page_obj,
        "total_recommendations": len(recommendations),
        "has_searched": bool(user_skills),

        # Additional resume information.
        "resume": resume,
        "resume_uploaded": bool(
            resume and resume.resume_file
        ),
        "resume_skills": resume_skills,
        "resume_error": resume_error,
        "manual_skills": manual_skills_text,
        "skills_source": (
            "resume" if resume_skills else "manual"
        ),
    }

    return render(
        request,
        "jobs/recommendations.html",
        context
    )