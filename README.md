# WorkshopNote

WorkshopNote is a Python and Django 5.2 LTS web application for **Cyber Security Base: Course Project I**. Signed-in users can register, sign in, create equipment maintenance reports with private handover notes, search reports by title, edit reports, delete reports, and sign out via CSRF-protected POST requests.

This repository contains **five backend flaws from the OWASP Top 10: 2021 list** and their **commented-out fixes**. All five flaws are active by default.

---

## Installation and Running (Linux, macOS, and Windows)

WorkshopNote requires Python 3.10 or later. `requirements.txt` pins all dependencies (`Django==5.2.18`, `cryptography==51.0.1`, and transitive packages).

I do not own a Windows machine and I could not test native Windows. Install and run the application in WSL to avoid setup issues.

### Quick start (default)

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 run.py --seed-demo
```

**Windows (PowerShell):**
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py --seed-demo
```

Open `http://127.0.0.1:8000` or `http://localhost:8000` in a browser.

On first launch, `run.py` creates local keys in `var/local-secrets.json` (mode `0600`, ignored by Git), runs Django migrations on `db.sqlite3`, and starts Django on `127.0.0.1:8000`. With `--seed-demo`, it also creates two synthetic accounts (`robin` and `casey`) and prints their one-time passwords to the terminal.

### Manual startup (without `run.py`)

If (for some reason) one wishes to start the application manually:

Activate `.venv` and install `requirements.txt` first. If you already have a local database, reuse its existing keys. If you used `run.py` to set it up, those keys are in `var/local-secrets.json`.

For a fresh database, generate three unique local keys once and save them somewhere outside Git. Run this command in the activated environment on Linux, macOS, or Windows:

```text
python -c "from cryptography.fernet import Fernet; import secrets; print('REPORT_NOTE_ENCRYPTION_KEY=' + Fernet.generate_key().decode()); print('DJANGO_SECRET_KEY=' + secrets.token_urlsafe(50)); print('AUDIT_PSEUDONYM_KEY=' + secrets.token_urlsafe(32))"
```

Replace the placeholders below with your saved values. Reuse the same encryption key across restarts so existing encrypted notes remain readable.

**Linux / macOS:**
```bash
export REPORT_NOTE_ENCRYPTION_KEY="<your Fernet key>"
export DJANGO_SECRET_KEY="<your Django secret key>"
export AUDIT_PSEUDONYM_KEY="<your audit pseudonym key>"
python3 manage.py migrate
python3 manage.py seed_demo
python3 manage.py runserver 127.0.0.1:8000
```

**Windows (PowerShell):**
```powershell
$env:REPORT_NOTE_ENCRYPTION_KEY = "<your Fernet key>"
$env:DJANGO_SECRET_KEY = "<your Django secret key>"
$env:AUDIT_PSEUDONYM_KEY = "<your audit pseudonym key>"
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8000
```

### Seeded demo data

Account `robin` owns **Lathe guard** (with a synthetic private handover note) and **Operator's lamp** (empty note). Account `casey` owns **Compressor belt** (with a synthetic private handover note). Running `seed_demo` again is idempotent and does not overwrite existing passwords or non-empty private handover notes.

---

## Five OWASP Top 10: 2021 Flaws and Commented Fixes

Each flaw starts with `# --- FLAW <N>: ... ---`. The working fix is under `# --- FIX <N>: ... ---`.

| # | OWASP 2021 Category | Active flaw | Commented fix | Source locations (`FIX` / `FLAW`) |
|---|---|---|---|---|
| **1** | **A01:2021 Broken Access Control** | `_owned_reports()` returns `Report.objects.all()`. Any signed-in user can list, view, edit, or delete another user's report by ID. | Filter `_owned_reports()` by `owner=user`. Replace detail, update, and delete lookups with `get_owned_report_or_404(request, pk)` to return HTTP 404 for non-owners. | `reports/views.py:27`, `reports/views.py:29`<br>`reports/views.py:54`, `reports/views.py:56`<br>`reports/views.py:78`, `reports/views.py:80`<br>`reports/views.py:98`, `reports/views.py:100` |
| **2** | **A02:2021 Cryptographic Failures** | `Report.private_note` and migration `0005_restore_plaintext_note` store private handover notes as plaintext in the SQLite database. | Encrypt private handover notes with Fernet (`REPORT_NOTE_ENCRYPTION_KEY`), store only `private_note_encrypted`, and apply `reports/defensive_migrations/0006_encrypt_notes_forward.py`. | `reports/models.py:12`, `reports/models.py:14`<br>`reports/models.py:26`, `reports/models.py:28`<br>`reports/models.py:32`, `reports/models.py:34`<br>`reports/migrations/0005_restore_plaintext_note.py:35` |
| **3** | **A03:2021 Injection** | Title search inserts query parameter `q` into a raw SQL string (`Report.objects.raw(sql)`). Input such as `' OR 1=1 --` rewrites the `WHERE` clause and returns other users' reports. | Replace raw SQL with the parameterized Django ORM query `Report.objects.filter(owner=request.user, title__icontains=query)`. | `reports/views.py:38`, `reports/views.py:40` |
| **4** | **A07:2021 Identification and Authentication Failures** | `RegistrationForm` skips `AUTH_PASSWORD_VALIDATORS` (12-character minimum, similarity, common, and numeric checks). `LoginView` has no server-side login throttling. | Switch `register()` to `ValidatedRegistrationForm` (which enforces `AUTH_PASSWORD_VALIDATORS` via `UserCreationForm`) and configure `LoginView` with `ThrottledAuthenticationForm` (blocks after 5 failures in 300 seconds). Uncommenting `validate_password()` in `RegistrationForm.clean()` is an unused alternative once `register()` switches forms. | `reports/views.py:15`, `reports/views.py:17`<br>`reports/forms.py:53-58` (omitted validation)<br>`workshop_notebook/urls.py:12`, `workshop_notebook/urls.py:17` |
| **5** | **A09:2021 Security Logging and Monitoring Failures** | Three audit hooks are disabled: login-failure signal registration, access-denial logging, and report-deletion logging. Security events produce no audit log or alert. | Enable `from . import signals` in `ReportsConfig.ready()`, `record_access_denial(request)` in `get_owned_report_or_404()`, and `report.delete()` followed by `record_report_deletion(request)` in `report_delete()`. Logger `security.audit` writes JSON events to stderr and `var/audit.jsonl`, and emits an alert on the 3rd failure. | `reports/apps.py:9`, `reports/apps.py:11`<br>`reports/security.py:12`, `reports/security.py:14`<br>`reports/views.py:103`, `reports/views.py:106` |

Supporting modules live in `reports/security.py`, `reports/crypto.py`, `reports/throttling.py`, `reports/audit.py`, `reports/signals.py`, and `reports/middleware.py`.

### Apply the commented fixes manually

1. **Fixes 1, 3, 4, and 5:** Uncomment the `# --- FIX <N>` lines at the source locations above and comment out or remove the active `# --- FLAW <N>` lines. For Fix 4, switching `register()` in `reports/views.py` to `ValidatedRegistrationForm` is the canonical registration fix; the `# --- FIX 4 (alternative)` block in `reports/forms.py` is not needed once `register()` switches forms.
2. **Fix 2 (encryption and forward migration):**
   - In `reports/models.py`, uncomment `from .crypto import decrypt_note, encrypt_note` (line 5) and the three `# --- FIX 2` blocks, and comment out or remove the three `# --- FLAW 2` lines.
   - Copy the forward migration into Django's migrations directory:
     ```bash
     cp reports/defensive_migrations/0006_encrypt_notes_forward.py reports/migrations/
     ```
   - Restart with `python3 run.py` (which loads keys from `var/local-secrets.json` and runs `migrate`), or export your existing `REPORT_NOTE_ENCRYPTION_KEY` and run `python3 manage.py migrate`.
   - `0006_encrypt_notes_forward.py` runs atomically. It encrypts each note, verifies each encrypted row by decrypting it, and drops the plaintext `private_note` column.

---

## Screenshots

The `screenshots/` directory stores before and after browser captures (with visible URL bars), SQLite output, and server terminal output.

| Flaw | Before fix | After fix |
|---|---|---|
| **1. Broken Access Control** | `casey` reads `robin`'s `/reports/1/`:<br>![Before fixing broken access control: casey reads robin's report](screenshots/flaw-1-before-1.png)<br>Unfiltered list:<br>![Before fixing broken access control: unfiltered report list](screenshots/flaw-1-before-2.png) | `casey` receives HTTP 404 on `/reports/1/`:<br>![After fixing broken access control: casey receives HTTP 404](screenshots/flaw-1-after-1.png)<br>`casey` sees only their own report:<br>![After fixing broken access control: casey sees only their own report](screenshots/flaw-1-after-2.png) |
| **2. Cryptographic Failures** | `sqlite3` shows plaintext `private_note`:<br>![Before fixing cryptographic failures: plaintext private note in SQLite](screenshots/flaw-2-before-1.png) | `sqlite3` shows Fernet ciphertext in `private_note_encrypted`:<br>![After fixing cryptographic failures: encrypted private note in SQLite](screenshots/flaw-2-after-1.png)<br>`robin` reads the decrypted note in the browser:<br>![After fixing cryptographic failures: decrypted note in the browser](screenshots/flaw-2-after-2.png) |
| **3. Injection** | `?q=' OR 1=1 --` returns `casey`'s report:<br>![Before fixing SQL injection: malicious query returns another user's report](screenshots/flaw-3-before-1.png) | `?q=' OR 1=1 --` returns 0 matches:<br>![After fixing SQL injection: malicious query returns no matches](screenshots/flaw-3-after-1.png)<br>`?q=Operator's lamp` returns the owned match:<br>![After fixing SQL injection: normal query returns the owned match](screenshots/flaw-3-after-2.png) |
| **4. Identification & Authentication Failures** | `weakmember` registers and signs in with `1234`:<br>![Before fixing authentication failures: weak password is accepted](screenshots/flaw-4-before-1.png) | Validators reject `1234`:<br>![After fixing authentication failures: weak password is rejected](screenshots/flaw-4-after-1.png)<br>The 6th login attempt shows the generic error in the browser:<br>![After fixing authentication failures: login attempt is throttled](screenshots/flaw-4-after-2.png)<br>Terminal check showing 5 failed attempts followed by a denied 6th attempt using a valid credential (password hidden):<br>![After fixing authentication failures: terminal proof that 6th valid login attempt is denied](screenshots/flaw-4-after-3.png) |
| **5. Security Logging & Monitoring Failures** | Server terminal and missing `var/audit.jsonl` after failed logins and deletion:<br>![Before fixing security logging: audit events are missing](screenshots/flaw-5-before-1.png) | Server terminal and `var/audit.jsonl` with JSON events and a 3rd-failure alert:<br>![After fixing security logging: JSON audit events and alert are recorded](screenshots/flaw-5-after-1.png) |

---

## Running Tests

The test suite checks normal application behavior and all five baseline flaws. In a separate terminal with `.venv` activated, generate a temporary `REPORT_NOTE_ENCRYPTION_KEY` so Django's test database can apply historical migrations `0003`–`0005`.

**Linux / macOS:**
```bash
export REPORT_NOTE_ENCRYPTION_KEY="$(python3 -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())')"
python3 manage.py check
python3 manage.py test -v 2
```

**Windows (PowerShell):**
```powershell
$env:REPORT_NOTE_ENCRYPTION_KEY = python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
python manage.py check
python manage.py test -v 2
```
