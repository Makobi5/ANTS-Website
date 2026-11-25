# ANTS-Website
Official website for All Nations Theological College and Seminary (ANTS). A Django-based Content Management System for managing academics, admissions, student resources, and school events.

## What the site does

The site serves prospective students, current students, staff, alumni, and the wider ANTS community. Public pages provide information about the college, academic programmes, admissions, campus life, staff, news, events, chapel, and community outreach. Students can create a portal account, submit an application, and use the portal to review their application.

## Main sections

- **Home** — featured slider, current announcements, news, events, and other homepage content.
- **Academics** — programme listings by category and individual programme information.
- **Admissions** — admission requirements and procedures, application forms, admission lists, and graduation requirements.
- **Student portal** — sign-up and login, dashboard, and access to submitted application details.
- **News and gallery** — articles, photo albums, event information, and newsletter subscription.
- **Chapel and outreach** — sermons, chapel events and schedules, and community outreach programmes.
- **Staff** — staff directory, leadership, and individual staff profiles.

Routes are grouped by Django app; public URLs include `/programs/`, `/admissions/`, `/news/`, `/gallery/`, and `/staff/`. The student portal is under `/admissions/portal/`.

## Using the administration site

Staff with the appropriate admin permissions can sign in at `/admin/` to manage the site's content. The available admin sections depend on the user's assigned permissions. Use the relevant content section to maintain programme details, admissions information, staff profiles, news and events, sermons, chapel schedules, outreach programmes, notices, and homepage campaigns.

When publishing content, check that required images and dates are set, preview the public page, and enable the relevant homepage slider option only for items that should be featured. News article photo placement and gallery management are described below.

## Recent content management features

### News articles and inline photos

In the admin, open **News → News articles** to create or edit an article.

- Use the **Content** editor to write the article in order. To place a photo between paragraphs, put the cursor where it belongs, select the editor's **Image** button, upload the image, enable **Captioned image**, and enter its visible caption in the **Caption** field in the image dialog. **Alternative Text** is a separate accessibility description.
- Inline photos keep their aspect ratio, fit the article column, and are limited to 420px high. Readers can click an inline photo to open it in the photo viewer and download the original.
- Use the **Gallery Photos** inline section to add photos to the article's separate event gallery. Readers can open these in the same viewer and move between photos using the previous/next buttons, keyboard arrow keys, or touch swipes.
- Article images are uploaded to `MEDIA_ROOT` under the configured CKEditor upload directory. Ensure the media directory is writable by Django and that uploaded media is served in the deployed environment.

### Homepage slider

Enable **Show on Homepage Slider** on the news articles, sermons, events, or chapel events that should appear in the homepage slider. The homepage selects up to three recent sermons and sorts dated slides newest-first across content types. Community outreach slides are placed after dated slides.

### User accounts

When an administrator adds a user through Django admin, the user's UI profile is created automatically. The profile inline is for editing preferences on an existing user, not for creating a second profile.

## Applying recent migrations

After deploying code that includes these features, apply database migrations:

```powershell
python manage.py migrate
```

The core migration history includes the cPanel branch migrations `core.0027_alter_alumnimember_id_alter_chapelevent_id_and_more` and `core.0029_merge_20261001_0713`, alongside the existing GitHub history. `core.0035_merge_20261031_1744` reconciles the branches; `core.0036_alter_alumnimember_id_alter_chapelevent_id_and_more` updates Django's primary-key migration state without rebuilding SQLite tables. `core.0034_outreachprogram_created_at` adds outreach timestamps. The news migration `news.0020_alter_newsarticle_content` updates the article editor's upload instructions. Run `migrate` rather than generating new merge migrations on the live server.

For deployments that serve Django static files through WhiteNoise, collect static files as part of the deployment:

```powershell
python manage.py collectstatic --noinput
```

## Local development

On Windows, activate the project virtual environment and enable debug mode before starting the development server:

```powershell
.\venv\Scripts\Activate.ps1
$env:DJANGO_DEBUG = "True"
python manage.py runserver
```

Open the HTTP address printed by Django (usually `http://127.0.0.1:8000/`). The development server does not serve HTTPS. Keep `DEBUG=False` in production and configure the production web server/proxy for HTTPS.
