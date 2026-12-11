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
	HomepageChristmasDecoration,
	HomepageChristmasOverlay,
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
		self.assertNotContains(response, '<div class="christmas-snow" aria-hidden="true"></div>')
		self.assertNotContains(response, 'class="christmas-slider-frame')
		self.assertContains(response, 'seasonal-decoration__art--float')
		self.assertContains(response, 'left: 24%; top: 32%;')
		self.assertEqual(response.context['seasonal_hero'], seasonal)
		self.assertIsNone(response.context['animated_hero'])
		self.assertNotContains(response, 'heroNewsCarousel')

	def test_non_christmas_campaign_does_not_enable_christmas_decorations(self):
		SeasonalHeroCampaign.objects.create(
			season='EASTER',
			title='Happy Easter',
			background_image='seasonal_hero/backgrounds/easter.jpg',
			is_active=True,
		)

		response = self.get_home()

		self.assertContains(response, 'Happy Easter')
		self.assertNotContains(response, '<div class="christmas-snow" aria-hidden="true"></div>')
		self.assertNotContains(response, 'class="christmas-slider-frame')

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
class HomepageChristmasOverlayTests(TestCase):
	def get_home(self):
		return self.client.get(reverse('home'), HTTP_HOST='127.0.0.1')

	def test_independent_overlay_runs_with_the_regular_homepage_carousel(self):
		overlay = HomepageChristmasOverlay.objects.get(pk=1)
		overlay.is_active = True
		overlay.show_snow = True
		overlay.wreath_image = 'seasonal_overlays/christmas/ants-wreath.png'
		overlay.christmas_tree_image = 'seasonal_overlays/christmas/trees/ants-christmas-tree.png'
		overlay.christmas_tree_corner = 'top_right'
		overlay.starts_at = None
		overlay.ends_at = None
		overlay.save()
		decoration = HomepageChristmasDecoration.objects.create(
			overlay=overlay,
			label='Gold ornament',
			image='seasonal_overlays/christmas/decorations/gold-ornament.png',
			left_percent=12,
			size_vw=4,
			fall_duration_seconds=13,
			delay_seconds=3,
		)

		response = self.get_home()

		self.assertContains(response, 'heroNewsCarousel')
		self.assertContains(response, '<body class="d-flex flex-column min-vh-100 christmas-theme">')
		self.assertContains(response, '<div class="christmas-snow" aria-hidden="true"></div>')
		self.assertContains(response, 'class="christmas-slider-frame"')
		self.assertContains(response, 'christmas-decorations')
		self.assertContains(response, 'christmas-tree-pop')
		self.assertContains(response, 'christmas-tree-pop--top_right')  # lowercase Django filter uses underscore? Django lower preserves underscore
		self.assertContains(response, decoration.image.url)
		self.assertContains(response, '/media/seasonal_overlays/christmas/trees/ants-christmas-tree.png')
		self.assertNotContains(response, 'class="christmas-wreath"')
		self.assertLess(
			response.content.index(b'class="christmas-slider-frame'),
			response.content.index(b'id="heroNewsCarousel"'),
		)
		self.assertEqual(response.context['christmas_overlay'], overlay)

	def test_overlay_is_suppressed_while_a_seasonal_hero_is_active(self):
		overlay = HomepageChristmasOverlay.objects.get(pk=1)
		overlay.is_active = True
		overlay.starts_at = None
		overlay.ends_at = None
		overlay.save()
		SeasonalHeroCampaign.objects.create(
			season='CHRISTMAS',
			title='Merry Christmas',
			background_image='seasonal_hero/backgrounds/christmas.jpg',
			is_active=True,
		)

		response = self.get_home()

		self.assertContains(response, 'Merry Christmas')
		self.assertNotContains(response, '<div class="christmas-snow" aria-hidden="true"></div>')
		self.assertNotContains(response, 'class="christmas-slider-frame')
		self.assertIsNone(response.context['christmas_overlay'])

	def test_overlay_uses_css_frame_when_no_wreath_is_uploaded(self):
		HomepageChristmasOverlay.objects.filter(pk=1).update(
			is_active=True,
			starts_at=None,
			ends_at=None,
			wreath_image='',
		)

		response = self.get_home()

		self.assertContains(response, 'class="christmas-slider-frame"')
		self.assertLess(
			response.content.index(b'class="christmas-slider-frame'),
			response.content.index(b'id="heroNewsCarousel"'),
		)

	def test_disabled_overlay_does_not_decorate_the_carousel(self):
		HomepageChristmasOverlay.objects.filter(pk=1).update(is_active=False)

		response = self.get_home()

		self.assertContains(response, 'heroNewsCarousel')
		self.assertNotContains(response, '<div class="christmas-snow" aria-hidden="true"></div>')
		self.assertNotContains(response, 'class="christmas-slider-frame')
		self.assertIsNone(response.context['christmas_overlay'])

	def test_admin_edit_page_has_wreath_upload_and_falling_item_slots(self):
		admin_user = User.objects.create_superuser(
			username='overlay-admin',
			email='overlay-admin@example.com',
			password='test-password',
		)
		self.client.force_login(admin_user)

		list_response = self.client.get(reverse('admin:core_homepagechristmasoverlay_changelist'))
		self.assertContains(list_response, 'Edit slide frame and falling items')

		response = self.client.get(
			reverse('admin:core_homepagechristmasoverlay_change', args=(1,))
		)

		self.assertContains(response, 'Christmas tree PNG/WebP')
		self.assertContains(response, 'Christmas tree corner')
		self.assertContains(response, 'Falling decorations')
		self.assertContains(response, 'homepage_christmas_decoration_inline.js')
		decoration_forms = response.context['inline_admin_formsets'][0].formset.forms
		self.assertEqual(len(decoration_forms), 3)
		self.assertEqual(
			[
				(
					form['label'].value(),
					form['left_percent'].value(),
					form['size_vw'].value(),
					form['fall_duration_seconds'].value(),
					form['delay_seconds'].value(),
					form['order'].value(),
				)
				for form in decoration_forms
			],
			[
				('Gold bauble', 12, 4, 13, 0, 0),
				('Gold star', 28, 5, 12, 4, 1),
				('Holly sprig', 72, 6, 14, 8, 2),
			],
		)

	def test_new_admin_row_after_existing_items_gets_a_distinct_preset(self):
		overlay = HomepageChristmasOverlay.objects.get(pk=1)
		for index in range(3):
			HomepageChristmasDecoration.objects.create(
				overlay=overlay,
				label=f'Existing {index}',
				image=f'seasonal_overlays/christmas/decorations/existing-{index}.png',
				order=index,
			)
		admin_user = User.objects.create_superuser(
			username='overlay-admin',
			email='overlay-admin@example.com',
			password='test-password',
		)
		self.client.force_login(admin_user)

		response = self.client.get(
			reverse('admin:core_homepagechristmasoverlay_change', args=(1,))
		)
		first_new_form = response.context['inline_admin_formsets'][0].formset.forms[3]

		self.assertEqual(
			(
				first_new_form['label'].value(),
				first_new_form['left_percent'].value(),
				first_new_form['size_vw'].value(),
				first_new_form['fall_duration_seconds'].value(),
				first_new_form['delay_seconds'].value(),
				first_new_form['order'].value(),
			),
			('Gold bell', 88, 3, 16, 12, 3),
		)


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
