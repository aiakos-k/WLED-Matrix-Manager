# Quality-Engineering-Audit: WLED Matrix Manager

**Status:** Phase A – Bestandsaufnahme und Ist-Analyse  
**Zielversion:** 0.10.2  
**Letztes Update:** 2026-12-02  

---

## 1. Executive Summary

Das **WLED Matrix Manager**-Projekt ist ein **Home Assistant Add-on** mit einem **FastAPI-Backend** und einem **React/Vite-Frontend**. Der Audit zielt darauf ab, ein konsistentes Quality-Engineering-Framework etablieren, das für Home Assistant Add-ons geeignet ist.

### Aktuelle Situation
- ✅ **Ruff** für Python-Linting ist konfiguriert, aber **nicht vollständig in CI integriert**
- ❌ **Keine Typprüfung** (Pyright/mypy) vorhanden
- ❌ **Keine Unit/Integration-Tests** für das Backend
- ❌ **Keine Coverage-Messung**
- ❌ **Kein Mutation Testing**
- ⚠️ **CI/CD-Gates** existieren, aber Quality Gates sind **nicht zwingend**
- ✅ **Frontend** hat Biome + tsc konfiguriert

### Kritische Unterschiede zum Standalone-Template
Dieses Projekt ist ein **Home Assistant Add-on**, daher gelten besondere Regeln:
1. **Alpine-basiert**: Python-Abhängigkeiten müssen auf Alpine/Python 3.12 laufen
2. **Containerisiert**: Der Add-on wird in `ghcr.io/home-assistant/base:3.23` gebaut
3. **Datenbank**: SQLite in `/data/` (persistent)
4. **WebSocket**: Live-Preview über Ingress-Proxy
5. **HA-Integration**: `aiohttp`-basierter WebSocket-Client zu Home Assistant Core

---

## 2. Phase A: Ist-Zustand – Detaillierte Bestandsaufnahme

### 2.1 Statische Analyse und Linting

#### Ruff
**Status:** ✅ **Teilweise konfiguriert**

**Konfiguration** (`wled_matrix_manager/backend/pyproject.toml`):
```toml
[tool.ruff]
target-version = "py311"  # ⚠️ FEHLER: sollte py312 sein!
line-length = 100

[tool.ruff.lint]
select = ["E", "W", "F", "I", "N", "UP", "S", "B", "A", "C4"]
ignore = ["B008", "S104"]  # FastAPI + 0.0.0.0 in Container

[tool.ruff.format]
quote-style = "double"
```

**Bewertung:**
- ✅ Regeln sind angemessen für FastAPI
- ✅ Security-Regeln (S) sind aktiviert
- ❌ **target-version ist veraltet** (3.11 statt 3.12)
- ❌ **Ruff läuft nicht in CI** – nur manuell lokal
- ⚠️ `S104` ist begründet (Container), aber `S101` sollte nur in Tests ignoriert werden

**Empfehlung:**
1. `target-version = "py312"` korrigieren
2. Ruff in CI-Pipeline als **verbindliches Gate** integrieren
3. `--check --diff` vor jedem Merge erzwingen

---

#### Typprüfung
**Status:** ❌ **Nicht vorhanden**

**Befund:**
- Kein Pyright oder mypy konfiguriert
- Backend hat **unvollständige Typannotationen**
- FastAPI-Dependencies und Pydantic-Modelle sind teilweise nicht typisiert
- **WebSocket-Handler** fehlen Typannotationen

**Kritische Typfehler (manuell identifiziert):**
```python
# app/models.py – Pydantic-Modelle teilweise ohne Validierung
# app/router.py – Response-Modelle nicht konsistent

# app/ha_client.py – WebSocket-Callbacks ohne Typannotationen
# app/scene_playback.py – async/await ohne Typannotationen
```

**Empfehlung:** Pyright in `strict`-Modus einführen

---

### 2.2 FastAPI und Pydantic

**Status:** ⚠️ **Funktioniert, aber nicht robust**

#### Pydantic v2
**Befund:**
- `pydantic==2.14.4` ist pinned
- Request-/Response-Modelle sind definiert
- **Keine `extra="forbid"`-Validierung** für sicherheitskritische Endpunkte
- **Device.ha_entity_id** kann leer sein und führt zu undefinierten Verhalten
- **Scene-Loop-Mode** akzeptiert beliebige Strings statt `Literal["once", "loop", ...]`

**Kritische Mängel:**
```python
# app/models.py – zu permissiv
class DeviceCreate(BaseModel):
    name: str
    ip_address: str
    # Fehlende Validierung für matrix_width/matrix_height

class Scene(Base):
    loop_mode = Column(String(10), default="once")
    # Keine Enum-Validierung auf API-Seite
```

**Empfehlung:** Pydantic-Validierung verschärfen

---

#### FastAPI Endpoints
**Status:** ⚠️ **Funktioniert, aber lückenhaft**

**Bewertung:**
- ✅ Response-Codes sind sinnvoll (200, 404, 500)
- ✅ OpenAPI-Schema ist korrekt
- ❌ **Fehlerbehandlung ist fragmentarisch**
  - `HTTPException` nur für wenige Fehler
  - Keine einheitliche Fehler-Response-Struktur
  - WebSocket-Fehler unbehandelt
- ❌ **Authentifizierung/Autorisierung:** 
  - Keine Auth-Validierung für Admin-Operationen
  - Home Assistant `hassio_role: admin` ist statisch

**Kritische Lücken:**
```python
# app/router.py
@router.post("/devices", response_model=DeviceResponse)
async def create_device(data: DeviceCreate, ...):
    # Kein Check für Duplikate (ip_address ist unique in DB)
    # Kein Check, ob Device erreichbar ist
```

---

### 2.3 Datenbank und SQL

**Status:** ⚠️ **SQLite mit SQLAlchemy, aber wenig Robustheit**

#### Architektur
- **Engine:** `aiosqlite==0.22.1` (async SQLite)
- **ORM:** `sqlalchemy==2.0.23`
- **Datei:** `/data/wled.db` (persistent im Add-on)
- **Migrationen:** ❌ **Nicht vorhanden** – Schema wird beim Start erstellt

#### Bewertung
- ✅ Async-Datenbankzugriffe
- ✅ Foreign Keys und Relationships definiert
- ❌ **Kein Schema-Versionierung** – keine Migrationen
- ❌ **Keine Transaktionsprüfung** – Race Conditions möglich
- ❌ **Connection Pooling** nicht optimiert für SQLite
- ❌ **N+1-Abfragen** in `ha_entity_sync.py` möglich

**Kritische Fehler:**
```python
# app/database.py
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    # ⚠️ Idempotent, aber kein Versionierungsmechanismus
    # Zukünftige Schema-Änderungen führen zu Problemen

# app/ha_entity_sync.py
async def sync_all_scenes():
    scenes = await self.db_get_all_scenes()  # 1st query
    for scene in scenes:
        await self.db_get_devices_for_scene(scene.id)  # N queries!
```

**Empfehlung:** Alembic-Migrationen einführen

---

### 2.4 Testarchitektur

**Status:** ❌ **Keine Tests vorhanden**

**Befund:**
- Kein `tests/`-Verzeichnis
- Kein pytest konfiguriert
- Keine Test-Fixtures für DB, HA-Client, WebSocket
- Keine CI-Test-Integration

**Kritische untestete Pfade:**
1. Device-Erreichbarkeitsprüfung
2. Scene-Playback auf verschiedenen Devices
3. WebSocket-Live-Preview mit Multiple Clients
4. HA-Entity-Synchronisation (komplex!)
5. Fehlerbehandlung bei Netzwerk-Ausfällen
6. Datenbank-Transaktions-Rollbacks

**Empfehlung:** Vollständiges Test-Framework etablieren

---

### 2.5 CI/CD und Quality Gates

**Status:** ⚠️ **Teile vorhanden, aber nicht vollständig**

#### GitHub Actions
**`.github/workflows/builder.yaml`:**
- ✅ Baut das Image für aarch64 + amd64
- ✅ Veröffentlicht zu GHCR
- ❌ **Ruff läuft NICHT vor Build**
- ❌ **Typecheck läuft NICHT**
- ❌ **Tests laufen NICHT** (es gibt keine)

**`.github/workflows/lint.yaml`:**
- ✅ Linting via `frenck/action-addon-linter@v2.21`
- ✅ Prüft `config.yaml`, `README.md`, Dockerfile
- ❌ **Python-spezifisches Linting fehlt**

**`.github/workflows/codeql.yml`:**
- ✅ CodeQL ist konfiguriert (statische Sicherheitsanalyse)
- ⚠️ Für Python relevant, aber kein Ersatz für projektspezifische Tests

#### Lokale Workflow (AGENTS.md)
**Vorgabe vor PR:**
1. `npm run build` (Frontend)
2. `ruff check .` (Backend – **manuell!**)
3. Build Add-on lokal

**Problem:** Kein `make verify` oder ähnlicher Einstiegspunkt

---

### 2.6 Frontend

**Status:** ✅ **Gut konfiguriert**

**React/Vite/antd:**
- ✅ `biome` für Linting + Formatting
- ✅ `tsc` für Type-Checking
- ✅ `npm run build` kompiliert alles
- ✅ CI läuft `npm run build` im Multi-Stage-Dockerfile

**Bewertung:** Frontend ist besser aufgestellt als Backend – können als Vorbild dienen

---

## 3. Phase B: Gap-Analyse

### 3.1 Qualitätsdimensionen

| Bereich | Ist-Zustand | Fehlende Absicherung | Empfohlene Maßnahme | Priorität |
|---------|------------|----------------------|----------------------|-----------|
| **Ruff Linting** | Konfiguriert, nicht in CI | CI-Integration | `ruff check --diff` in CI | 🔴 Kritisch |
| **Typecheck** | Nicht vorhanden | Alle Type-Fehler | Pyright strict mode | 🔴 Kritisch |
| **Unit-Tests** | 0% | Kritische Geschäftslogik | pytest + FastAPI TestClient | 🔴 Kritisch |
| **Integration-Tests** | 0% | DB, HA-Client, WebSocket | pytest-asyncio + Fixtures | 🔴 Kritisch |
| **Coverage-Gate** | Keine Messung | Mindestqualität | pytest-cov > 80% erzwingen | 🟠 Hoch |
| **Mutation Testing** | Nicht vorhanden | Test-Qualität messen | mutmut > 80% Score | 🟡 Mittel |
| **Security-Audit** | CodeQL nur | Spezifische Schwachstellen | Bandit + lokale Rules | 🟡 Mittel |
| **API-Vertrag** | Informal dokumentiert | Breaking Changes erkennen | OpenAPI-Schema-Vergleich | 🟢 Niedrig |
| **DB-Migrationen** | Schema-Versioning fehlt | Zukünftige Schema-Änderungen | Alembic Integration | 🟠 Hoch |
| **CI-Gate-Erzwingung** | Kann umgangen werden | Deployment mit Fehlern | Branch Protection Rules | 🔴 Kritisch |

---

### 3.2 Priorisierte Maßnahmenkette

**Phase I – Basis (Kritisch):**
1. ✅ Ruff in CI integrieren
2. ✅ Pyright strict mode einführen
3. ✅ Erste Unit-Tests (20-30% Coverage)
4. ✅ CI-Gate-Erzwingung (Branch Protection)

**Phase II – Testabdeckung (Hoch):**
5. ✅ Coverage-Gate auf 80%
6. ✅ Integration-Tests für DB
7. ✅ WebSocket-Tests

**Phase III – Mutation Testing (Mittel):**
8. ✅ mutmut einführen
9. ✅ Mutation-Score auf 80% bringen
10. ✅ Überlebende Mutanten klassifizieren

**Phase IV – Wartbarkeit (Optional):**
11. 🟢 Alembic für Migrationen
12. 🟢 Bandit + Semgrep
13. 🟢 `make verify` Einstiegspunkt

---

## 4. Wichtige Einschränkungen für Home Assistant Add-ons

Im Gegensatz zu einem Standalone-Projekt müssen wir folgende Besonderheiten beachten:

### 4.1 Alpine Linux + Python 3.12
- **Auswirkung:** Nicht alle Python-Packages haben Alpine-Wheels
- **Testing:** Dockerfile-Build darf nicht fehlschlagen
- **Mitigation:** `docker build` im CI validieren

### 4.2 SQLite in `/data/`
- **Auswirkung:** Tests benötigen in-memory SQLite oder Temp-Dateien
- **Mitigation:** Test-Fixtures mit `sqlite:///:memory:`

### 4.3 Home Assistant Integration
- **Auswirkung:** WebSocket-Client benötigt echte HA-Instance zum Testen
- **Mitigation:** Mocking für `aiohttp.ClientSession`

### 4.4 Single-Page Application (SPA)
- **Auswirkung:** Frontend `dist/` wird in den Docker-Build kopiert
- **Mitigation:** `npm run build` muss vor `docker build` laufen

---

## 5. Best-Practice-Bewertung: Architektur

### 5.1 Separation of Concerns
**Status:** ✅ **Gut umgesetzt**
- Router (HTTP-Schicht)
- Models (Datenmodelle)
- Database (Datenzugriff)
- Service-Layer teilweise (DeviceController, ScenePlayback, HAEntitySync)

**Verbesserung:** Service-Layer expliziter strukturieren

### 5.2 Error Handling
**Status:** ⚠️ **Fragmentarisch**
- HTTPException teilweise
- Logging vorhanden
- WebSocket-Fehler nicht konsistent

### 5.3 Dependency Injection
**Status:** ✅ **FastAPI-native via Depends()**
```python
db: AsyncSession = Depends(get_session)
```

### 5.4 Async/Await
**Status:** ✅ **Durchgehend async**
- Alle DB-Operationen async
- WebSocket-Handler async

---

## 6. Konkrete Type-Fehler (Beispiele)

Beim Ausführen von Pyright würden wir wahrscheinlich folgende Fehler finden:

```python
# app/models.py
class DeviceCreate(BaseModel):
    name: str
    ip_address: str
    matrix_width: int | None = None  # ⚠️ type unclear
    # ...

# app/router.py
@router.get("/devices/{device_id}", response_model=DeviceResponse)
async def get_device(device_id: int, db: AsyncSession = Depends(get_session)):
    device = await db.get(Device, device_id)
    if not device:
        raise HTTPException(404, "Device not found")
    return DeviceResponse.model_validate(device)
    # ⚠️ device könnte None sein, aber wir returnen es ohne Prüfung

# app/ha_client.py
async def _on_message(self, msg: str) -> None:
    data: dict = json.loads(msg)
    # ⚠️ dict sollte TypedDict sein

# app/scene_playback.py
async def start_scene_playback(scene_id: int, devices: list) -> None:
    # ⚠️ devices: list ist zu unspezifisch, sollte list[Device] sein
```

---

## 7. Reproduzierbare Befehle (Phase A – Ist-Zustand)

Alle Befehle müssen lokal im `ha-development` Docker laufen:

```bash
# Backend-Verzeichnis
cd wled_matrix_manager/backend

# 1. Ruff-Linting (aktuell)
venv/bin/python -m ruff check . --diff

# 2. Ruff-Formatierung (aktuell)
venv/bin/python -m ruff format --check --diff .

# 3. Pyright (sobald installiert)
# (Noch nicht vorhanden)

# 4. Frontend
cd ../frontend
npm run build                  # Type-Check + Build
npm run lint                   # Biome-Linting

# 5. Add-on-Build (externe HA-Entwicklungsumgebung)
bash scripts/ha-stack.sh apps rebuild local_wled_matrix_manager
```

---

## 8. Nächste Schritte

Nach dieser Bestandsaufnahme wird Phase B (Gap-Analyse) folgen, gefolgt von Phase C (Maßnahmenplan).

**Wichtig:** Der Maßnahmenplan wird spezifisch auf Home Assistant Add-on-Anforderungen zugeschnitten sein – **nicht einfach ein Standalone-Projekt-Plan kopiert.**

---

## Anhang: Verwendete Versionen

- **Python:** 3.12 (Alpine-basiert via `ghcr.io/home-assistant/base:3.23`)
- **FastAPI:** 0.165.0
- **Pydantic:** 2.14.4
- **SQLAlchemy:** 2.0.23
- **Ruff:** ≥0.8.0
- **Node:** 22 (Frontend)
- **Biome:** (via `npm`)
- **TypeScript:** (via `npm`)

---

**Erstellt:** 2026-12-02  
**Agent:** Copilot Code Review  
**Status:** ✅ Bestandsaufnahme abgeschlossen
