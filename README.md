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

On Windows, create the project virtual environment, install the dependencies, and configure the required environment variables before starting the development server:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:DJANGO_SECRET_KEY = "use-a-unique-local-development-secret"
$env:DJANGO_DEBUG = "True"
python manage.py runserver
```

`DJANGO_SECRET_KEY` is required; Django will raise `KeyError: 'DJANGO_SECRET_KEY'` at startup if it is missing. Use a unique development value locally and a separately generated secret in production. `$env:DJANGO_DEBUG = "True"` enables development behavior; keep it unset or set to `"False"` in production.

Open the HTTP address printed by Django (usually `http://127.0.0.1:8000/`). The development server does not serve HTTPS. Keep `DEBUG=False` in production and configure the production web server/proxy for HTTPS.

### Refresh local data from the live site

To use a downloaded SQLite database and media archive locally, stop the development server first. The commands below assume the downloaded files are `$HOME\Downloads\db.sqlite3` and `$HOME\Downloads\media.zip`; change those paths if needed. The database belongs in the project root, and uploaded files belong in the root `media\` directory.

Run the following PowerShell snippets in the same terminal session so the `$stamp`, `$backup`, and `$extract` variables remain available.

Back up the current local database and media outside the repository before replacing them:

```powershell
Set-Location 'D:\ANTS\Projects\ANTS-Website'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$backup = Join-Path $HOME "Documents\ANTS-Website-backup-$stamp"
New-Item -ItemType Directory -Path $backup | Out-Null

if (Test-Path .\db.sqlite3) {
    Copy-Item .\db.sqlite3 (Join-Path $backup 'db.sqlite3')
}
```

Replace the local database with the downloaded one:

```powershell
Copy-Item "$HOME\Downloads\db.sqlite3" .\db.sqlite3 -Force
```

Extract the media archive to a temporary directory, then replace the local `media\` contents. This supports archives containing either a top-level `media` folder or the media contents directly:

```powershell
$archive = "$HOME\Downloads\media.zip"
$extract = Join-Path $env:TEMP "ants-media-$stamp"
Expand-Archive -LiteralPath $archive -DestinationPath $extract

$source = $extract
if (Test-Path (Join-Path $extract 'media')) {
    $source = Join-Path $extract 'media'
}

if (Test-Path .\media) {
    Move-Item .\media (Join-Path $backup 'media')
}
New-Item .\media -ItemType Directory | Out-Null
Get-ChildItem -LiteralPath $source -Force | Copy-Item -Destination .\media -Recurse -Force
```

The old media directory is moved into the backup folder rather than deleted, so files that were only present in the local copy can be recovered. Keep downloaded production data and backups private, and do not commit them.

Activate the virtual environment, configure local environment variables, apply any migrations required by the current code, and start the site:

```powershell
.\.venv\Scripts\Activate.ps1
$env:DJANGO_SECRET_KEY = "use-a-unique-local-development-secret"
$env:DJANGO_DEBUG = "True"
python manage.py migrate
python manage.py runserver
```

Open `http://127.0.0.1:8000/`. Locally stored database content and media are available offline; pages or assets that still reference external services require an internet connection.
