from datetime import timedelta

from django.contrib.auth.models import User
from django.core import mail
from django.core.exceptions import ValidationError
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .context_processors import popup_banner
from .models import (
	AnimatedHeroCampaign,
	Notice,
	OutreachProgram,
	PopupBanner,
	SeasonalHeroCampaign,
	SeasonalHeroElement,
	Sermon,
)
from news.models import NewsArticle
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

	def test_live_seasonal_hero_suppresses_popup_on_homepage(self):
		popup = PopupBanner.objects.create(title='Admissions message', is_active=True)
		SeasonalHeroCampaign.objects.create(
			season='CHRISTMAS',
			title='Merry Christmas',
			background_image='seasonal_hero/backgrounds/christmas.jpg',
			is_active=True,
		)

		self.assertIsNone(popup_banner(self.request)['popup_banner'])
		self.assertTrue(PopupBanner.objects.filter(pk=popup.pk, is_active=True).exists())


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


@override_settings(SECURE_SSL_REDIRECT=False)
class SeasonalHeroCampaignTests(TestCase):
	def get_home(self):
		return self.client.get(reverse('home'), HTTP_HOST='127.0.0.1')

	def test_active_seasonal_campaign_overrides_admissions_hero(self):
		AnimatedHeroCampaign.objects.create(
			title='Admissions campaign',
			background_image='animated_hero/backgrounds/admissions.jpg',
			is_active=True,
		)
		seasonal = SeasonalHeroCampaign.objects.create(
			season='CHRISTMAS',
			title='Merry Christmas & Happy New Year',
			background_image='seasonal_hero/backgrounds/christmas.jpg',
			is_active=True,
		)
		SeasonalHeroElement.objects.create(
			campaign=seasonal,
			label='Floating star',
			image='seasonal_hero/elements/star.png',
			left_percent=24,
			top_percent=32,
			motion='float',
			delay_seconds=2,
		)

		response = self.get_home()

		self.assertContains(response, 'Merry Christmas &amp; Happy New Year')
		self.assertContains(response, 'seasonal-decoration__art--float')
		self.assertContains(response, 'left: 24%; top: 32%;')
		self.assertEqual(response.context['seasonal_hero'], seasonal)
		self.assertIsNone(response.context['animated_hero'])
		self.assertNotContains(response, 'heroNewsCarousel')

	def test_future_seasonal_campaign_leaves_admissions_hero_in_control(self):
		admissions = AnimatedHeroCampaign.objects.create(
			title='Admissions campaign',
			background_image='animated_hero/backgrounds/admissions.jpg',
			is_active=True,
		)
		now = timezone.now()
		SeasonalHeroCampaign.objects.create(
			season='EASTER',
			title='Happy Easter',
			background_image='seasonal_hero/backgrounds/easter.jpg',
			is_active=True,
			starts_at=now + timedelta(days=1),
			ends_at=now + timedelta(days=2),
		)

		response = self.get_home()

		self.assertIsNone(response.context['seasonal_hero'])
		self.assertEqual(response.context['animated_hero'], admissions)
		self.assertContains(response, 'Admissions campaign')
		self.assertNotContains(response, 'seasonal-hero__copy')


@override_settings(SECURE_SSL_REDIRECT=False)
class HomepageSliderTests(TestCase):
	def test_slides_are_sorted_by_recency_and_include_three_latest_sermons(self):
		author = User.objects.create_user(username='slider-author', password='password')
		today = timezone.localdate()
		sermons = [
			Sermon.objects.create(
				title=f'Sermon {days_ago}',
				preacher='Rev. Example',
				date_preached=today - timedelta(days=days_ago),
				youtube_link='https://youtu.be/abcdefghijk',
				show_on_slider=True,
			)
			for days_ago in (1, 3, 5, 7)
		]
		news = NewsArticle.objects.create(
			title='Recent news',
			image='news_images/recent-news.jpg',
			content='News content',
			author=author,
			show_on_slider=True,
		)
		NewsArticle.objects.filter(pk=news.pk).update(
			date_posted=timezone.now() - timedelta(days=2)
		)
		outreach = OutreachProgram.objects.create(
			title='Recent outreach',
			image='outreach/recent-outreach.jpg',
			description='Outreach details',
			location='Campus',
			show_on_slider=True,
			created_at=timezone.now() + timedelta(days=10),
		)

		response = self.client.get(reverse('home'), HTTP_HOST='www.ants.ac.ug')

		self.assertEqual(response.status_code, 200)
		self.assertEqual(
			[(slide.slide_type, slide.title) for slide in response.context['combined_slides']],
			[
				('sermon', sermons[0].title),
				('news', news.title),
				('sermon', sermons[1].title),
				('sermon', sermons[2].title),
				('outreach', outreach.title),
			],
		)
		self.assertNotIn(sermons[3].title, [
			slide.title for slide in response.context['combined_slides']
		])
