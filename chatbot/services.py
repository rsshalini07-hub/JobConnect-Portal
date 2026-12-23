import re


def generate_response(message):

    message = message.lower().strip()
    message = re.sub(r"\s+", " ", message)
    message = re.sub(r"[^\w\s]", "", message)

    def contains(*keywords):
        return any(keyword in message for keyword in keywords)

    # 1. Greetings - hi, hii, hiii, hello, heyyy
    if re.fullmatch(r"h+i+", message):
        return "Hi! Welcome to JobConnect. How can I help you today?"

    if re.fullmatch(r"he+y+", message):
        return "Hey! How can I help you with your career today?"

    if re.fullmatch(r"hell+o+", message):
        return "Hello! Welcome to JobConnect. How can I assist you?"

    greetings = {
        "hi": "Hi! Welcome to JobConnect. How can I help you today?",
        "hello": "Hello! Welcome to JobConnect. How can I assist you?",
        "hey": "Hey! How can I help you with your career today?",
        "good morning": "Good morning! Welcome to JobConnect.",
        "good afternoon": "Good afternoon! How can I help you?",
        "good evening": "Good evening! How can I assist you?",
    }

    if message in greetings:
        return greetings[message]

    # 2. Small Talk
    if contains("how are you", "how are u"):
        return (
            "I'm doing great! Thanks for asking. "
            "I'm here to help you with your career and job search."
        )

    if contains("who are you", "what are you"):
        return (
            "I'm JobConnect Assistant, your virtual career assistant. "
            "I can help you with jobs, resumes, applications and interview preparation."
        )

    if contains("what can you do", "your features", "how can you help"):
        return (
            "I can help you find jobs, upload resumes, track applications, "
            "prepare for interviews, explore career options and understand JobConnect features."
        )

    if contains("your name", "what is your name"):
        return "I'm JobConnect Assistant, your personal career support assistant."

    if contains("are you human", "are you a human", "are you a robot"):
        return (
            "I'm an AI-powered virtual assistant created to help "
            "JobConnect users with career-related questions."
        )

    if contains("good night"):
        return "Good night! Keep working towards your career goals. See you soon!"

    if contains("bye", "goodbye", "see you"):
        return "Goodbye! Best wishes for your career journey. Visit JobConnect again!"

    # 3. Fresher Career Guidance
    if contains("fresher", "freshers", "new graduate", "no experience"):
        return (
            "As a fresher, start by building strong technical skills, "
            "creating practical projects, preparing a professional resume, "
            "and applying for entry-level jobs and internships. "
            "JobConnect can help you explore suitable opportunities."
        )

    # 4. Skill-Based Job Suggestions
    if contains(
        "suitable for my skills",
        "job is suitable",
        "what job is suitable",
        "suitable job",
        "jobs for my skills",
        "based on my skills",
        "which job",
        "job recommendations",
        "career options"
    ):
        return (
            "You can explore jobs based on your skills. "
            "For Python, Django and MySQL, consider Python Developer, "
            "Django Developer, Backend Developer and Python Full Stack Developer roles. "
            "Update your profile and skills to get better job recommendations."
        )

    # 5. Python Roadmap
    if contains(
        "python roadmap",
        "learn python",
        "python learning",
        "python developer roadmap",
        "django roadmap",
        "how to become python developer"
    ):
        return (
            "Python Developer Roadmap:\n"
            "1. Learn Python fundamentals.\n"
            "2. Practice OOP concepts.\n"
            "3. Learn SQL and MySQL.\n"
            "4. Learn HTML, CSS and JavaScript.\n"
            "5. Learn Django and Django REST Framework.\n"
            "6. Build real-world projects.\n"
            "7. Upload projects to GitHub and prepare your resume."
        )

    # 6. Job Search
    if contains(
        "find job",
        "find jobs",
        "search job",
        "search jobs",
        "available jobs",
        "browse jobs",
        "job vacancies",
        "job openings"
    ):
        return (
            "To find jobs, open the Find Jobs section. "
            "You can search using job title, skills, location and employment type. "
            "Select a suitable job to view its details and apply."
        )

    # 7. Application Status
    if contains(
        "application status",
        "track application",
        "track my application",
        "my application status",
        "check application",
        "check my application",
        "application progress",
        "where is my application"
    ):
        return (
            "To track your application, open your Candidate Dashboard "
            "and select My Applications. You can check the current status "
            "of each application there."
        )

    # 8. Job Application
    if contains(
        "apply",
        "application",
        "applying",
        "how to apply",
        "job apply"
    ):
        return (
            "To apply for a job, open Find Jobs, select the job you are interested in, "
            "review the job description and requirements, and click Apply Now. "
            "Make sure your profile and resume are updated before applying."
        )

    # 9. Resume Analysis
    if contains(
        "resume analysis",
        "analyze resume",
        "analyse resume",
        "resume score",
        "resume match",
        "resume suggestions",
        "improve my resume",
        "resume improvement"
    ):
        return (
            "Our AI Resume Analyzer helps you identify missing skills, "
            "check your resume against job requirements and improve your resume. "
            "Upload your resume and select a suitable job to get suggestions."
        )

    # 10. Resume Upload
    if contains("resume", "cv", "upload my resume", "upload resume", "add resume"):
        return (
            "To upload your resume, open your Candidate Dashboard "
            "and go to the Resume section. Select your resume file and upload it. "
            "Keep your resume updated with your latest skills and projects."
        )

    # 11. Interview Preparation
    if contains(
        "prepare for interview",
        "preparation for interview",
        "how to prepare for interview",
        "how can i prepare",
        "interview preparation",
        "interview tips",
        "prepare interview"
    ):
        return (
            "Here are some interview preparation tips:\n"
            "1. Understand the company and job role.\n"
            "2. Revise Python, Django, SQL and other required skills.\n"
            "3. Practice technical and coding questions.\n"
            "4. Prepare a short self-introduction.\n"
            "5. Explain your projects confidently.\n"
            "6. Practice common HR questions."
        )

    # 12. General Interview
    if contains(
        "interview",
        "interviews",
        "interview schedule",
        "interview date",
        "interview time"
    ):
        return (
            "You can check your interview details in your Candidate Dashboard "
            "or Notifications section. Make sure to check your registered email "
            "for interview updates."
        )

    # 13. Assessments
    if contains("assessment", "assessments", "test", "online test", "aptitude"):
        return (
            "Some companies conduct aptitude tests, technical assessments "
            "or coding tests during recruitment. Practice aptitude, programming "
            "and problem-solving questions to prepare."
        )

    # 14. Job Offers
    if contains("job offer", "job offers", "my offers", "check my offers",
                "offer letter", "offer status"):
        return (
            "You can check your job offer updates through your Candidate Dashboard "
            "and Notifications section. Check your registered email for important updates."
        )

    # 15. Notifications
    if contains(
        "notification",
        "notifications",
        "reminder",
        "reminders",
        "email alert",
        "email notification"
    ):
        return (
            "JobConnect notifications help you stay updated about new job opportunities, "
            "application updates, interview reminders and other important activities. "
            "Check your Notifications section regularly."
        )

    # 16. Saved Jobs
    if contains("saved job", "saved jobs", "bookmark", "bookmarked jobs", "save job"):
        return (
            "You can view your saved jobs in the Saved Jobs section "
            "of your Candidate Dashboard. Open a saved job whenever you are ready to apply."
        )

    # 17. Recruiter
    if contains(
        "recruiter",
        "recruiters",
        "post a job",
        "job posting",
        "hire candidates",
        "company registration"
    ):
        return (
            "Recruiters can register on JobConnect, complete their company profile "
            "and post job opportunities. They can manage job postings and review candidate applications."
        )

    # 18. Registration
    if contains("register", "registration", "sign up", "signup",
                "create account", "new account"):
        return (
            "To register, click Register on the JobConnect homepage. "
            "Enter your details, choose your account type and submit the registration form. "
            "After registration, log in to your account."
        )

    # 19. Login
    if contains("login", "log in", "sign in", "signin", "forgot password", "password"):
        return (
            "To log in, click Login on the homepage and enter your registered "
            "username and password. If you cannot access your account, "
            "use the password recovery option if available."
        )

    # 20. Profile
    if contains("profile", "update profile", "edit profile",
                "profile completion", "my details"):
        return (
            "To update your profile, open your Candidate Dashboard "
            "and select Profile. Add your personal details, education, skills "
            "and other information to improve your profile."
        )

    # 21. Contact
    if contains("contact", "support", "help center", "customer service"):
        return (
            "For assistance, please visit the Contact Us section on JobConnect "
            "or use the available support details."
        )

    # 22. Thanks
    if contains("thank you", "thanks", "thank u"):
        return "You're welcome! Happy job hunting with JobConnect."

    # 23. Default Response
    return (
        "I'm your JobConnect Career Assistant. I can help you with job searching, "
        "applications, resume uploads, resume analysis, interview preparation, "
        "job offers, notifications and career guidance. "
        "Please ask me a question related to these topics."
    )