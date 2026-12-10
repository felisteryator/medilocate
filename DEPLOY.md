# Deploying MediLocate to Render

Everything runs on Render, created together from `render.yaml`:

| Render service   | What it is                     |
|------------------|--------------------------------|
| `medilocate`     | The website (React)            |
| `medilocate-api` | The API (Django)               |
| `medilocate-db`  | The PostgreSQL database        |

Your own computer keeps working exactly as before: with no `DATABASE_URL` set,
Django still uses the local `db.sqlite3`.

---

## 1. Put the project on GitHub

Render deploys from a GitHub repository. In PowerShell, from the `MEDILOCATE` folder:

```powershell
git init
git add .
git status          # check: no db.sqlite3, .env, venv, node_modules or backups listed
git commit -m "MediLocate"
```

Create an **empty private** repository on github.com (no README), then:

```powershell
git remote add origin https://github.com/YOUR-NAME/medilocate.git
git branch -M main
git push -u origin main
```

`.gitignore` keeps out your database, passwords (`.env`), uploaded documents and
the `backups` folder: they never go to GitHub.

## 2. Create the services on Render

1. Sign in at dashboard.render.com and connect your GitHub account.
2. Click **New → Blueprint**, pick the repository, and click **Apply**.
3. Render asks for the values marked `sync: false`. On the first run you don't
   know the final addresses yet, so enter these and fix them in step 3:

   | Setting | Enter for now |
   |---|---|
   | `CORS_ALLOWED_ORIGINS` | `https://medilocate.onrender.com` |
   | `FRONTEND_URL` | `https://medilocate.onrender.com` |
   | `VITE_API_BASE_URL` | `https://medilocate-api.onrender.com/api` |
   | `EMAIL_HOST` … | leave empty for now (see step 5) |

Render then creates the database, builds the API (installing packages, preparing
the admin's styles and creating the database tables) and builds the website.
The first build takes a few minutes.

## 3. Fix the addresses

If a name is already taken, Render adds letters to it (for example
`medilocate-x7k2.onrender.com`). Open each service and copy the address shown
at the top. Then:

- **medilocate-api → Environment:** set `CORS_ALLOWED_ORIGINS` and `FRONTEND_URL`
  to the website's address (`https://…`, no slash at the end).
- **medilocate → Environment:** set `VITE_API_BASE_URL` to the API's address
  followed by `/api`.

Saving redeploys the service. The website must be rebuilt after changing
`VITE_API_BASE_URL`, because the address is built into it.

## 4. Copy your current data across

The new database starts empty. To copy your hospitals, accounts and availability:

1. On Render, open **medilocate-db → Connect** and copy the **External Database URL**.
2. On your computer, in PowerShell:

```powershell
cd MediLocate-backend\MediLocate
..\venv\Scripts\activate

# Save everything from the local database
python -X utf8 manage.py dumpdata --natural-foreign --natural-primary `
  -e contenttypes -e auth.permission -e sessions -e admin.logentry -e token_blacklist `
  --indent 1 -o data-export.json

# Load it into the Render database
$env:DATABASE_URL = "PASTE-THE-EXTERNAL-DATABASE-URL-HERE"
python -X utf8 manage.py loaddata data-export.json
Remove-Item Env:DATABASE_URL     # back to the local database

Remove-Item data-export.json     # it contains account details: don't keep it around
```

Only do this once, into the empty database. Your existing sign-ins (including
the system administrator) work online with the same passwords.

To start fresh instead, skip this and create an administrator against the
Render database: `$env:DATABASE_URL = "…"` then `python manage.py createsuperuser`.

## 5. Turn on email

Invitations and password resets need a real mailbox. In **medilocate-api →
Environment** set `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` and
`DEFAULT_FROM_EMAIL`. For Gmail, follow the app-password steps at the top of
`MediLocate-backend/MediLocate/.env.example`.

## 6. Check it works

- Open the website, search for something, and open a hospital.
- Sign in as the system administrator and open the dashboard.
- Send a password reset to yourself to confirm email arrives.

## Free plan limits — read before real use

- **The API sleeps** after about 15 minutes without visitors; the next visitor
  waits up to a minute. Change `medilocate-api` to the **Starter** plan to keep it awake.
- **The free database expires** after a limited time (Render shows the date).
  Upgrade it before then or the data is deleted.
- **Uploaded application documents are lost** on every redeploy on the free plan.
  To keep them: switch the API to Starter, then in `render.yaml` remove the `#`
  from the `disk:` lines and the `DJANGO_MEDIA_ROOT` setting, and push.

## Updating the site later

Change the code, then `git add .`, `git commit -m "what changed"`, `git push`.
Render redeploys both services by itself and applies any database changes.

## If something goes wrong

- **Website loads but shows no hospitals:** `VITE_API_BASE_URL` is wrong, or the
  website wasn't rebuilt after changing it. Also check `CORS_ALLOWED_ORIGINS`
  matches the website address exactly.
- **API shows "Bad Request (400)":** you are using a custom domain; add it to
  `DJANGO_ALLOWED_HOSTS` on `medilocate-api`.
- **Build failed:** open the service's **Logs**; the last red lines say why.
