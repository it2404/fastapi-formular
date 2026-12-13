# FastAPI Dotazník

Jednoduchý, ale kompletní dotazníkový systém postavený na **FastAPI**. Připravený
pro lokální vývoj, Docker i nasazení do **Kubernetes / Rancheru**.

Uživatel si vybere dotazník, vyplní ho a administrátor vidí agregované výsledky.
Data jsou uložená v databázi (SQLite pro vývoj, PostgreSQL pro produkci).

## Funkce

- Vytváření dotazníků s otázkami typu **volný text**, **jedna odpověď** a **více odpovědí**
- Veřejné vyplnění dotazníku přes webové rozhraní
- Administrace chráněná HTTP Basic autentizací (`/admin`)
- Agregované výsledky (sloupcové grafy u voleb, seznam textových odpovědí)
- JSON API + automatická OpenAPI dokumentace (`/docs`)
- Health checky `/healthz` a `/readyz` pro Kubernetes
- Docker image (non-root), `docker-compose` s PostgreSQL
- Kubernetes manifesty pro Rancher + Kustomize
- GitHub Actions: lint, testy, build a publikace image do GHCR

## Struktura projektu

```
.
├── app/
│   ├── main.py          # vstupní bod aplikace, health checky
│   ├── config.py        # konfigurace z prostředí
│   ├── database.py      # SQLAlchemy engine + session
│   ├── models.py        # ORM modely (Survey, Question, Response, Answer)
│   ├── schemas.py       # Pydantic schémata
│   ├── services.py      # logika pro vytváření a výsledky
│   ├── security.py      # HTTP Basic auth pro admina
│   ├── routers/         # pages, admin, api
│   ├── templates/       # Jinja2 šablony
│   └── static/          # CSS + JS
├── tests/               # pytest testy
├── k8s/                 # Kubernetes manifesty (Kustomize)
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Lokální spuštění

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env
uvicorn app.main:app --reload
```

Aplikace poběží na <http://localhost:8000>.

- Web: <http://localhost:8000/>
- Administrace: <http://localhost:8000/admin> (výchozí `admin` / `admin`)
- API dokumentace: <http://localhost:8000/docs>

## Konfigurace (proměnné prostředí)

| Proměnná          | Výchozí                              | Popis                              |
| ----------------- | ------------------------------------ | ---------------------------------- |
| `DATABASE_URL`    | `sqlite:///./data/dotaznik.db`       | Připojení k DB (SQLAlchemy URL)    |
| `ADMIN_USERNAME`  | `admin`                              | Uživatel administrace              |
| `ADMIN_PASSWORD`  | `admin`                              | Heslo administrace                 |
| `SEED_DEMO`       | `true`                               | Vytvořit ukázkový dotazník         |
| `LOG_LEVEL`       | `info`                               | Úroveň logování                    |

> V produkci vždy změň `ADMIN_PASSWORD` a použij silná hesla!

## Docker

Spuštění s PostgreSQL:

```bash
docker compose up --build
```

Aplikace bude na <http://localhost:8000>.

Samostatný image:

```bash
docker build -t fastapi-dotaznik .
docker run -p 8000:8000 -e ADMIN_PASSWORD=change-me fastapi-dotaznik
```

## API

| Metoda | Cesta                        | Popis                          | Auth  |
| ------ | ---------------------------- | ------------------------------ | ----- |
| GET    | `/api/health`                | Stav aplikace                  | -     |
| GET    | `/api/surveys`               | Seznam aktivních dotazníků     | -     |
| GET    | `/api/surveys/{id}`          | Detail dotazníku s otázkami    | -     |
| POST   | `/api/surveys`               | Vytvoření dotazníku            | Basic |
| POST   | `/api/surveys/{id}/responses`| Odeslání odpovědí              | -     |
| GET    | `/api/surveys/{id}/results`  | Agregované výsledky            | Basic |

Příklad vytvoření dotazníku:

```bash
curl -u admin:admin -X POST http://localhost:8000/api/surveys \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Zpětná vazba",
    "description": "Krátký dotazník",
    "questions": [
      {"text": "Jméno?", "qtype": "text", "required": true},
      {"text": "Spokojenost?", "qtype": "single", "required": true,
       "options": ["Ano", "Ne"]}
    ]
  }'
```

## Nasazení do Kubernetes / Rancheru

### 1. Publikuj image

Nejjednodušeji přes GitHub Actions – po pushi do `main` se image publikuje do
`ghcr.io/<github-owner>/fastapi-dotaznik:latest`.

Nebo ručně:

```bash
docker build -t ghcr.io/<github-owner>/fastapi-dotaznik:latest .
docker push ghcr.io/<github-owner>/fastapi-dotaznik:latest
```

### 2. Uprav manifesty

- `k8s/deployment.yaml` – změň `image` na svůj image
- `k8s/ingress.yaml` – změň `host` na svou doménu
- `k8s/secret.yaml` – **změň hesla** (a odpovídajícím způsobem `DATABASE_URL`)
- `k8s/kustomization.yaml` – volitelně uprav tag image

### 3. Nasaď

```bash
kubectl apply -k k8s
kubectl -n dotaznik get pods,svc,ingress
```

### Rancher

1. V Rancher UI otevři svůj cluster → **Import YAML** a vlož obsah souborů z `k8s/`
   (nebo použij `kubectl apply -k k8s` proti clusteru z Rancheru).
2. Případně přidej repozitář přes **Fleet** (Continuous Delivery) – Rancher si
   manifesty bude synchronizovat z Gitu.
3. Pro HTTPS použij cert-manager (viz komentář v `k8s/ingress.yaml`) nebo TLS
   certifikát nakonfiguruj v Rancheru.

Manifesty obsahují `Deployment` aplikace (2 repliky), `Service`, `Ingress`,
`ConfigMap`, `Secret` a PostgreSQL (`Deployment` + `PVC` + `Service`).

> Pro produkci zvaž spravovanou databázi (RDS, Cloud SQL…) nebo PostgreSQL
> Operator místo jednoduchého `Deployment`u.

## Testy a lint

```bash
pip install -r requirements-dev.txt
ruff check .
pytest
```

## Licence

[MIT](LICENSE)
