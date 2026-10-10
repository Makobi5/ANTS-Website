from datetime import timedelta

from django.core import mail
from django.core.exceptions import ValidationError
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .context_processors import popup_banner
from .models import AnimatedHeroCampaign, Notice, PopupBanner
from news.models import Subscriber


@override_settings(
	EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
	DEFAULT_FROM_EMAIL='info@ants.ac.ug',
	SITE_URL='https://www.ants.ac.ug',
)
class NoticeboardTests(TestCase):
	def setUp(self):
		Subscriber.objects.create(email='subscriber@example.com')

	def test_job_opportunities_category_filters_notices(self):
		Notice.objects.create(
			title='Lecturer vacancy',
			content='Apply by October 15.',
			category='jobs',
		)
		Notice.objects.create(
			title='Semester dates',
			content='The semester starts soon.',
			category='academic',
		)

		response = self.client.get(reverse('notices_list'), {'category': 'jobs'})

		self.assertContains(response, 'Lecturer vacancy')
		self.assertContains(response, 'Job Opportunities')
		self.assertNotContains(response, 'Semester dates')

		home_response = self.client.get(reverse('home'))
		self.assertContains(home_response, '?category=jobs')

	def test_published_job_notice_emails_subscriber_from_school_address(self):
		notice = Notice.objects.create(
			title='Lecturer vacancy',
			content='<p>Apply by October 15.</p>',
			category='jobs',
		)

		self.assertEqual(len(mail.outbox), 1)
		self.assertEqual(mail.outbox[0].from_email, 'info@ants.ac.ug')
		self.assertEqual(mail.outbox[0].subject, 'New job opportunity from ANTS: Lecturer vacancy')
		self.assertIn(f'https://www.ants.ac.ug{notice.get_absolute_url()}', mail.outbox[0].body)
		self.assertIn('Apply by October 15.', mail.outbox[0].body)

	def test_notice_detail_uses_unique_slug_and_redirects_old_numeric_url(self):
		first_notice = Notice.objects.create(
			title='Lecturer vacancy',
			content='Apply by October 15.',
			category='jobs',
		)
		second_notice = Notice.objects.create(
			title='Lecturer vacancy',
			content='A second vacancy.',
			category='jobs',
		)

		self.assertEqual(first_notice.slug, 'lecturer-vacancy')
		self.assertEqual(second_notice.slug, 'lecturer-vacancy-2')
		self.assertContains(self.client.get(first_notice.get_absolute_url()), first_notice.title)

		legacy_response = self.client.get(f'/noticeboard/{first_notice.pk}/')
		self.assertEqual(legacy_response.status_code, 301)
		self.assertEqual(legacy_response['Location'], first_notice.get_absolute_url())

	def test_draft_notice_emails_once_when_published(self):
		notice = Notice.objects.create(
			title='Teaching assistant vacancy',
			content='Apply soon.',
			category='jobs',
			is_published=False,
		)
		self.assertEqual(len(mail.outbox), 0)

		notice.is_published = True
		notice.save()
		self.assertEqual(len(mail.outbox), 1)

		notice.title = 'Updated teaching assistant vacancy'
		notice.save()
		self.assertEqual(len(mail.outbox), 1)


@override_settings(SITE_URL='https://www.ants.ac.ug')
class CanonicalDomainTests(TestCase):
	def test_apex_domain_redirects_to_www_and_preserves_path_and_query(self):
		response = self.client.get(
			'/noticeboard/?category=jobs',
			HTTP_HOST='ants.ac.ug',
		)

		self.assertEqual(response.status_code, 301)
		self.assertEqual(
			response['Location'],
			'https://www.ants.ac.ug/noticeboard/?category=jobs',
		)

	def test_www_domain_serves_site_without_redirect(self):
		response = self.client.get('/', HTTP_HOST='www.ants.ac.ug')

		self.assertEqual(response.status_code, 200)


class PopupBannerScheduleTests(TestCase):
	def setUp(self):
		self.request = RequestFactory().get('/')

	def test_active_popup_without_schedule_is_immediately_available(self):
		popup = PopupBanner.objects.create(title='Admissions open', is_active=True)

		self.assertEqual(popup_banner(self.request)['popup_banner'], popup)

	def test_active_popup_is_available_inside_its_schedule(self):
		now = timezone.now()
		popup = PopupBanner.objects.create(
			title='Open day',
			theme='event',
			is_active=True,
			starts_at=now - timedelta(minutes=5),
			ends_at=now + timedelta(minutes=5),
		)

		self.assertEqual(popup_banner(self.request)['popup_banner'], popup)

	def test_future_popup_is_not_available(self):
		now = timezone.now()
		PopupBanner.objects.create(
			title='Upcoming admissions',
			is_active=True,
			starts_at=now + timedelta(minutes=5),
			ends_at=now + timedelta(minutes=10),
		)

		self.assertIsNone(popup_banner(self.request)['popup_banner'])

	def test_expired_popup_is_not_available(self):
		now = timezone.now()
		PopupBanner.objects.create(
			title='Past event',
			is_active=True,
			starts_at=now - timedelta(minutes=10),
			ends_at=now - timedelta(minutes=5),
		)

		self.assertIsNone(popup_banner(self.request)['popup_banner'])

	def test_inactive_popup_is_not_available(self):
		PopupBanner.objects.create(title='Disabled popup', is_active=False)

		self.assertIsNone(popup_banner(self.request)['popup_banner'])

	def test_end_time_must_be_after_start_time(self):
		now = timezone.now()
		popup = PopupBanner(
			title='Invalid schedule',
			starts_at=now,
			ends_at=now,
		)

		with self.assertRaises(ValidationError):
			popup.full_clean()


@override_settings(SECURE_SSL_REDIRECT=False)
class AnimatedHeroCampaignTests(TestCase):
	def test_active_campaign_replaces_homepage_carousel(self):
		AnimatedHeroCampaign.objects.create(
			title='Graduation Celebration',
			background_image='animated_hero/backgrounds/graduation.jpg',
			is_active=True,
		)

		response = self.client.get(reverse('home'), HTTP_HOST='www.ants.ac.ug')

		self.assertContains(response, 'Graduation Celebration')
		self.assertContains(response, 'animated-hero')
		self.assertNotContains(response, 'heroNewsCarousel')

	def test_without_active_campaign_homepage_keeps_existing_carousel(self):
		response = self.client.get(reverse('home'), HTTP_HOST='www.ants.ac.ug')

		self.assertContains(response, 'heroNewsCarousel')
		self.assertNotContains(response, 'animated-hero')

	def test_future_campaign_does_not_replace_homepage_carousel(self):
		AnimatedHeroCampaign.objects.create(
			title='Future campaign',
			background_image='animated_hero/backgrounds/future.jpg',
			is_active=True,
			starts_at=timezone.now() + timedelta(days=1),
		)

		response = self.client.get(reverse('home'), HTTP_HOST='www.ants.ac.ug')

		self.assertContains(response, 'heroNewsCarousel')
		self.assertNotContains(response, 'animated-hero')

	def test_call_to_action_text_and_url_must_be_set_together(self):
		campaign = AnimatedHeroCampaign(
			title='Admissions',
			background_image='animated_hero/backgrounds/admissions.jpg',
			cta_text='Apply now',
		)

		with self.assertRaises(ValidationError):
			campaign.full_clean()
