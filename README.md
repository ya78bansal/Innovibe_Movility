# InnoVibe Mobility

InnoVibe Mobility is a FastAPI application for EV service operations. It combines a browser based operations dashboard with WhatsApp customer workflows, Google Sheets backed diagnostic reports, booking and technician management, customer messaging, and AMC (annual maintenance contract) administration.

## Contents

- [Features](#features)
- [Architecture](#architecture)
- [Project layout](#project-layout)
- [Routes](#routes)
- [Data and integrations](#data-and-integrations)
- [Configuration](#configuration)
- [Run locally](#run-locally)
- [Operational notes](#operational-notes)
- [Security and deployment](#security-and-deployment)

## Features

- **EV diagnostics:** Reads service records from Google Sheets, builds diagnostic summaries, creates PDF reports, and sends reports to customers and technicians over WhatsApp.
- **WhatsApp booking and support:** Handles inbound webhook events and conversational flows for service bookings, time selection, location sharing, support tickets, membership leads, and AMC requests.
- **Operations dashboards:** Provides admin and vendor views for bookings, booking status, technician assignment, customer details, and service operations.
- **Technician management:** Stores technician records and routes matching bookings to technicians by city.
- **Customer messaging:** Provides a chat inbox, contact management, saved templates, campaign management, and WhatsApp message/template sending.
- **AMC administration:** Processes payment callbacks, manages AMC requests and activation, generates PDF receipts, sends activation emails, and displays AMC analytics.
- **Account and security tools:** Supports user administration, profile/password settings, optional time based one time password (TOTP) two factor authentication, and recovery codes.
- **Local exports and reports:** Includes PDF and spreadsheet utility modules for service and diagnostic data.

## Architecture

```mermaid
flowchart TD
    Customer[Customer on WhatsApp] -->|Webhook events| Webhook[FastAPI webhook routes]
    Webhook --> Flow[Conversation flow engine]
    Flow --> LocalData[(JSON file storage)]
    Flow --> WhatsApp[WhatsApp Cloud API]
    Admin[Admin or vendor browser] --> Web[FastAPI pages and APIs]
    Web --> Dashboard[Dashboard and chat routes]
    Web --> Security[Session login and 2FA]
    Dashboard --> LocalData
    Dashboard --> Sheets[Google Sheets API]
    Sheets --> Diagnostics[Diagnostic lookup and PDF generation]
    Diagnostics --> WhatsApp
    Web --> AMC[AMC routes and services]
    AMC --> PayU[PayU callback]
    AMC --> LocalData
    AMC --> Receipt[PDF receipt and SMTP email]
    Web --> Templates[Jinja templates]
    Templates --> Static[CSS, JavaScript, logo]
```

The application entry point is `app.py`. It creates the FastAPI app, configures signed cookie sessions, mounts static files and Jinja templates, and includes the feature routers. Business logic is mostly in `services/`; routes coordinate requests and responses; JSON files in `storage/` hold operational state.

## Project layout

| Path | Responsibility |
| --- | --- |
| `app.py` | Application setup, login/session handling, diagnostic report endpoints, profile settings, and router registration. |
| `routes/` | FastAPI routes for dashboards, vendors, bookings, users, WhatsApp chat/webhooks, AMC management, and 2FA. |
| `services/` | Booking, conversation, chat, WhatsApp, technician, ticket, membership, AMC, receipt, and TOTP business logic. |
| `models/` | Conversation state model and persistence helpers. |
| `templates/` | Jinja HTML pages for login, admin/vendor operations, bookings, AMC, receipts, and security settings. |
| `static/` | Dashboard CSS, JavaScript, theme behavior, and logo. |
| `data/` | Local account and auxiliary JSON data used by authentication and reporting. |
| `storage/` | Runtime JSON records, chat history, diagnostic PDFs, AMC receipts, and 2FA state. This is local application data, not source code. |
| `migrations/` | Small storage initialization/migration scripts. |
| `sheets_reader.py` | Google Sheets service-account client used to fetch diagnostic records. |
| `diagnostics_engine.py`, `pdf_generator4.py` | Diagnostic field derivation and EV service report PDF generation. |
| `whatsapp_sender.py` | WhatsApp Cloud API helpers for PDF and template delivery. |
| `excel_exporter.py`, `excel_generator.py`, `routes_reports.py` | Spreadsheet/report utilities and legacy report routes. |
| `requirements.txt` | Python package dependencies. |
| `.env` | Local integration settings; keep it private and out of version control. |

### Request flow

1. A customer message reaches `GET /webhook` for provider verification or `POST /webhook` for an event.
2. `routes/webhook_routes.py` parses the event and passes the message to `services/flow_engine.py`.
3. The flow engine calls the WhatsApp service to reply and writes bookings, tickets, leads, or conversation state to JSON-backed services.
4. Staff sign in through the browser and use the admin or vendor dashboards. The routes read and update the same local booking and technician records.
5. For EV report operations, the app looks up a service ID in the configured Google Sheet, derives diagnostic fields, renders a PDF, and can deliver it using WhatsApp.
6. For AMC operations, the app records payment callbacks, activates eligible requests, writes a receipt PDF, and can email it through the configured SMTP server.

## Routes

The OpenAPI documentation endpoints are disabled in the application. The main route groups are:

| URL pattern | Purpose |
| --- | --- |
| `/` and `/login` | Login page and sign in. |
| `/dashboard/` | Admin operations dashboard and dashboard APIs for bookings, technicians, and search. |
| `/vendor/dashboard/` | Vendor dashboard and booking/technician actions. |
| `/api/bookings` and `/bookings` | Booking data and the legacy bookings view. |
| `/api/users` | User listing and administration endpoints. |
| `/api/chat/*` | Contacts, conversations, messages, templates, campaigns, and messaging statistics. |
| `/webhook` | WhatsApp webhook verification and event receiver. |
| `/api/preview-pdf/{service_id}` and `/api/download-pdf/{service_id}` | Generate and preview/download an EV service report. |
| `/api/send-whatsapp/{service_id}` | Generate and deliver an EV report over WhatsApp. |
| `/api/stats` | Dashboard delivery statistics. |
| `/settings` | Account profile and password settings. |
| `/security/settings` and `/security/2fa/*` | Configure or verify TOTP and recovery codes. |
| `/amc/dashboard` and `/amc/analytics` | AMC request management and analytics. |
| `/amc/payu-webhook` | PayU payment callback endpoint. |
| `/amc/api/requests/{request_id}/activate` | Activate an AMC request and generate/send its receipt. |
| `/amc/receipt/{request_id}` | AMC receipt page, view, and download endpoints. |
| `/static/*` | CSS, JavaScript, and image assets. |
| `/storage/*` | Files served from the local storage directory by the current app configuration. |

## Data and integrations

### Local JSON storage

The app currently uses local JSON files rather than a database. Operational files are created or updated by the application under `storage/`; user data is also read from JSON files under `data/` and `storage/`. Examples include bookings, technicians, tickets, chat contacts/messages/templates/campaigns, conversation state, AMC leads/requests, and 2FA configuration.

Back up these files before replacing or moving an installation. A fresh checkout does not contain production records. File based persistence is suited to a single local app process; it does not provide database transactions or safe concurrent writes across multiple workers.

### Google Sheets

`sheets_reader.py` reads the configured spreadsheet using the Google Sheets API with read only access. Place the service-account credential file at `service_account.json`, grant that service account access to the spreadsheet, and update the spreadsheet configuration in `sheets_reader.py` when using a different sheet. Never commit the credential file.

### WhatsApp Cloud API

The application uses the WhatsApp Cloud API for inbound webhook events, text and template messages, document delivery, and message campaigns. Configure the token and phone/WABA identifiers in `.env`, and set the webhook callback to the public HTTPS URL ending in `/webhook` when configuring the provider.

### PayU and email

The AMC flow accepts PayU callback requests at `/amc/payu-webhook` and uses the configured merchant key/salt for callback verification. AMC activation emails use SMTP; generated receipt PDFs are attached to the email.

## Configuration

Create a private `.env` file in the project root. The code reads these settings when the related integrations are used:

```dotenv
# Session and legacy password-change fallback
SESSION_SECRET=replace-with-a-long-random-value
ADMIN_PASSWORD=replace-with-a-strong-password

# WhatsApp Cloud API
WHATSAPP_ACCESS_TOKEN=
WHATSAPP_PHONE_NUMBER_ID=
WHATSAPP_WABA_ID=
WHATSAPP_VERIFY_TOKEN=replace-with-a-random-verification-token

# SMTP for AMC activation emails
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
SMTP_FROM_EMAIL=
SMTP_FROM_NAME=InnoVibe Care.EV
SMTP_USE_TLS=true

# PayU AMC payment verification
PAYU_MERCHANT_KEY=
PAYU_MERCHANT_SALT=
```

Replace placeholder values with credentials from the relevant providers. `SESSION_SECRET` should be a unique, strong random value. `ADMIN_PASSWORD` is used by a legacy admin password-change flow; it does not create a login account. Login accounts must already exist in the local user JSON store. Google Sheets credentials are supplied separately in `service_account.json`, not in `.env`. Some legacy integration values and the spreadsheet selection are configured in source files; review those settings before using a different WhatsApp or Google account.

## Run locally

Python 3.13 is the version used for the current dependency set. From the project root on Windows PowerShell:

```powershell
py -3.13 -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Press **Ctrl+C** in the terminal to stop the server.

On macOS or Linux, use:

```bash
python3 -m venv venv
./venv/bin/python -m pip install --upgrade pip
./venv/bin/python -m pip install -r requirements.txt
./venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

The account login uses the local user records provisioned for the installation. Do not rely on fallback secrets or passwords in source code for a deployed instance. For a WhatsApp webhook or provider callback, use an HTTPS deployment and configure the exact callback path with the provider.

## Operational notes

- The server listens on loopback (`127.0.0.1`) in the commands above. Use `0.0.0.0` only when intentionally serving the app on a trusted network or behind a properly configured reverse proxy.
- Google Sheets failures affect diagnostic lookup and report generation; a successful dashboard page load does not confirm the Sheets credential is valid.
- WhatsApp, PayU, and email features require valid provider configuration and their corresponding external accounts.
- Storage JSON files and generated PDFs are runtime data. Keep backups outside the repository and avoid committing customer records or generated documents.
- The bundled `start.sh` is empty; the Uvicorn commands above are the supported local startup path.

## Security and deployment

This repository is an operational application and handles account details, phone numbers, service records, and payment related data. Before exposing it to the internet, review and harden its access controls. In the current code, the entire `storage/` directory is mounted at `/storage`, and the EV WhatsApp send endpoint is callable without a login session. Do not publish this configuration with real customer data until those routes and files are protected appropriately.

Use HTTPS, a strong session secret, provider-managed credentials, restricted Google Sheet access, and a persistent private data store for a production deployment. Keep `.env`, `service_account.json`, user files, runtime JSON, chat history, and generated PDFs out of public repositories and public web roots.
