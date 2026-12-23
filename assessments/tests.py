
from django.test import TestCase
from django.contrib.auth.models import User, Group

from jobs.models import Job, JobApplication
from .models import (
    Assessment,
    AssessmentQuestion,
    AssessmentOption,
)


class AssessmentModelTests(TestCase):

    def setUp(self):

        self.recruiter = User.objects.create_user(
            username="test_recruiter",
            password="test12345"
        )

        self.candidate = User.objects.create_user(
            username="test_candidate",
            password="test12345"
        )

        self.job = Job.objects.create(
            title="Python Developer",
            company_name="Test Company",
            category="Software Development",
            location="Madurai",
            job_type="Full Time",
            experience="Fresher",
            description="Python development job",
            recruiter=self.recruiter,
        )

        self.application = JobApplication.objects.create(
            candidate=self.candidate,
            job=self.job,
            cover_letter="I am interested in this job."
        )

        self.assessment = Assessment.objects.create(
            title="Python Test",
            job=self.job,
            recruiter=self.recruiter,
            duration_minutes=30,
        )

    def test_assessment_creation(self):

        self.assertEqual(
            self.assessment.title,
            "Python Test"
        )

        self.assertEqual(
            self.assessment.job,
            self.job
        )

    def test_question_and_options_creation(self):

        question = AssessmentQuestion.objects.create(
            assessment=self.assessment,
            question_text="Which language is used with Django?",
            marks=2,
            order=1
        )

        correct_option = AssessmentOption.objects.create(
            question=question,
            option_text="Python",
            is_correct=True
        )

        AssessmentOption.objects.create(
            question=question,
            option_text="Java",
            is_correct=False
        )

        self.assertTrue(correct_option.is_correct)

        self.assertEqual(
            question.options.count(),
            2
        )
