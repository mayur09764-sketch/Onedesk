# OneDesk – एक जगह, सारी मदद

> ⚠️ **Not a government website.** OneDesk is an independent, non-commercial
> student prototype. It is not affiliated with, endorsed by, or operated by
> any government body, department, bank, railway or election authority. It
> does not replace official portals, and nothing here is legal, financial or
> medical advice. Always confirm details on the official source.

OneDesk is a Hindi-first civic-help web application that brings guidance on
everyday public services into one place, built for citizens who find official
processes confusing. Content is organised by module, written in simple Hindi,
and designed mobile-first for low-end phones.

## Features
- **Emergency Helplines** – one-tap 112 and category helpline cards
- **Women Safety Guide** – situation-based guidance with quick-exit design
- **RTI Application Generator** – builds a formatted Hindi RTI letter
- **Offices Directory and Complaint Drafts** – find offices and prepare drafts
- **Services Guides** – step-by-step guides with document checklists
- **Ration Card Guide** – entitlement info and e-KYC help
- **Bank Help and Railway Help** – common tasks and complaint steps
- **Pension Help** – scheme guidance and problem helper
- **Voter Information and Upcoming Elections** – information only
- **Accounts and Profile** – optional sign-in and preferences
- **Navigation** – grouped menu, module index, search, mobile bottom bar,
  light/dark mode, animated saffron–white–green themed UI
- Deadline Tracker – *planned (not yet available)*

## Tech stack
Python 3, Flask (blueprints, app factory), Flask-SQLAlchemy, Flask-Migrate,
Jinja2 templates, HTML5, CSS3, vanilla JavaScript, SQLite for the local demo
(MySQL-ready), pytest for testing, Git/GitHub.

## Resources and tools
- Fonts: Noto Sans Devanagari (Google Fonts)
- UI exploration: Google Stitch, Spline (3D experiments)
- AI assistance: Claude (planning, prompts and code assistance)
- Content: seed data is for demonstration; items not yet checked against an
  official source are marked "unverified".

## Design principles
Hindi-first • mobile-first • accessible (contrast, large touch targets,
reduced-motion support) • privacy-minded (no Aadhaar, PAN or bank details
requested) • every fact meant to carry a source and last-verified date.

## Status
Prototype / work in progress. Data must be verified before any real use.

## Run locally
Double-click `start_onedesk.bat` or run `python run.py`, then open
http://127.0.0.1:5000 (press Ctrl+C to stop).

## Disclaimer
Independent project. Not a government site. Not legal advice.
