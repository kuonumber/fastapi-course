# JobBoard backend

## Local development

From the repository root:

```sh
cd backend
python -m venv ../env
source ../env/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, use `..\env\Scripts\Activate.ps1` to activate the environment.

Copy `.env.example` to `.env` in `backend/` if you do not already have a local file.
Generate a fresh value with Python’s `secrets.token_hex(32)` or your secrets manager
and store it as `SECRET_KEY`. Keep `.env` private. Process environment variables
take precedence, including explicitly empty values. The app loads configuration at
startup.

Run `uvicorn main:app --reload` from `backend/` and open <http://127.0.0.1:8000/>.
SQLite is the default and uses the existing `backend/sql_app.db`.

To use PostgreSQL, set `DATABASE_BACKEND=postgresql` and supply `POSTGRES_USER`,
`POSTGRES_PASSWORD`, and `POSTGRES_DB`. Use a unique generated database password of
at least 16 characters. `POSTGRES_SERVER` and `POSTGRES_PORT` default to `localhost`
and `5432`. Enter the password literally, quoting it in the dotenv file if needed.
Missing or invalid required settings stop startup.

## Deployment and rotation

Inject settings from the deployment’s secret store as process environment
variables. Set a freshly generated `SECRET_KEY` for each environment and share
it across the instances in that environment. Use `uvicorn main:app` from
`backend/` for the server entry point.

If a deployment used an earlier shared configuration, replace its JWT key.
For PostgreSQL deployments that reused database credentials, rotate the database
role password or provision a replacement role with the required permissions.
Update the application’s database settings and revoke the previous credentials
once the new ones are in use.

Restart or replace every instance with the new settings and remove instances
still using the previous key. The updated instances reject previously issued
tokens. Clear saved tokens or cookies and sign in again.
