from django.contrib.auth import get_user_model
from django.urls import reverse
from django.test import TestCase


class UserAdminTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin_user = user_model.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='admin-password',
        )
        self.client.force_login(self.admin_user)

    def test_adding_user_creates_profile_without_duplicate_inline(self):
        response = self.client.post(
            reverse('admin:auth_user_add'),
            {
                'username': 'new-user',
                'password1': 'new-user-password',
                'password2': 'new-user-password',
                'profile-TOTAL_FORMS': '0',
                'profile-INITIAL_FORMS': '0',
                'profile-MIN_NUM_FORMS': '0',
                'profile-MAX_NUM_FORMS': '1000',
            },
        )

        self.assertEqual(response.status_code, 302)
        user = get_user_model().objects.get(username='new-user')
        self.assertTrue(hasattr(user, 'profile'))
