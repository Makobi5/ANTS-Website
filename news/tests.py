import importlib
import os

from django.conf import settings
from django.core import mail
from django.template import Context, Template
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from unittest.mock import patch
from django.contrib.auth.models import User
from .models import Event, NewsArticle, NewsImage, Subscriber
from core.models import ChapelEvent


class EmailConfigurationTests(SimpleTestCase):
    def test_email_backend_uses_environment_settings(self):
        settings_module = importlib.import_module('ants_project.settings')

        original_backend = os.environ.get('DJANGO_EMAIL_BACKEND')
        original_host = os.environ.get('EMAIL_HOST')
        original_user = os.environ.get('EMAIL_HOST_USER')
        original_password = os.environ.get('EMAIL_HOST_PASSWORD')
        original_default_from = os.environ.get('DEFAULT_FROM_EMAIL')

        try:
            os.environ['DJANGO_EMAIL_BACKEND'] = 'django.core.mail.backends.smtp.EmailBackend'
            os.environ['EMAIL_HOST'] = 'smtp.example.com'
            os.environ['EMAIL_HOST_USER'] = 'newsletter@example.com'
            os.environ['EMAIL_HOST_PASSWORD'] = 'secret'
            os.environ['DEFAULT_FROM_EMAIL'] = 'info@example.com'

            importlib.reload(settings_module)

            self.assertEqual(settings_module.EMAIL_BACKEND, 'django.core.mail.backends.smtp.EmailBackend')
            self.assertEqual(settings_module.EMAIL_HOST, 'smtp.example.com')
            self.assertEqual(settings_module.DEFAULT_FROM_EMAIL, 'info@example.com')
        finally:
            if original_backend is None:
                os.environ.pop('DJANGO_EMAIL_BACKEND', None)
            else:
                os.environ['DJANGO_EMAIL_BACKEND'] = original_backend

            if original_host is None:
                os.environ.pop('EMAIL_HOST', None)
            else:
                os.environ['EMAIL_HOST'] = original_host

            if original_user is None:
                os.environ.pop('EMAIL_HOST_USER', None)
            else:
                os.environ['EMAIL_HOST_USER'] = original_user

            if original_password is None:
                os.environ.pop('EMAIL_HOST_PASSWORD', None)
            else:
                os.environ['EMAIL_HOST_PASSWORD'] = original_password

            if original_default_from is None:
                os.environ.pop('DEFAULT_FROM_EMAIL', None)
            else:
                os.environ['DEFAULT_FROM_EMAIL'] = original_default_from

            importlib.reload(settings_module)


class NewsletterSubscriptionTests(TestCase):
    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_subscription_sends_confirmation_email(self):
        response = self.client.post(reverse('subscribe'), {'email': 'student@example.com'}, follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertTrue(Subscriber.objects.filter(email='student@example.com').exists())
        self.assertIn('You are subscribed! A welcome email has been sent.', response.content.decode())
        self.assertContains(response, '.newsletter-form-wrapper { display: none !important; }')

    def test_duplicate_subscription_is_not_shown_as_success(self):
        Subscriber.objects.create(email='student@example.com')

        response = self.client.post(reverse('subscribe'), {'email': 'STUDENT@example.com'}, follow=True)

        self.assertContains(response, 'You are already subscribed!')
        self.assertNotContains(response, 'Success!')
        self.assertContains(response, 'newsletter-form-wrapper')
        self.assertEqual(Subscriber.objects.count(), 1)

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    @patch('news.views.EmailMultiAlternatives.send', side_effect=OSError('mail unavailable'))
    def test_failed_confirmation_email_does_not_create_subscriber(self, _send_email):
        response = self.client.post(reverse('subscribe'), {'email': 'student@example.com'}, follow=True)

        self.assertContains(response, 'We could not complete your subscription')
        self.assertContains(response, 'newsletter-form-wrapper')
        self.assertFalse(Subscriber.objects.filter(email='student@example.com').exists())

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_new_events_notify_subscribers(self):
        Subscriber.objects.create(email='student@example.com')

        Event.objects.create(
            title='Open Day',
            description='Visit the campus.',
            date='2026-10-10',
            time='09:00',
            location='Main Campus',
        )
        ChapelEvent.objects.create(title='Founders Chapel', date='2026-10-11')

        self.assertEqual(len(mail.outbox), 2)
        self.assertIn('New ANTS Event: Open Day', mail.outbox[0].subject)
        self.assertIn('https://www.ants.ac.ug/news/events/open-day/', mail.outbox[0].body)
        self.assertIn('New ANTS Chapel Event: Founders Chapel', mail.outbox[1].subject)

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_new_article_notification_includes_title_and_summary(self):
        Subscriber.objects.create(email='student@example.com')
        author = User.objects.create_user(username='editor')

        NewsArticle.objects.create(
            title='Graduation Schedule Released',
            image='news_images/graduation.jpg',
            summary='Graduation begins at 10:00 AM on Saturday.',
            content='<p>Full article details.</p>',
            author=author,
        )

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].subject, 'New article from ANTS: Graduation Schedule Released')
        self.assertIn('Title: Graduation Schedule Released', mail.outbox[0].body)
        self.assertIn('Summary: Graduation begins at 10:00 AM on Saturday.', mail.outbox[0].body)

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    @patch('news.signals.send_mass_mail', side_effect=OSError('mail unavailable'))
    def test_article_notification_email_failures_are_not_silenced(self, _send_email):
        Subscriber.objects.create(email='student@example.com')
        author = User.objects.create_user(username='editor')

        with self.assertRaisesRegex(OSError, 'mail unavailable'):
            NewsArticle.objects.create(
                title='Graduation Schedule Released',
                image='news_images/graduation.jpg',
                summary='Graduation begins at 10:00 AM on Saturday.',
                content='<p>Full article details.</p>',
                author=author,
            )


@override_settings(SECURE_SSL_REDIRECT=False)
class NewsArticleDisplayTests(TestCase):
    def setUp(self):
        author = User.objects.create_user(username='article-editor')
        self.article = NewsArticle.objects.create(
            title='Community project update',
            image='news_images/project.jpg',
            content=(
                '<p>Project introduction.</p>'
                '<figure class="image"><img src="/media/uploads/context.jpg" '
                'alt="Project in the field"><figcaption>Project field work</figcaption></figure>'
            ),
            author=author,
        )

    def test_article_renders_inline_images_and_gallery_navigation(self):
        NewsImage.objects.create(
            article=self.article,
            image='news_gallery/project-one.jpg',
            caption='Field visit',
        )
        NewsImage.objects.create(
            article=self.article,
            image='news_gallery/project-two.jpg',
            caption='Community meeting',
        )

        response = self.client.get(
            reverse('news_detail', args=[self.article.slug]),
            HTTP_HOST='www.ants.ac.ug',
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Project introduction.')
        self.assertContains(response, '/media/uploads/context.jpg')
        self.assertContains(response, '<figcaption>Project field work</figcaption>')
        self.assertContains(response, 'figcaption.textContent.trim()')
        self.assertContains(response, 'aria-label="Previous photo"')
        self.assertContains(response, 'aria-label="Next photo"')
        self.assertContains(response, 'touchstart')

    def test_inline_image_viewer_is_rendered_without_an_internal_gallery(self):
        response = self.client.get(
            reverse('news_detail', args=[self.article.slug]),
            HTTP_HOST='www.ants.ac.ug',
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="galleryLightbox"')
        self.assertContains(response, 'View and download photo:')
        self.assertContains(response, 'function downloadImage()')

    def test_latest_updates_widget_links_to_article_and_event_slugs(self):
        event = Event.objects.create(
            title='Upcoming Open Day',
            description='Visit the campus.',
            date='2099-12-31',
            time='09:00',
        )
        widget = Template(
            '{% load news_widgets %}{% show_latest_news 3 %}'
        ).render(Context())

        self.assertIn(reverse('news_detail', args=[self.article.slug]), widget)
        self.assertIn(reverse('event_detail', args=[event.slug]), widget)
        self.assertNotIn(reverse('news_detail', args=[self.article.pk]), widget)
        self.assertNotIn(reverse('event_detail', args=[event.pk]), widget)


@override_settings(SECURE_SSL_REDIRECT=False)
class NewsArticleEditorTests(TestCase):
    def setUp(self):
        admin_user = User.objects.create_superuser(
            username='news-admin',
            email='news-admin@example.com',
            password='admin-password',
        )
        self.client.force_login(admin_user)

    def test_article_editor_explains_inline_image_upload(self):
        response = self.client.get(reverse('admin:news_newsarticle_add'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Use the Image toolbar button to upload and insert photos')
        self.assertContains(response, 'Captioned image')
        self.assertContains(response, 'Caption field')
        self.assertContains(response, 'ckeditor_caption')
        self.assertContains(response, 'filebrowserUploadUrl')
        editor_config = settings.CKEDITOR_CONFIGS['default']
        self.assertIn('image2', editor_config['extraPlugins'])
        self.assertIn('captioninput', editor_config['extraPlugins'])
        self.assertIn('image', editor_config['removePlugins'])
        self.assertEqual(
            editor_config['external_plugin_resources'],
            [['captioninput', '/static/js/ckeditor_caption/', 'plugin.js']],
        )

    def test_auto_slug_follows_title_changes(self):
        article = NewsArticle.objects.create(
            title='ANTS Christmas Cup',
            slug='',
            image='news_images/christmas-cup.jpg',
            content='<p>Christmas cup.</p>',
            author=User.objects.get(username='news-admin'),
        )

        self.assertEqual(article.slug, 'ants-christmas-cup')

        article.title = 'ANTS Christmas Cup 2026'
        article.save()

        article.refresh_from_db()
        self.assertEqual(article.slug, 'ants-christmas-cup-2026')

    def test_custom_slug_is_not_replaced_when_title_changes(self):
        article = NewsArticle.objects.create(
            title='Community Gathering',
            slug='custom-community-url',
            image='news_images/community.jpg',
            content='<p>Community gathering.</p>',
            author=User.objects.get(username='news-admin'),
        )

        article.title = 'Community Gathering 2026'
        article.save()

        article.refresh_from_db()
        self.assertEqual(article.slug, 'custom-community-url')

    def test_duplicate_auto_slugs_receive_a_suffix(self):
        author = User.objects.get(username='news-admin')
        NewsArticle.objects.create(
            title='Christmas Cup',
            slug='',
            image='news_images/christmas-cup-one.jpg',
            content='<p>First.</p>',
            author=author,
        )
        second = NewsArticle.objects.create(
            title='Christmas Cup',
            slug='',
            image='news_images/christmas-cup-two.jpg',
            content='<p>Second.</p>',
            author=author,
        )

        self.assertEqual(second.slug, 'christmas-cup-2')
