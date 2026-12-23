
import pymupdf
import re


SKILLS_DATABASE = [
    "Python", "Java", "JavaScript", "HTML", "CSS",
    "Django", "Flask", "React", "Node.js",
    "MySQL", "SQL", "MongoDB", "PostgreSQL",
    "REST API", "Git", "GitHub", "Bootstrap",
    "Machine Learning", "Data Analysis", "Pandas",
    "NumPy", "Scikit-learn", "AWS", "Docker",
    "Linux", "C++", "C",
]


# Skill variations and aliases
SKILL_ALIASES = {
    "HTML": [
        r"\bHTML5?\b",
    ],
    "CSS": [
        r"\bCSS3?\b",
    ],
    "React": [
        r"\bReact(?:\.js)?\b",
    ],
    "Node.js": [
        r"\bNode\.js\b",
    ],
    "REST API": [
        r"\bREST\s*APIs?\b",
        r"\bRESTful\s*APIs?\b",
        r"\bDjango\s+REST\s+Framework\b",
        r"\bDRF\b",
    ],
    "Scikit-learn": [
        r"\bScikit[\s-]?learn\b",
    ],
}


JOB_ROLES = {
    "Python Developer": [
        "Python", "Django", "Flask", "MySQL",
        "SQL", "REST API", "Git",
    ],

    "Frontend Developer": [
        "HTML", "CSS", "JavaScript",
        "React", "Bootstrap", "Git",
    ],

    "Full Stack Developer": [
        "Python", "Django", "HTML", "CSS",
        "JavaScript", "React", "MySQL",
        "REST API", "Git",
    ],

    "Data Analyst": [
        "Python", "SQL", "MySQL",
        "Pandas", "NumPy", "Data Analysis",
    ],

    "Java Developer": [
        "Java", "SQL", "MySQL",
        "REST API", "Git",
    ],

    "Machine Learning Engineer": [
        "Python", "Machine Learning",
        "Pandas", "NumPy", "Scikit-learn", "SQL",
    ],
}


SKILL_LEARNING_TIPS = {
    "Python": "Practice Python fundamentals, functions, OOP and problem-solving.",
    "Django": "Learn Django models, views, templates, forms and authentication.",
    "Flask": "Practice building web applications and REST APIs using Flask.",
    "MySQL": "Improve SQL queries, joins, relationships and database design.",
    "SQL": "Practice SELECT, JOIN, GROUP BY and subqueries.",
    "REST API": "Learn HTTP methods, JSON, API authentication and Django REST Framework.",
    "Git": "Practice Git commands, branching, commits and GitHub collaboration.",
    "HTML": "Improve semantic HTML and accessible page structure.",
    "CSS": "Practice Flexbox, Grid, responsive layouts and styling.",
    "JavaScript": "Learn DOM manipulation, events, promises and ES6 features.",
    "React": "Practice components, props, state and React hooks.",
    "Bootstrap": "Learn responsive layouts and Bootstrap components.",
    "Pandas": "Practice data cleaning, filtering and data manipulation.",
    "NumPy": "Learn arrays, indexing and numerical operations.",
    "Data Analysis": "Practice exploratory data analysis and data visualization.",
    "Java": "Practice OOP, collections, exception handling and coding problems.",
    "Machine Learning": "Learn supervised learning, model training and evaluation.",
    "Scikit-learn": "Practice preprocessing, model selection and evaluation.",
}


JOB_KEYWORDS = {
    "Python Developer": [
        "Python Development",
        "Django Applications",
        "REST API Development",
        "Database Management",
        "Backend Development",
    ],

    "Frontend Developer": [
        "Responsive Web Design",
        "HTML and CSS",
        "JavaScript Development",
        "React Components",
        "Frontend Development",
    ],

    "Full Stack Developer": [
        "Full Stack Development",
        "Frontend Integration",
        "Backend Development",
        "REST API Integration",
        "Database Management",
    ],

    "Data Analyst": [
        "Data Cleaning",
        "Exploratory Data Analysis",
        "Data Visualization",
        "SQL Queries",
        "Data Reporting",
    ],

    "Java Developer": [
        "Java Programming",
        "Object-Oriented Programming",
        "Database Connectivity",
        "Backend Development",
        "REST API Development",
    ],

    "Machine Learning Engineer": [
        "Machine Learning Models",
        "Data Preprocessing",
        "Model Evaluation",
        "Predictive Analysis",
        "Feature Engineering",
    ],
}


def get_supported_job_roles():
    return list(JOB_ROLES.keys())


def extract_resume_text(resume_file):
    try:
        resume_file.open("rb")
        pdf_content = resume_file.read()

        with pymupdf.open(
            stream=pdf_content,
            filetype="pdf"
        ) as pdf:

            extracted_text = ""

            for page in pdf:
                extracted_text += page.get_text()

        return extracted_text

    except Exception as error:
        raise ValueError(
            "Unable to read this PDF resume. Please upload a valid PDF."
        ) from error

    finally:
        resume_file.close()


def detect_skills(text):
    detected_skills = []

    for skill in SKILLS_DATABASE:

        patterns = SKILL_ALIASES.get(
            skill,
            [rf"\b{re.escape(skill)}\b"]
        )

        for pattern in patterns:
            if re.search(pattern, text, flags=re.IGNORECASE):
                detected_skills.append(skill)
                break

    return detected_skills


def analyze_job_match(detected_skills, job_role):

    if not job_role or job_role not in JOB_ROLES:
        return None

    required_skills = JOB_ROLES[job_role]

    detected_lower = {
        skill.lower() for skill in detected_skills
    }

    matched_skills = [
        skill for skill in required_skills
        if skill.lower() in detected_lower
    ]

    missing_skills = [
        skill for skill in required_skills
        if skill.lower() not in detected_lower
    ]

    total_required = len(required_skills)

    match_percentage = round(
        (len(matched_skills) / total_required) * 100
    ) if total_required else 0

    learning_recommendations = []

    for skill in missing_skills:
        learning_recommendations.append({
            "skill": skill,
            "tip": SKILL_LEARNING_TIPS.get(
                skill,
                f"Learn and practice {skill} with practical projects."
            )
        })

    recommended_keywords = JOB_KEYWORDS.get(
        job_role,
        []
    )

    return {
        "job_role": job_role,
        "match_percentage": match_percentage,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "required_count": total_required,
        "matched_count": len(matched_skills),
        "learning_recommendations": learning_recommendations,
        "recommended_keywords": recommended_keywords,
    }


def analyze_resume(resume_file, job_role=None):

    text = extract_resume_text(resume_file)

    if not text.strip():
        raise ValueError(
            "No readable text found. Please upload a text-based PDF resume."
        )

    text_lower = text.lower()

    detected_skills = detect_skills(text)

    education_found = any(
        word in text_lower
        for word in ["education", "qualification", "degree"]
    )

    experience_found = any(
        word in text_lower
        for word in ["experience", "internship", "work history"]
    )

    projects_found = any(
        word in text_lower
        for word in ["projects", "project"]
    )

    recommended_skills = [
        "Python", "Django", "JavaScript", "HTML",
        "CSS", "MySQL", "REST API", "Git",
    ]

    detected_lower = {
        skill.lower() for skill in detected_skills
    }

    missing_skills = [
        skill for skill in recommended_skills
        if skill.lower() not in detected_lower
    ]

    skill_score = min(len(detected_skills) * 5, 40)

    education_score = 20 if education_found else 0
    experience_score = 15 if experience_found else 0
    projects_score = 15 if projects_found else 0
    length_score = 10 if len(text.split()) >= 100 else 5

    total_score = (
        skill_score
        + education_score
        + experience_score
        + projects_score
        + length_score
    )

    suggestions = []

    if not education_found:
        suggestions.append(
            "Add a clear Education section with your degree and institution."
        )

    if not experience_found:
        suggestions.append(
            "Include internship or work experience with your responsibilities."
        )

    if not projects_found:
        suggestions.append(
            "Add academic or personal projects with technologies used."
        )

    if missing_skills:
        suggestions.append(
            "Consider adding relevant skills you genuinely know: "
            + ", ".join(missing_skills)
        )

    if len(text.split()) < 100:
        suggestions.append(
            "Add more relevant details about your education, skills and projects."
        )

    if not suggestions:
        suggestions.append(
            "Your resume has a good basic structure. Keep your information updated."
        )

    job_match = analyze_job_match(
        detected_skills,
        job_role
    )

    job_improvement_tips = []

    if job_match:

        if job_match["missing_skills"]:
            job_improvement_tips.append(
                "Focus on learning the missing technical skills for "
                + job_role + "."
            )

        if not projects_found:
            job_improvement_tips.append(
                "Create at least one practical project related to "
                + job_role + "."
            )

        if not experience_found:
            job_improvement_tips.append(
                "Highlight relevant internships, training or practical experience."
            )

        if not job_improvement_tips:
            job_improvement_tips.append(
                "Your resume matches the selected role well. "
                "Keep adding relevant projects and achievements."
            )

    return {
        "score": total_score,
        "skills": detected_skills,
        "missing_skills": missing_skills,
        "education_found": education_found,
        "experience_found": experience_found,
        "projects_found": projects_found,
        "word_count": len(text.split()),
        "suggestions": suggestions,
        "job_match": job_match,
        "job_improvement_tips": job_improvement_tips,
    }
