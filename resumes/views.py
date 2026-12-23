
from io import BytesIO
from xml.sax.saxutils import escape
import traceback

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.files.storage import default_storage
from django.http import HttpResponse
from django.utils import timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle
)
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from accounts.models import UserProfile

from .models import Resume
from .forms import ResumeUploadForm
from .analyzer import (
    analyze_resume,
    get_supported_job_roles,
)
from .services import send_resume_improvement_email


def candidate_role_required(request):

    profile, created = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={"role": "candidate"}
    )

    if profile.role != "candidate":

        messages.error(
            request,
            "Only candidates can access resume services."
        )

        if profile.role == "recruiter":
            return redirect("recruiters:dashboard")

        return redirect("home")

    return None


@login_required
def resume_upload(request):

    access_response = candidate_role_required(request)

    if access_response:
        return access_response

    resume, created = Resume.objects.get_or_create(
        user=request.user
    )

    if request.method == "POST":

        old_file = resume.resume_file

        form = ResumeUploadForm(
            request.POST,
            request.FILES,
            instance=resume
        )

        if form.is_valid():

            updated_resume = form.save()

            if (
                old_file
                and old_file.name
                and old_file.name != updated_resume.resume_file.name
                and default_storage.exists(old_file.name)
            ):
                default_storage.delete(old_file.name)

            messages.success(
                request,
                "Resume uploaded successfully!"
            )

            return redirect("resumes:upload")

        messages.error(
            request,
            "Please correct the errors below."
        )

    else:

        form = ResumeUploadForm(instance=resume)

    context = {
        "form": form,
        "resume": resume
    }

    return render(
        request,
        "resumes/upload.html",
        context
    )


@login_required
def resume_analysis(request):

    access_response = candidate_role_required(request)

    if access_response:
        return access_response

    try:

        resume = Resume.objects.get(
            user=request.user
        )

    except Resume.DoesNotExist:

        messages.warning(
            request,
            "Please upload your resume before starting the analysis."
        )

        return redirect("resumes:upload")

    if not resume.resume_file:

        messages.warning(
            request,
            "Please upload your resume first."
        )

        return redirect("resumes:upload")

    selected_job_role = request.GET.get(
        "job_role",
        ""
    )

    available_roles = get_supported_job_roles()

    if selected_job_role not in available_roles:
        selected_job_role = ""

    try:

        analysis = analyze_resume(
            resume.resume_file,
            selected_job_role
        )

        # Send resume improvement suggestions email.
        # The service prevents duplicate notifications
        # for the same uploaded resume version.
        try:

            email_sent = send_resume_improvement_email(
                request.user,
                resume,
                analysis
            )

            if email_sent:
                print(
                    "Resume improvement email sent successfully."
                )

            else:
                print(
                    "Resume improvement email skipped or not sent."
                )

        except Exception as error:

            print(
                "RESUME IMPROVEMENT EMAIL ERROR:",
                error
            )

            traceback.print_exc()

        context = {
            "resume": resume,
            "analysis": analysis,
            "available_roles": available_roles,
            "selected_job_role": selected_job_role,
        }

        return render(
            request,
            "resumes/analysis.html",
            context
        )

    except ValueError as error:

        print("RESUME ANALYSIS VALUE ERROR:", error)
        traceback.print_exc()

        messages.error(
            request,
            str(error)
        )

        return redirect("resumes:upload")

    except Exception as error:

        print("RESUME ANALYSIS UNEXPECTED ERROR:", error)
        traceback.print_exc()

        messages.error(
            request,
            "Unable to analyze your resume. Please try again."
        )

        return redirect("resumes:upload")


@login_required
def download_analysis_pdf(request):

    access_response = candidate_role_required(request)

    if access_response:
        return access_response

    try:

        resume = Resume.objects.get(
            user=request.user
        )

        if not resume.resume_file:

            messages.warning(
                request,
                "Please upload your resume first."
            )

            return redirect("resumes:upload")

        selected_job_role = request.GET.get(
            "job_role",
            ""
        )

        available_roles = get_supported_job_roles()

        if selected_job_role not in available_roles:
            selected_job_role = ""

        analysis = analyze_resume(
            resume.resume_file,
            selected_job_role
        )

        buffer = BytesIO()

        document = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=45,
            leftMargin=45,
            topMargin=45,
            bottomMargin=45,
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Title"],
            fontSize=22,
            textColor=colors.HexColor("#253b80"),
            alignment=TA_CENTER,
            spaceAfter=12,
        )

        heading_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            fontSize=14,
            textColor=colors.HexColor("#253b80"),
            spaceBefore=15,
            spaceAfter=8,
        )

        normal_style = styles["BodyText"]

        story = []

        story.append(
            Paragraph(
                "JobConnect - AI Resume Analysis Report",
                title_style
            )
        )

        candidate_name = escape(
            request.user.get_full_name() or request.user.username
        )

        story.append(
            Paragraph(
                f"Candidate: {candidate_name}",
                normal_style
            )
        )

        generated_time = timezone.localtime().strftime(
            "%d %b %Y, %I:%M %p"
        )

        story.append(
            Paragraph(
                f"Generated: {generated_time}",
                normal_style
            )
        )

        story.append(Spacer(1, 15))

        story.append(
            Paragraph("Resume Overview", heading_style)
        )

        overview_data = [
            ["Resume Score", f"{analysis.get('score', 0)}%"],
            ["Total Words", str(analysis.get("word_count", 0))],
            [
                "Education",
                "Found" if analysis.get("education_found") else "Not detected"
            ],
            [
                "Experience",
                "Found" if analysis.get("experience_found") else "Not detected"
            ],
            [
                "Projects",
                "Found" if analysis.get("projects_found") else "Not detected"
            ],
        ]

        overview_table = Table(
            overview_data,
            colWidths=[180, 280]
        )

        overview_table.setStyle(
            TableStyle([
                (
                    "BACKGROUND",
                    (0, 0),
                    (0, -1),
                    colors.HexColor("#e8edff")
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, -1),
                    colors.HexColor("#253b80")
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.lightgrey
                ),
                (
                    "PADDING",
                    (0, 0),
                    (-1, -1),
                    8
                ),
            ])
        )

        story.append(overview_table)

        story.append(
            Paragraph("Detected Skills", heading_style)
        )

        detected_skills = analysis.get("skills", [])

        story.append(
            Paragraph(
                escape(", ".join(map(str, detected_skills)))
                if detected_skills
                else "No skills detected.",
                normal_style
            )
        )

        story.append(
            Paragraph(
                "Recommended Skills to Improve",
                heading_style
            )
        )

        missing_skills = analysis.get("missing_skills", [])

        story.append(
            Paragraph(
                escape(", ".join(map(str, missing_skills)))
                if missing_skills
                else "No missing skills detected.",
                normal_style
            )
        )

        job_match = analysis.get("job_match")

        if job_match:

            story.append(
                Paragraph(
                    "Job Role-Based Skill Match",
                    heading_style
                )
            )

            story.append(
                Paragraph(
                    f"Selected Role: {escape(str(job_match.get('job_role', '')))}",
                    normal_style
                )
            )

            story.append(
                Paragraph(
                    f"Job Match Percentage: {job_match.get('match_percentage', 0)}%",
                    normal_style
                )
            )

            matched_skills = job_match.get(
                "matched_skills",
                []
            )

            story.append(
                Paragraph(
                    "Matched Skills: "
                    + (
                        escape(", ".join(map(str, matched_skills)))
                        if matched_skills
                        else "None"
                    ),
                    normal_style
                )
            )

            job_missing_skills = job_match.get(
                "missing_skills",
                []
            )

            story.append(
                Paragraph(
                    "Missing Skills: "
                    + (
                        escape(", ".join(map(str, job_missing_skills)))
                        if job_missing_skills
                        else "None"
                    ),
                    normal_style
                )
            )

            story.append(
                Paragraph(
                    "Skill-wise Learning Recommendations",
                    heading_style
                )
            )

            recommendations = job_match.get(
                "learning_recommendations",
                []
            )

            if recommendations:

                for item in recommendations:

                    skill = escape(str(item.get("skill", "")))
                    tip = escape(str(item.get("tip", "")))

                    story.append(
                        Paragraph(
                            f"<b>{skill}:</b> {tip}",
                            normal_style
                        )
                    )

                    story.append(Spacer(1, 6))

            else:

                story.append(
                    Paragraph(
                        "No additional learning recommendations.",
                        normal_style
                    )
                )

            story.append(
                Paragraph(
                    "Recommended Resume Keywords",
                    heading_style
                )
            )

            keywords = job_match.get(
                "recommended_keywords",
                []
            )

            story.append(
                Paragraph(
                    escape(", ".join(map(str, keywords)))
                    if keywords
                    else "No keywords available.",
                    normal_style
                )
            )

            story.append(
                Paragraph(
                    "Job-specific Improvement Plan",
                    heading_style
                )
            )

            for tip in analysis.get("job_improvement_tips", []):

                story.append(
                    Paragraph(
                        escape(str(tip)),
                        normal_style
                    )
                )

                story.append(Spacer(1, 5))

        story.append(
            Paragraph(
                "General Improvement Suggestions",
                heading_style
            )
        )

        for suggestion in analysis.get("suggestions", []):

            story.append(
                Paragraph(
                    escape(str(suggestion)),
                    normal_style
                )
            )

            story.append(Spacer(1, 5))

        story.append(Spacer(1, 20))

        story.append(
            Paragraph(
                "Disclaimer: This report uses keyword-based resume analysis. "
                "The score and job match percentage are estimates, not actual "
                "employer ATS scores or guarantees of job selection.",
                styles["Italic"]
            )
        )

        document.build(story)

        pdf = buffer.getvalue()
        buffer.close()

        response = HttpResponse(
            pdf,
            content_type="application/pdf"
        )

        response["Content-Disposition"] = (
            'attachment; filename="JobConnect_Resume_Analysis.pdf"'
        )

        return response

    except Resume.DoesNotExist:

        messages.warning(
            request,
            "Please upload your resume first."
        )

        return redirect("resumes:upload")

    except Exception as error:

        print("PDF DOWNLOAD ERROR:", error)
        traceback.print_exc()

        messages.error(
            request,
            "Unable to generate the PDF report. Please try again."
        )

        return redirect("resumes:analysis")
