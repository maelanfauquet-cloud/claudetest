# SIRET Check

SaaS de validation automatique des SIRET de vos clients, alimenté par la base
publique INSEE (Sirene V3) et branché sur **Salesforce** et **Microsoft
Dynamics 365**. Pensé pour remplacer des prestataires payants comme Altares
ou CreditSafe sur le cas d'usage "mes SIRETs CRM sont-ils valides et à jour".

## Ce que fait le service

- **Validation temps réel** d'un SIRET : contrôle de format (Luhn, règle
  spéciale La Poste) + appel INSEE pour récupérer raison sociale, NAF,
  adresse, état administratif (actif / fermé).
- **Validation en lot** jusqu'à 500 SIRET par appel API.
- **Synchronisation CRM** : on itère les comptes Salesforce / Dynamics,
  on valide chaque SIRET, et on écrit le résultat (statut, date,
  dénomination, NAF) dans le compte CRM.
- **Multi-tenant** : chaque organisation cliente dispose de son propre
  cache et de ses propres connexions CRM.
- **Cache DB** pour limiter les appels INSEE (TTL configurable, 24h par
  défaut).

## Architecture

```
FastAPI (app/main.py)
 ├── /api/v1/siret/validate         ← validation temps réel
 ├── /api/v1/siret/batch            ← validation en lot
 ├── /api/v1/connections            ← CRUD connexions CRM
 ├── /api/v1/sync/jobs              ← démarrage / suivi des synchros
 └── /api/v1/tenants                ← bootstrap tenants + clés API
           │
           ▼
  Validator (app/services/validator.py)
           │
   ┌───────┴────────┐
   ▼                ▼
INSEE API        Postgres
(Sirene V3)      (cache + multi-tenant)
   ▲
   │
Worker ARQ (app/worker.py)
   ▲
   │
CRM connectors (app/services/crm/)
   ├── Salesforce (simple_salesforce)
   └── Dynamics 365 (Dataverse Web API + MSAL)
```

## Démarrage rapide

```bash
cp .env.example .env
# Éditer .env et renseigner au moins APP_SECRET_KEY et INSEE_API_KEY.

docker compose up --build
```

L'API écoute sur http://localhost:8000 (Swagger : `/docs`).

### Obtenir une clé d'API

```bash
# 1. Créer un tenant
curl -X POST http://localhost:8000/api/v1/tenants \
  -H "Content-Type: application/json" \
  -d '{"name":"Acme","slug":"acme"}'

# 2. Générer une clé d'API (copiez `plaintext` immédiatement, il ne sera plus
#    jamais ré-affiché).
curl -X POST http://localhost:8000/api/v1/tenants/<TENANT_ID>/api-keys \
  -H "Content-Type: application/json" \
  -d '{"name":"main"}'
```

### Valider un SIRET

```bash
curl -X POST http://localhost:8000/api/v1/siret/validate \
  -H "X-API-Key: sc_..." \
  -H "Content-Type: application/json" \
  -d '{"siret":"73282932000074"}'
```

Réponse :

```json
{
  "siret": "73282932000074",
  "status": "valid",
  "checksum_ok": true,
  "establishment": {
    "legal_name": "LES ETS EXEMPLE",
    "naf_code": "62.01Z",
    "postal_code": "75002",
    "city": "PARIS",
    "active": true
  }
}
```

### Branchement Salesforce

1. Créer une Connected App Salesforce avec les scopes `api` et
   `refresh_token`.
2. Obtenir un access token (flow OAuth côté client, non fourni ici).
3. Déclarer la connexion :

```bash
curl -X POST http://localhost:8000/api/v1/connections \
  -H "X-API-Key: sc_..." \
  -H "Content-Type: application/json" \
  -d '{
    "kind":"salesforce",
    "label":"prod",
    "salesforce": {
      "instance_url":"https://acme.my.salesforce.com",
      "access_token":"00D..."
    }
  }'
```

4. Champs custom à créer côté Salesforce sur `Account` (mapping par défaut) :
   - `SIRET__c` (Text 14) — source du SIRET
   - `SIRET_Status__c` (Picklist : `valid`, `invalid`, `not_found`, `closed`)
   - `SIRET_Checked_At__c` (Datetime)
   - `SIRET_NAF__c` (Text 10)

### Branchement Dynamics 365

1. Enregistrer une application dans Azure AD avec le permission
   `Dynamics CRM / user_impersonation` (ou *client credentials*).
2. Autoriser l'application dans Dataverse (`Application users`).
3. Déclarer la connexion :

```bash
curl -X POST http://localhost:8000/api/v1/connections \
  -H "X-API-Key: sc_..." \
  -H "Content-Type: application/json" \
  -d '{
    "kind":"dynamics365",
    "label":"prod",
    "dynamics": {
      "tenant_id":"...",
      "client_id":"...",
      "client_secret":"...",
      "resource_url":"https://acme.crm4.dynamics.com"
    }
  }'
```

4. Champs à créer sur `account` (mapping par défaut) :
   `new_siret`, `new_siret_status`, `new_siret_checked_at`, `new_siret_naf`.

### Lancer une synchro complète

```bash
curl -X POST http://localhost:8000/api/v1/sync/jobs \
  -H "X-API-Key: sc_..." \
  -H "Content-Type: application/json" \
  -d '{"connection_id":"<CONNECTION_ID>"}'
```

Le job est exécuté par le worker ARQ (voir `docker compose logs worker`).
Pour suivre l'avancement :

```bash
curl http://localhost:8000/api/v1/sync/jobs/<JOB_ID> -H "X-API-Key: sc_..."
```

## Pourquoi c'est suffisant pour remplacer Altares / CreditSafe sur ce cas

Altares et CreditSafe couvrent bien plus (scoring, solvabilité,
dirigeants, bilans…). Sur le périmètre **"mes SIRET sont-ils valides,
actifs, à jour"**, la base INSEE publique suffit et elle est gratuite.
Ce service apporte la valeur ajoutée que vos équipes attendaient :

- la plomberie CRM (lecture + écriture)
- la planification (synchros récurrentes, idempotence)
- le cache et la gestion du rate-limit INSEE
- l'isolation par tenant
- la traçabilité (jobs, compteurs, erreurs)

## Tests

```bash
pip install .[dev]
pytest
```

Le test suite couvre :

- Validation Luhn + règle La Poste (`tests/test_siret_validation.py`)
- Parsing des payloads INSEE (`tests/test_insee_parser.py`)
- Client INSEE avec mock HTTP (`tests/test_insee_client.py`)
- Sécurité : clés d'API, chiffrement Fernet (`tests/test_security.py`)

## Sécurité

- Les credentials CRM sont chiffrés en base via Fernet (dérivé de
  `APP_SECRET_KEY`). Ils ne sont jamais ré-exposés.
- Les clés d'API sont stockées en SHA-256 ; seule la valeur au moment
  de la création est ré-affichée.
- Les endpoints d'administration (`/api/v1/tenants`) sont non
  authentifiés pour le bootstrap ; à protéger en production par un
  token admin ou une IP allow-list.

## Roadmap raisonnable

- Endpoint CSV import / export
- Webhooks sur changement d'état SIRET
- UI d'administration (Next.js)
- Support OAuth 3-legged pour Salesforce (refresh tokens)
- Enrichissement NAF (libellés) via la nomenclature INSEE
- Alertes sur SIRET fermés
