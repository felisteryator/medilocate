# MediLocate

**Find the right hospital care in Kenya, before you set off.**

🌐 **Live site:** https://medilocate-mwg8.onrender.com

MediLocate is a website that takes the guesswork out of finding hospital care in Kenya. Instead of rushing a patient from one hospital to another and hoping one of them can help, people can check online first. They see which hospitals nearby have the beds, equipment and services the patient needs right now, and go straight to the right one. The information comes directly from the hospitals, which update it as things change. Each listing shows what is available, how recent the information is, and a number to call to confirm before travelling. Only approved hospitals appear, so the information can be trusted. By connecting patients with the right hospital from the start, MediLocate helps people get treated sooner, avoids wasted trips and eases the stress of a medical emergency.

## Features

**For the public**
- Search by the care a patient needs (ICU, maternity, dialysis, blood, emergency and more), by place, or both
- See only hospitals that have everything asked for, with fully available ones first
- Find the nearest hospitals using your location, or filter by county
- Hospital pages with facilities, equipment and services, free beds, and how recently each was updated
- Call a hospital straight from the site

**For hospitals**
- Hospital administrators update their beds, equipment, services, contact details and map location
- New hospitals apply to join through the *Partner with MediLocate* page

**For the system administrator**
- Review hospital applications and invite hospital administrators by email
- List or suspend hospitals, and see which ones need attention (no administrator, out-of-date availability, no map location)

## Built with

| Part | Technology |
|---|---|
| Website | React, Vite, React Router |
| Backend API | Django, Django REST Framework, JWT sign-in |
| Database | PostgreSQL online, SQLite for local development |
| Hosting | Render |

## Project structure

```
MEDILOCATE/
├── MediLocate-frontend/      React website
├── MediLocate-backend/
│   ├── requirements.txt      Python packages
│   └── MediLocate/           Django project
│       ├── accountsapp/      sign-in and user accounts
│       ├── hospitalsapp/     hospitals, facilities, equipment, services
│       └── coreapp/          search, dashboards, hospital applications
├── render.yaml               Render deployment setup
└── DEPLOY.md                 step-by-step deployment guide
```

## Running it on your computer

You need **Python 3.13** and **Node.js 20 or newer**.

**1. Backend** (from the `MediLocate-backend` folder):

```bash
python -m venv venv
venv\Scripts\activate            # on macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
cd MediLocate
python manage.py migrate
python manage.py createsuperuser          # your system administrator account
python manage.py seed_sample_hospitals    # optional: sample hospitals across Kenya
python manage.py runserver
```

The API runs at http://127.0.0.1:8000/api/ and the Django admin at http://127.0.0.1:8000/admin/.

**2. Website** (in a second terminal, from the `MediLocate-frontend` folder):

```bash
npm install
npm run dev
```

Open http://localhost:5173.

**Settings:** nothing needs setting to run locally. To send real emails or prepare for going online, copy `MediLocate-backend/MediLocate/.env.example` to `.env` and fill it in.

## Tests

```bash
# backend, from MediLocate-backend/MediLocate
python manage.py test

# website, from MediLocate-frontend
npm run lint
npm run build
```

## Deployment

The project deploys to Render as a website, an API and a PostgreSQL database, all set up from `render.yaml`. Every push to `main` redeploys automatically. See [DEPLOY.md](DEPLOY.md) for the full guide.

## Note

Availability shown on MediLocate comes from the hospitals and can change during the day. Always call the hospital to confirm before you travel. The sample hospitals in the project use generated availability and placeholder contact details for testing.

## Author

**Felister Yator** · [@felisteryator](https://github.com/felisteryator)
