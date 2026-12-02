# Quality-Engineering-Maßnahmenplan: WLED Matrix Manager

**Phase C – Implementierungs-Roadmap**  
**Letztes Update:** 2026-12-02

---

## Übersicht

Dieser Plan beschreibt die konkrete Umsetzung der in `QUALITY-AUDIT.md` identifizierten Lücken, **priorisiert nach kritikalität und Abhängigkeiten**.

Jede Phase ist **vollständig beschrieben**, mit klarem Scope, Abhängigkeiten und Abnahmekriterien.

---

## Phase I: Basis-Quality-Gates (Kritisch)

### I.1: Ruff-Linting in CI integrieren

**Begründung:** Ruff ist bereits konfiguriert, läuft aber nicht in CI → niedrige Hürde zur schnellen Verbesserung

**Betroffene Dateien:**
- `.github/workflows/lint.yaml` (erweitern)
- `wled_matrix_manager/backend/pyproject.toml` (korrigieren: target-version)

**Maßnahmen:**

1. **target-version korrigieren**
   - In `pyproject.toml`: `target-version = "py312"` (von py311)
   - Grund: Add-on läuft auf Python 3.12 (Alpine base 3.23)

2. **GitHub Actions erweitern**
   - Neuer Job in `lint.yaml` oder neuer Job in `builder.yaml`
   - Ausführen: `ruff check wled_matrix_manager/backend/ --diff`
   - Ausführen: `ruff format --check wled_matrix_manager/backend/`
   - Exit-Code > 0 muss Build fehlschlagen lassen

3. **Lokale AGENTS.md aktualisieren**
   - "Before opening a pull request" Sektion: `ruff format` Befehl hinzufügen
   - `ruff check . --diff` als verbindlich dokumentieren

**Erwartetes Ergebnis:**
- ✅ Ruff-Fehler werden in der CI erkannt
- ✅ PR kann nicht ohne bestandenes Ruff-Linting gemergt werden
- ✅ Lokale `ruff format` ist Standard vor Commit

**Aufwand:** ~15 Minuten (Dateien anpassen, CI testen)

**Abnahmekriterien:**
- [ ] `target-version = "py312"` korrigiert
- [ ] CI-Workflow hat Ruff-Step
- [ ] Ruff-Fehler führen zu CI-Fehler
- [ ] AGENTS.md dokumentiert Ruff-Workflow

---

### I.2: Pyright in striktem Modus einführen

**Begründung:** Python ist dynamisch, aber FastAPI + Pydantic erfordern starke Typisierung für Sicherheit

**Betroffene Dateien:**
- `wled_matrix_manager/backend/pyproject.toml` (neue Konfiguration)
- `wled_matrix_manager/backend/requirements-dev.txt` (Pyright hinzufügen)
- Backend-Code: Typ-Annotationen erweitern (Phase I.2b)

**Maßnahmen:**

#### I.2a: Pyright konfigurieren und installieren
1. `requirements-dev.txt` erweitern:
   ```
   ruff>=0.8.0
   pyright==1.1.XXX  # Latest stable
   pytest==7.4.3     # Wird in Phase II benötigt
   pytest-asyncio==0.23.2
   ```

2. `pyproject.toml` erweitern:
   ```toml
   [tool.pyright]
   include = ["app", "main.py"]
   pythonVersion = "3.12"
   typeCheckingMode = "strict"
   reportUnknownMemberType = true
   reportUnknownArgumentType = true
   reportUnknownVariableType = true
   ```

3. Lokale Ausführung testen:
   ```bash
   cd wled_matrix_manager/backend
   venv/bin/python -m pyright --version
   venv/bin/python -m pyright
   ```

#### I.2b: Kritische Type-Fehler beheben
Diese Phase lädt alle bestehenden Type-Fehler auf und dokumentiert sie:

1. Ausführen: `pyright --outputjson > pyright-report.json`
2. Report analysieren, kritische Fehler identifizieren
3. Incrementell beheben:
   - Pydantic-Modelle: `ConfigDict`, `Field` mit Validatoren
   - Response-Modelle: Explizite `Optional[T] | None`
   - Handler-Funktionen: Rückgabetypen
   - WebSocket: `Callable[[str], Coroutine[Any, Any, None]]`

4. Nicht behebbare Fehler: **Lokale** `# type: ignore[error-code]` mit Kommentar

#### I.2c: CI-Integration
1. GitHub Actions: Neuer Pyright-Step in `lint.yaml`
   ```yaml
   - name: Run Pyright type check
     run: |
       cd wled_matrix_manager/backend
       python -m pyright
   ```

**Erwartetes Ergebnis:**
- ✅ Alle Typen sind explizit oder korrekt inferiert
- ✅ Typecheck läuft in CI
- ✅ Typecheck ist **verbindliches Gate**
- ✅ ≤ 10 legitime `# type: ignore` Kommentare (je mit Grund)

**Aufwand:** ~2-3 Stunden (Pyright einrichten, Type-Fehler beheben)

**Abnahmekriterien:**
- [ ] Pyright in requirements-dev.txt
- [ ] Pyright-Config in pyproject.toml
- [ ] Lokale `pyright` läuft ohne Fehler (oder mit dokumentierten Ausnahmen)
- [ ] CI-Step für Pyright vorhanden
- [ ] PR-Merge blockiert bei Typfehler

---

### I.3: Erste Unit-Tests (Minimal Coverage)

**Begründung:** Backend hat ZERO Tests. Auch kleine Test-Suite bringt große Verbesserung

**Betroffene Dateien:**
- `wled_matrix_manager/backend/tests/` (neu)
  - `test_models.py` (Pydantic-Validierung)
  - `test_router_devices.py` (Device-Endpoints)
  - `test_scene_playback.py` (Scene-Playback-Logik)
  - `conftest.py` (Fixtures)

**Maßnahmen:**

#### I.3a: Test-Framework aufsetzen
1. `requirements-dev.txt`:
   ```
   pytest==7.4.3
   pytest-asyncio==0.23.2
   pytest-cov==4.1.0
   httpx==0.26.0  # FastAPI TestClient nutzt httpx
   ```

2. `pyproject.toml` erweitern:
   ```toml
   [tool.pytest.ini_options]
   asyncio_mode = "auto"
   testpaths = ["tests"]
   addopts = "--cov=app --cov-report=html --cov-report=term"
   ```

3. Verzeichnis erstellen:
   ```bash
   mkdir -p wled_matrix_manager/backend/tests
   touch wled_matrix_manager/backend/tests/__init__.py
   ```

#### I.3b: Test-Fixtures für Datenbank
Datei: `wled_matrix_manager/backend/tests/conftest.py`

```python
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base, get_session
from app.models import Device, Scene

@pytest.fixture
async def test_db():
    # In-memory SQLite für Tests
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(engine, expire_on_commit=False)
    
    async def override_get_session():
        session = SessionLocal()
        try:
            yield session
        finally:
            session.close()
    
    yield override_get_session
    Base.metadata.drop_all(engine)

@pytest.fixture
async def sample_device():
    return Device(
        name="Test Matrix",
        ip_address="192.168.1.100",
        matrix_width=16,
        matrix_height=16,
    )
```

#### I.3c: Erste kritische Tests
Datei: `wled_matrix_manager/backend/tests/test_models.py`

```python
import pytest
from pydantic import ValidationError
from app.models import DeviceCreate, SceneCreate

def test_device_create_valid():
    device = DeviceCreate(name="Test", ip_address="192.168.1.100")
    assert device.name == "Test"

def test_device_create_invalid_ip():
    with pytest.raises(ValidationError):
        DeviceCreate(name="Test", ip_address="not-an-ip")

def test_scene_create_valid():
    scene = SceneCreate(name="Sunrise", matrix_width=16, matrix_height=16)
    assert scene.matrix_width == 16
```

Datei: `wled_matrix_manager/backend/tests/test_router_devices.py`

```python
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_get_devices():
    response = client.get("/api/devices")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_create_device_valid():
    payload = {
        "name": "Test LED",
        "ip_address": "192.168.1.50"
    }
    response = client.post("/api/devices", json=payload)
    assert response.status_code in [200, 201]
    assert response.json()["name"] == "Test LED"
```

**Erwartetes Ergebnis:**
- ✅ Mindestens 20% Coverage
- ✅ Kritische Models getestet
- ✅ Kritische Router-Endpoints getestet
- ✅ Tests laufen in CI

**Aufwand:** ~3-4 Stunden (Framework, Fixtures, erste Tests)

**Abnahmekriterien:**
- [ ] `tests/` Verzeichnis vorhanden
- [ ] pytest in requirements-dev.txt
- [ ] Mindestens 10 Tests vorhanden
- [ ] `pytest --cov` zeigt ≥20% Coverage
- [ ] Alle Tests grün
- [ ] CI-Step für pytest vorhanden

---

### I.4: CI/CD-Gate-Erzwingung

**Begründung:** Ohne Branch Protection Rules können Entwickler-PRs ohne bestandene Prüfungen gemergt werden

**Betroffene Dateien:**
- GitHub Settings (Repo-Einstellungen)
- `.github/workflows/` (bereits teilweise)

**Maßnahmen:**

1. **GitHub Branch Protection aktivieren:**
   - Repo Settings → Branches → `main`
   - ✅ "Require pull request reviews" (1-2 Reviewer)
   - ✅ "Require status checks to pass before merging"
   - ✅ Folgende Status-Checks hinzufügen:
     - `lint` (Add-on Linting)
     - `build` (Docker Build)
     - `ruff-check` (Ruff Linting)
     - `pyright` (Type Check)
     - `pytest` (Tests)
   - ✅ "Require branches to be up to date before merging"

2. **AGENTS.md aktualisieren:**
   - Dokumentieren: Welche Checks müssen in CI grün sein
   - Dokumentieren: Wie man lokal alle Checks ausführt

**Erwartetes Ergebnis:**
- ✅ Kein direktes Push in `main`
- ✅ PR-Merge blockiert, wenn Checks fehlschlagen
- ✅ Entwickler müssen lokale Checks durchführen

**Aufwand:** ~15 Minuten (GitHub Settings)

**Abnahmekriterien:**
- [ ] Branch Protection für `main` aktiv
- [ ] ≥2 Status-Checks erforderlich
- [ ] PR-Merge blockiert bei Fehler
- [ ] AGENTS.md dokumentiert Gates

---

## Phase II: Testabdeckung erweitern (Hoch)

### II.1: Coverage auf 80% erhöhen

**Abhängigkeit:** Phase I.3 (Erste Tests vorhanden)

**Maßnahmen:**

1. Coverage-Gate in CI:
   ```yaml
   - name: Check coverage
     run: |
       pytest --cov=app --cov-report=term --cov-fail-under=80
   ```

2. Zusätzliche Test-Module erstellen:
   - `tests/test_models.py` (erweitern)
   - `tests/test_database.py` (DB-Operationen)
   - `tests/test_device_controller.py` (Device-Kommunikation – mocking)
   - `tests/test_ha_entity_sync.py` (HA-Integration – mocking)
   - `tests/test_image_converter.py` (Bild-Konvertierung)

3. Kritische Bereiche mit hoher Priority:
   - `app/models.py` → 95% (Pydantic-Validierung)
   - `app/router.py` → 85% (HTTP-Endpunkte)
   - `app/database.py` → 90% (DB-Layer)
   - `app/device_controller.py` → 70% (externe Dependencies)
   - `app/ha_entity_sync.py` → 60% (komplexe Logik, teilweise mockbar)

**Erwartetes Ergebnis:**
- ✅ Mindestens 80% Line-Coverage
- ✅ Kritische Pfade abgedeckt
- ✅ Coverage-Report in HTML verfügbar

**Aufwand:** ~6-8 Stunden (Tests implementieren)

---

### II.2: Integration-Tests für Datenbank

**Abhängigkeit:** Phase I.3

**Maßnahmen:**

1. `tests/test_database.py` erstellen:
   ```python
   @pytest.mark.asyncio
   async def test_create_device_persists():
       # Create Device, Commit, Reload, Verify
   
   @pytest.mark.asyncio
   async def test_scene_device_association():
       # Prüfen: M2M-Relationship funktioniert
   
   @pytest.mark.asyncio
   async def test_transaction_rollback():
       # Prüfen: Fehler führen zu Rollback
   ```

2. `tests/test_router_*.py` erweitern mit echten DB-Operationen:
   - Device erstellen, auslesen, aktualisieren, löschen
   - Scene-Device-Assoziation
   - Fehlerfälle (duplikat IP, nicht existent)

**Erwartetes Ergebnis:**
- ✅ Alle CRUD-Operationen getestet
- ✅ Datenkonsistenz sichergestellt
- ✅ ≥90% Coverage für Database-Layer

**Aufwand:** ~3-4 Stunden

---

### II.3: WebSocket-Tests

**Abhängigkeit:** Phase I.3

**Maßnahmen:**

1. `tests/test_websocket.py` erstellen:
   ```python
   @pytest.mark.asyncio
   async def test_websocket_connect():
       # Connect, Verify Connected, Disconnect
   
   @pytest.mark.asyncio
   async def test_websocket_broadcast():
       # Multiple Clients, Nachricht an alle
   ```

2. Live-Preview-Logik testen:
   - WebSocket-Verbindung
   - Nachricht-Broadcast bei Playback-Start
   - Client-Disconnect-Handling

**Erwartetes Ergebnis:**
- ✅ WebSocket-Handler testen
- ✅ Client-Broadcasting funktioniert

**Aufwand:** ~2-3 Stunden

---

## Phase III: Mutation Testing (Mittel)

### III.1: mutmut einführen

**Abhängigkeit:** Phase I + Phase II (Tests müssen existieren)

**Maßnahmen:**

1. `requirements-dev.txt`:
   ```
   mutmut==2.4.5
   ```

2. `pyproject.toml`:
   ```toml
   [tool.mutmut]
   tests_dir = "tests"
   paths_to_mutate = "app"
   exclude_lines = [
       "pragma: no mutate",
       "logger.",
   ]
   ```

3. Lokale Ausführung:
   ```bash
   cd wled_matrix_manager/backend
   venv/bin/python -m mutmut run
   venv/bin/python -m mutmut results
   ```

**Erwartetes Ergebnis:**
- ✅ mutmut läuft lokal
- ✅ Mutation-Report erzeugt
- ✅ Überlebende Mutanten identifiziert

**Aufwand:** ~1 Stunde (Installation + erste Ausführung)

---

### III.2: Mutation Score auf >80% erhöhen

**Abhängigkeit:** III.1

**Maßnahmen:**

1. Überlebende Mutanten analysieren:
   ```bash
   mutmut results | grep "SURVIVED"
   ```

2. Für jeden überlebenden Mutanten:
   - Ist es ein echter Testdefekt? → Test hinzufügen
   - Ist es ein äquivalenter Mutant? → Dokumentieren (pragma: no mutate)
   - Ist es Logging/nicht-funktional? → Ausschließen

3. Tests iterativ verbessern, bis Score > 80%

**Erwartetes Ergebnis:**
- ✅ Mutation Score > 80%
- ✅ Überlebende Mutanten dokumentiert

**Aufwand:** ~4-6 Stunden (Analyse + Test-Verbesserungen)

---

### III.3: CI-Integration Mutation Testing

**Maßnahmen:**

1. GitHub Actions (separater Job, läuft optional):
   ```yaml
   mutation-test:
     runs-on: ubuntu-latest
     if: github.event_name == 'pull_request'
     steps:
       - run: |
           cd wled_matrix_manager/backend
           python -m mutmut run --tests-dir tests --paths-to-mutate app
   ```

2. Comment in PR hinzufügen mit Mutation Score (optional)

**Aufwand:** ~30 Minuten

---

## Phase IV: Wartbarkeit (Optional)

### IV.1: Alembic-Migrationen einführen

**Begründung:** Zukünftige Schema-Änderungen erfordern Versionierung

**Maßnahmen:**

1. Installation:
   ```bash
   cd wled_matrix_manager/backend
   venv/bin/pip install alembic
   venv/bin/alembic init migrations
   ```

2. `alembic.ini` konfigurieren
3. Existierende Schema als "Basis-Migration" erzeugen

**Aufwand:** ~2-3 Stunden

---

### IV.2: Bandit für Security-Scanning

**Maßnahmen:**

1. `requirements-dev.txt`:
   ```
   bandit==1.7.6
   ```

2. `.bandit` oder `pyproject.toml`:
   ```toml
   [tool.bandit]
   exclude_dirs = ["tests", "venv"]
   skips = ["B008"]  # FastAPI Depends
   ```

3. CI-Step:
   ```bash
   bandit -r app
   ```

**Aufwand:** ~1 Stunde

---

## Zusammenfassung: Implementierungs-Timeline

| Phase | Komponente | Aufwand | Abhängigkeiten | Start |
|-------|-----------|--------|-----------------|-------|
| I.1 | Ruff-CI | 15 min | — | Sofort |
| I.2 | Pyright | 2-3h | — | Nach I.1 |
| I.3 | Unit-Tests | 3-4h | I.2 | Parallel I.2 |
| I.4 | CI-Gates | 15 min | I.1, I.2, I.3 | Nach Phase I |
| II.1 | Coverage 80% | 6-8h | I.3 | Nach Phase I |
| II.2 | DB-Tests | 3-4h | II.1 | Nach II.1 |
| II.3 | WS-Tests | 2-3h | II.1 | Nach II.1 |
| III.1 | mutmut Setup | 1h | II (Tests) | Nach II |
| III.2 | Mutation Score | 4-6h | III.1 | Nach III.1 |
| III.3 | Mutation-CI | 30 min | III.2 | Nach III.2 |
| IV.1 | Alembic | 2-3h | I | Optional |
| IV.2 | Bandit | 1h | I | Optional |

**Gesamtaufwand (Phasen I-III):** ~25-35 Stunden  
**Realistischer Timeline:** 2-3 Wochen (Teilzeitarbeit)

---

## Wichtige Notes

### A: Home Assistant Spezifika berücksichtigen

Alle Tests müssen auf Alpine Linux / Python 3.12 laufen. Lokale Entwicklung im `ha-development` Docker ist **zwingend erforderlich**.

Besonders kritisch:
- SQLite in-memory für Tests
- Mocking von `aiohttp.ClientSession` für HA-Integration
- WebSocket-Tests ohne echte HA-Instance

### B: Deployment-Sicherheit nicht kompromittieren

Die Dockerfile-Build darf nicht fehlschlagen, wenn:
- Dependencies nicht auf Alpine verfügbar sind
- Build-Zeit länger wird

### C: Breaking Changes dokumentieren

Jede Quality-Verbesserung, die Entwickler-Workflow ändert, muss in AGENTS.md dokumentiert werden.

---

**Status:** Maßnahmenplan abgeschlossen  
**Nächster Schritt:** Phase D – Implementierung nach dieser Genehmigung
