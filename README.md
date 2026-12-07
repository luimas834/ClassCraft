# ClassCraft

An automated, constraint-based class routine generator for university departments.

ClassCraft builds a department's weekly class routine. The routine committee enters the teachers,
rooms, classes, courses and lessons, and a constraint solver (Google OR-Tools CP-SAT) generates a
routine with no clashes. The committee adjusts the result by dragging cards on a grid and
publishes it. Students need no account: the published routine is a public page that works on a
phone.

Scope: one department, one semester.

## Course

SWE 4506 — Design Project-I
B.Sc. in Software Engineering;
Department of Computer Science and Engineering (CSE)
Islamic University of Technology-IUT, OIC

## Team

| Name | Student ID |
|---|---|
| S.M. Samiul Hossain | 230042110 |
| Maliha Tasnim Khan | 230042127 |
| Arafat Hosen | 230042151 |

Supervisor: Asaduzzaman Herok, Lecturer, CSE.

## Technology

Python 3.12 with OR-Tools CP-SAT for the solver, FastAPI and PostgreSQL 17 for the backend,
React with Vite and Tailwind CSS for the frontend, Docker Compose for running it all.

## How to run

Everything runs in Docker. Nothing is installed on your own machine.

Words used below: an **image** is a packed copy of a program with everything it needs, a
**container** is a running image, and **Docker Compose** starts several containers together from one
file.

### First run, for someone who has never used Docker

1. Install **Docker Desktop** (Windows or macOS) or Docker Engine with the Compose plugin (Linux).
   Start it and wait until it says it is running.
2. Install **Git** and open a terminal.
3. Get the code:

   ```bash
   git clone git@github.com:luimas834/ClassCraft.git
   cd ClassCraft
   ```

4. Copy the settings file. You do not need to edit it for a first try. On Windows PowerShell use
   `copy .env.example .env`.

   ```bash
   cp .env.example .env
   ```

5. Build and start everything. The first time this downloads and builds for a few minutes. Leave the
   terminal open; it shows the logs.

   ```bash
   docker compose up --build
   ```

6. When you see `Application startup complete`, open <http://localhost:5173> in a browser. The page
   shows the department header and **Coming soon: SCR-01 Public routine**; the routine itself is
   drawn there in a later iteration. Sign in at <http://localhost:5173/login>. The API
   documentation, which FastAPI writes by itself, is at <http://localhost:8000/docs>.
7. To stop: press `Ctrl+C` in the terminal, or run `docker compose down` in another terminal. Your
   data is kept.
8. To start again later: `docker compose up`. You only need `--build` again when the dependencies
   change.

Change the values marked `change-me` in `.env` before anyone outside the team can reach the app.

### Everyday commands

| Command | What it does |
|---|---|
| `make up` | Start the database, backend and frontend in the background |
| `make down` | Stop them. The database keeps its files |
| `make logs` | Follow what all three services are printing |
| `make psql` | Open a database prompt |
| `make shell` | Open a shell inside the backend container |
| `make test` | Run the backend and frontend tests |
| `make benchmark` | Measure the solver and print one line per instance |

### If something looks broken

- `docker compose logs backend` shows the backend's messages.
- "port is already allocated" means another program is using 5432, 8000 or 5173. Stop that program,
  or change the number on the left of the `ports:` line in `docker-compose.yml`.
- On Windows, keep the repository inside the WSL 2 file system, otherwise saving a file does not
  reload the page.
- Editing `code/frontend/src/App.jsx` should update the browser without a restart. If it does not,
  the source folder is not mounted; check that you started the stack from the repository folder.

## Deploy

The development stack above mounts the source folders and reloads on every save. Production uses
the same code packed differently: the React app is built into static files, Caddy serves them and
forwards `/api` to the backend, nothing is mounted, only ports 80 and 443 are open, and every
service restarts by itself.

You need one Ubuntu 24.04 machine with 2 CPU cores, 4 GB of memory and 30 GB of disk. Ask the
department for a virtual machine first; it costs nothing and is where the software should live
after the course.

### 1. Get the server

Create the machine and note its IP address. In the provider's firewall open **only** ports 22
(SSH), 80 and 443. Sign in with an SSH key, not a password.

### 2. Install Docker

On the server, follow Docker's official instructions for Ubuntu to install Docker Engine and the
Compose plugin, then install Git and Make and add your user to the `docker` group. Sign out and in
again, and check:

```bash
docker compose version
```

### 3. Get the code

The repository is private, so create a read-only **deploy key** in the repository settings on
GitHub and put its private half on the server. Then:

```bash
sudo git clone git@github.com:luimas834/ClassCraft.git /opt/classcraft
```

### 4. Set the secrets

```bash
cd /opt/classcraft && cp .env.example .env && chmod 600 .env
```

Edit `.env` and change every one of these. **This file is never committed.**

| Variable | What to put |
|---|---|
| `POSTGRES_PASSWORD` | A long random password |
| `DATABASE_URL` | The same password, inside the connection string |
| `SECRET_KEY` | At least 32 random characters — use `openssl rand -hex 32` |
| `FIRST_ADMIN_EMAIL` | The email of the first committee member |
| `FIRST_ADMIN_PASSWORD` | A password they change at first sign-in |
| `COOKIE_SECURE` | `true` with a domain, `false` with a bare IP address |
| `SEED_DATA` | `iut` for the first start, then `none` |
| `SOLVER_WORKERS` | `2` on a two-core machine |
| `SITE_ADDRESS` | See step 5 |

Keep a copy of `.env` in the team's password manager. A database backup does not contain it.

### 5. Set the address

| Situation | `SITE_ADDRESS` | `COOKIE_SECURE` | What you get |
|---|---|---|---|
| A domain points at the server | `classcraft.example.edu` | `true` | HTTPS with a certificate Caddy gets and renews by itself |
| Only an IP address | `:80` | `false` | Plain HTTP. Good enough for staging, not for real teacher accounts |
| Inside the campus network | the internal name IT gave you | `false` unless IT provides a certificate | Works on campus |

With a domain, create an A record pointing the name at the server's IP address **before** you
start, because Caddy asks for the certificate at first start.

### 6. Start

```bash
make prod-up
```

The first build takes a few minutes. Watch it come up:

```bash
make prod-ps
```

Wait until `db`, `backend`, `worker` and `web` all say healthy. Open the address, press **Staff
sign in**, sign in with the first committee account and choose a new password. Then set
`SEED_DATA=none` in `.env` so nothing is ever seeded again.

### 7. Check it

- Open the public page on a phone, on mobile data rather than the campus wifi.
- Run **Check data** and one **Generate**, which proves the worker is running.
- Create the real committee accounts on the Users screen.
- Write the address at the top of this README.

### Updating a running server

```bash
cd /opt/classcraft && git fetch --tags && git checkout v1.0.1 && make prod-deploy
```

`make prod-deploy` pulls, rebuilds, restarts and waits for the health check. Migrations run by
themselves when the backend starts. Do not deploy in the two hours before a presentation.

### Production commands

| Command | What it does |
|---|---|
| `make prod-up` | Build and start the production stack |
| `make prod-down` | Stop it. The database and the certificates are kept |
| `make prod-ps` | Which services are up, and whether each is healthy |
| `make prod-logs` | Follow what the four services are printing |
| `make prod-deploy` | Pull, rebuild, restart, wait for the health check |

### Trying the production stack on a laptop

Useful before touching a server, and the fallback if the network fails on presentation day:

```bash
make prod-up
```

With `SITE_ADDRESS=:80` the app is then at <http://localhost>, the API at
<http://localhost/api/v1/health>, and reloading a deep link such as `/app/rules` works because
Caddy hands every unknown path to `index.html`. Stop it with `make prod-down` before starting the
development stack again; both want port 80 or 5173 and the same database volume name.

## Licence

MIT. See [LICENSE](LICENSE).
