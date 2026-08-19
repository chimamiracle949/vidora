# Vidora

A video sharing site I built for COM769 coursework 2. Creators upload short
clips and fill in the details that go with them; viewers sign up, browse the
newest uploads, search, watch, comment and rate.

The whole thing is one Docker image running on Azure Container Apps.

## What it uses

- Flask and gunicorn, served from a single container
- PostgreSQL for users, videos, comments and ratings
- Azure Blob Storage for the video files and thumbnails
- ffmpeg inside the container to pull a thumbnail and the duration out of each upload
- Azure AI Vision to tag the thumbnails, which then feed search
- Redis to cache the dashboard query (used in the local stack)
- GitHub Actions to test, build the image and publish it

## Running it locally

Docker Desktop is all you need.

```
docker compose up --build
```

Then go to http://localhost:8000

Seed some demo content in another terminal:

```
docker compose exec web python -m seed.seed
```

That creates two accounts:

| Email | Password | Can upload |
|---|---|---|
| creator@vidora.dev | creator123 | yes |
| viewer@vidora.dev | viewer123 | no |

## Accounts and roles

There are two roles. A viewer can register on the site, browse, search, play,
comment and rate. A creator can also upload and set the title, description,
publisher, producer, genre and age rating.

There is no sign-up page for creators on purpose — the brief asks for that. An
existing account is promoted from the command line instead:

```
python -m seed.promote someone@example.com
```

## What is in here

```
app/            the Flask app
  models.py     database tables
  routes/       pages and the small JSON API
  media.py      ffmpeg thumbnail and duration
  vision.py     Azure AI Vision tagging
  cache.py      Redis cache, turns itself off if REDIS_URL is empty
  storage.py    Blob uploads
  templates/    the HTML
Dockerfile      the image
docker-compose.yml   local stack: web, postgres, redis
infra/main.bicep     the Azure resources
seed/           demo data and the promote script
```

## Deploying

`infra/main.bicep` creates the storage account, the PostgreSQL server, the AI
Vision resource and the Container App. The image is built by GitHub Actions and
published to GitHub Container Registry, then rolled out with:

```
az containerapp update -n vidora-web -g vidora-rg --image ghcr.io/<user>/vidora:latest
```

Redis is not deployed on Azure because the managed cache has no free tier. The
app checks for `REDIS_URL` and reads straight from PostgreSQL when it is empty,
so it runs fine without it.

## Settings

Everything is read from environment variables so the same image works locally
and on Azure. `.env.example` lists them all.
