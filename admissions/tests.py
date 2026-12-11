from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class EnglishProficiencyAdmissionNoticeTests(TestCase):
    def test_requirements_page_emphasizes_english_proficiency_and_esl(self):
        response = self.client.get(reverse('admission_requirements'))

        self.assertContains(response, 'English proficiency is required')
        self.assertContains(response, 'taught in English')
        self.assertContains(response, 'English as a Second Language (ESL) programme')
        self.assertContains(response, reverse('program_list', args=['short-courses']))

    def test_procedure_page_emphasizes_english_proficiency(self):
        response = self.client.get(reverse('admission_procedure'))

        self.assertContains(response, 'English proficiency is required')
        self.assertContains(response, 'taught in English')

    def test_application_form_emphasizes_english_proficiency(self):
        User.objects.create_user(username='applicant', password='test-password')
        self.client.login(username='applicant', password='test-password')

        response = self.client.get(reverse('apply_now'))

        self.assertContains(response, 'English proficiency is required')
        self.assertContains(response, 'English as a Second Language (ESL) programme')

    def test_dashboard_emphasizes_english_proficiency(self):
        user = User.objects.create_user(username='dashboard-applicant', password='test-password')
        self.client.login(username='dashboard-applicant', password='test-password')

        response = self.client.get(reverse('student_dashboard'))

        self.assertContains(response, 'English proficiency is required')
