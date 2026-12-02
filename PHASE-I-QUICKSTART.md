# Quick Start: Phase I – Basis-Quality-Gates

**Ziel:** In 1-2 Tagen ein funktionsfähiges Quality-Gate für das Backend etablieren.

Dieser Leitfaden ist ein **detailliertes Schritt-für-Schritt-Rezept** für Phase I aus `QUALITY-PLAN.md`.

---

## Schritt 1: Ruff-Konfiguration korrigieren (5 min)

**Datei:** `wled_matrix_manager/backend/pyproject.toml`

Änderung:
```toml
[tool.ruff]
target-version = "py312"  # ← Von py311 zu py312
line-length = 100
```

**Grund:** Das Add-on läuft auf Python 3.12 (Alpine base 3.23)

**Verifikation:**
```bash
cd wled_matrix_manager/backend
venv/bin/python -m ruff check . --diff
# Sollte ohne Fehler durchlaufen oder nur Minor Linting zeigen
```

---

## Schritt 2: GitHub Actions erweitern (10 min)

**Datei:** `.github/workflows/lint.yaml`

Füge nach dem bestehenden Home Assistant Linter-Job einen neuen Python-Linting-Job hinzu:

```yaml
  python-lint:
    name: Python Lint Backend
    runs-on: ubuntu-latest
    steps:
      - name: ⤵️ Check out code from GitHub
        uses: actions/checkout@v7

      - name: 🐍 Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: 📦 Install Ruff
        run: |
          python -m pip install --upgrade pip
          pip install ruff

      - name: 🚀 Run Ruff Check
        run: |
          cd wled_matrix_manager/backend
          ruff check . --diff

      - name: 🎨 Run Ruff Format Check
        run: |
          cd wled_matrix_manager/backend
          ruff format --check .
```

**Test lokal vor dem Commit:**
```bash
cd wled_matrix_manager/backend
ruff check . --diff
ruff format --check .
```

---

## Schritt 3: Pyright Typcheck (1-2h)

### 3a: Abhängigkeiten installieren

**Datei:** `wled_matrix_manager/backend/requirements-dev.txt`

```
ruff>=0.8.0
pyright==1.1.359
pytest==7.4.3
pytest-asyncio==0.23.2
pytest-cov==4.1.0
httpx==0.26.0
```

Installation:
```bash
cd wled_matrix_manager/backend
venv/bin/pip install -r requirements-dev.txt
```

### 3b: Pyright konfigurieren

**Datei:** `wled_matrix_manager/backend/pyproject.toml`

Füge am Ende hinzu:

```toml
[tool.pyright]
include = ["app", "main.py"]
pythonVersion = "3.12"
typeCheckingMode = "strict"
reportUnknownMemberType = true
reportUnknownArgumentType = true
reportUnknownVariableType = true
reportUnusedVariable = true
reportPrivateUsage = "warning"
```

### 3c: Lokale Ausführung und Fehlererfassung

```bash
cd wled_matrix_manager/backend
venv/bin/python -m pyright --outputjson > /tmp/pyright-errors.json
# Oder für lesbare Ausgabe:
venv/bin/python -m pyright
```

**Dies wird VIELE Fehler anzeigen** – das ist normal. Ziel ist **nicht**, alles sofort zu fixen, sondern die Fehler zu dokumentieren.

#### Typische Fehler:
1. **Pydantic-Modelle:** `Union[int, None]` statt `int | None`
2. **Response-Modelle:** Fehlende Rückgabetypen
3. **WebSocket:** `msg: str` sollte typisierter sein
4. **Database:** `Optional[Device]` nicht behandelt

#### Für Phase I: Nur kritische Fehler beheben

```python
# app/router.py – Beispiel einer Korrektur
# VORHER:
@router.get("/devices/{device_id}", response_model=DeviceResponse)
async def get_device(device_id: int, db: AsyncSession = Depends(get_session)):
    device = await db.get(Device, device_id)
    if not device:
        raise HTTPException(404, "Device not found")
    return DeviceResponse.model_validate(device)

# NACHHER:
from typing import Optional

@router.get("/devices/{device_id}", response_model=DeviceResponse)
async def get_device(
    device_id: int, 
    db: AsyncSession = Depends(get_session)
) -> DeviceResponse:
    device: Optional[Device] = await db.get(Device, device_id)
    if device is None:
        raise HTTPException(404, "Device not found")
    return DeviceResponse.model_validate(device)
```

### 3d: Nicht behebbare Fehler mit Kommentar versehen

Wenn ein Fehler nicht zu beheben ist (z.B. dynamische Pydantic-Validierung):

```python
# app/models.py
data: dict[str, Any] = json.loads(msg)  # type: ignore[var-annotated]
# Grund: JSON-Parser gibt dict[str, Any] zurück, Pyright erkennt es nicht
```

**Ziel für Phase I:**
- ≤ 20 legitime `# type: ignore` Kommentare
- Alle haben einen erklärenden Kommentar

### 3e: CI-Integration

**Datei:** `.github/workflows/lint.yaml`

Füge nach dem Ruff-Schritt hinzu:

```yaml
  python-typecheck:
    name: Python Type Check (Pyright)
    runs-on: ubuntu-latest
    steps:
      - name: ⤵️ Check out code from GitHub
        uses: actions/checkout@v7

      - name: 🐍 Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: 📦 Install dependencies
        run: |
          cd wled_matrix_manager/backend
          python -m pip install --upgrade pip
          pip install -r requirements-dev.txt

      - name: 🚀 Run Pyright
        run: |
          cd wled_matrix_manager/backend
          python -m pyright
```

---

## Schritt 4: Erste Unit-Tests (1-2h)

### 4a: Test-Struktur erstellen

```bash
cd wled_matrix_manager/backend
mkdir -p tests
touch tests/__init__.py
```

### 4b: pytest konfigurieren

**Datei:** `wled_matrix_manager/backend/pyproject.toml`

Füge hinzu:

```toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
addopts = "--cov=app --cov-report=term --cov-report=html:htmlcov"
```

### 4c: Test-Fixtures

**Datei:** `wled_matrix_manager/backend/tests/conftest.py`

```python
"""Shared pytest fixtures for backend tests."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_session
from app.main import app


@pytest.fixture(scope="function")
async def test_db():
    """Create an in-memory SQLite database for testing."""
    # In-memory SQLite: sehr schnell, isoliert pro Test
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async def override_get_session():
        async with async_session() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session

    yield async_session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()
```

### 4d: Erste Tests

**Datei:** `wled_matrix_manager/backend/tests/test_models.py`

```python
"""Tests for Pydantic models."""

import pytest
from pydantic import ValidationError

from app.models import DeviceCreate, SceneCreate


class TestDeviceCreate:
    """Test Device creation model."""

    def test_device_create_valid(self):
        """Test creating a valid device."""
        device = DeviceCreate(
            name="Test LED Matrix",
            ip_address="192.168.1.100"
        )
        assert device.name == "Test LED Matrix"
        assert device.ip_address == "192.168.1.100"

    def test_device_create_missing_name(self):
        """Test that name is required."""
        with pytest.raises(ValidationError):
            DeviceCreate(ip_address="192.168.1.100")

    def test_device_create_invalid_ip(self):
        """Test that IP address must be valid."""
        with pytest.raises(ValidationError):
            DeviceCreate(
                name="Bad IP",
                ip_address="not-an-ip-address"
            )


class TestSceneCreate:
    """Test Scene creation model."""

    def test_scene_create_valid(self):
        """Test creating a valid scene."""
        scene = SceneCreate(
            name="Sunrise",
            matrix_width=16,
            matrix_height=16
        )
        assert scene.name == "Sunrise"
        assert scene.matrix_width == 16
```

**Datei:** `wled_matrix_manager/backend/tests/test_router_devices.py`

```python
"""Tests for device API endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


class TestDeviceEndpoints:
    """Test device CRUD endpoints."""

    def test_get_devices_empty(self):
        """Test listing devices when empty."""
        response = client.get("/api/devices")
        assert response.status_code == 200
        assert response.json() == []

    def test_get_devices_list(self):
        """Test listing multiple devices."""
        # First create a device
        payload = {
            "name": "Test LED",
            "ip_address": "192.168.1.50"
        }
        create_response = client.post("/api/devices", json=payload)
        assert create_response.status_code in [200, 201]

        # Then list devices
        response = client.get("/api/devices")
        assert response.status_code == 200
        devices = response.json()
        assert len(devices) == 1
        assert devices[0]["name"] == "Test LED"

    def test_create_device_valid(self):
        """Test creating a valid device."""
        payload = {
            "name": "My LED Matrix",
            "ip_address": "192.168.1.75"
        }
        response = client.post("/api/devices", json=payload)
        assert response.status_code in [200, 201]
        data = response.json()
        assert data["name"] == "My LED Matrix"
        assert data["ip_address"] == "192.168.1.75"

    def test_create_device_invalid_ip(self):
        """Test that invalid IP is rejected."""
        payload = {
            "name": "Bad Device",
            "ip_address": "not-valid"
        }
        response = client.post("/api/devices", json=payload)
        assert response.status_code == 422  # Unprocessable Entity
```

### 4e: Tests lokal ausführen

```bash
cd wled_matrix_manager/backend
venv/bin/python -m pytest tests/ -v
venv/bin/python -m pytest tests/ --cov=app --cov-report=term
```

Expected Output:
```
tests/test_models.py::TestDeviceCreate::test_device_create_valid PASSED
tests/test_models.py::TestDeviceCreate::test_device_create_missing_name PASSED
tests/test_router_devices.py::TestDeviceEndpoints::test_get_devices_empty PASSED
...
---------- coverage: ... -----------
app/models.py                20%
app/router.py                15%
...
```

### 4f: CI-Integration

**Datei:** `.github/workflows/lint.yaml` oder `builder.yaml`

```yaml
  python-tests:
    name: Python Unit Tests
    runs-on: ubuntu-latest
    steps:
      - name: ⤵️ Check out code from GitHub
        uses: actions/checkout@v7

      - name: 🐍 Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: 📦 Install dependencies
        run: |
          cd wled_matrix_manager/backend
          python -m pip install --upgrade pip
          pip install -r requirements-dev.txt

      - name: 🧪 Run pytest
        run: |
          cd wled_matrix_manager/backend
          python -m pytest tests/ -v --cov=app
```

---

## Schritt 5: GitHub Branch Protection (10 min)

**Ort:** GitHub Repo Settings → Branches

1. Klicke auf "Edit" für `main` Branch
2. Aktiviere "Require pull request reviews before merging" (1 Reviewer)
3. Aktiviere "Require status checks to pass before merging"
4. Wähle folgende Status Checks:
   - `lint` (Home Assistant Linter)
   - `build` (Docker Build) – falls es den gibt
   - `Python Lint Backend` (Ruff – unser neuer Job)
   - `Python Type Check (Pyright)` (Pyright – unser neuer Job)
   - `Python Unit Tests` (pytest – unser neuer Job)
5. Aktiviere "Require branches to be up to date before merging"
6. Speichern

**Ergebnis:** Keine PR kann ohne bestandene Checks gemergt werden.

---

## Schritt 6: AGENTS.md aktualisieren (15 min)

**Datei:** `AGENTS.md`

Füge unter "Before opening a pull request" hinzu:

```markdown
## Before opening a pull request

1. **Backend Python**:
   ```bash
   cd wled_matrix_manager/backend
   venv/bin/python -m ruff format .              # Format
   venv/bin/python -m ruff check . --diff        # Lint
   venv/bin/python -m pyright                    # Type check
   venv/bin/python -m pytest tests/ -v           # Tests
   ```

2. **Frontend**:
   ```bash
   cd wled_matrix_manager/frontend
   npm run build                # Type check + Build
   npm run lint                 # Biome linting
   ```

3. **Build Add-on** (optional, aber empfohlen):
   ```bash
   bash scripts/ha-stack.sh apps rebuild local_wled_matrix_manager
   bash scripts/ha-stack.sh logs local_wled_matrix_manager
   ```

**CI wird automatisch laufen. Folgende Status Checks müssen grün sein:**
- `Python Lint Backend` (Ruff)
- `Python Type Check` (Pyright)
- `Python Unit Tests` (pytest)
- `lint` (Home Assistant Linter)
```

---

## Verifikations-Checkliste

Nach Abschluss aller Schritte:

- [ ] `target-version = "py312"` in pyproject.toml
- [ ] `ruff check .` läuft lokal ohne Fehler
- [ ] `ruff format --check .` läuft lokal ohne Fehler
- [ ] `pyright` läuft lokal mit ≤20 legitimen `# type: ignore`
- [ ] `pytest tests/ -v` läuft lokal, ≥10 Tests grün
- [ ] `.github/workflows/lint.yaml` hat 3 neue Jobs (Ruff, Pyright, pytest)
- [ ] GitHub Branch Protection hat 3 neue Status Checks
- [ ] AGENTS.md hat aktualisierte "Before PR" Sektion
- [ ] Erste PR mit allem durchlaufen (zuerst die Commits selbst)

---

## Häufige Probleme

### Problem: `pyright: command not found`
**Lösung:**
```bash
cd wled_matrix_manager/backend
venv/bin/python -m pyright  # Verwende Python-Modul, nicht direkt
```

### Problem: `pytest` findet keine Tests
**Lösung:**
```bash
# Stelle sicher, dass tests/__init__.py existiert
touch wled_matrix_manager/backend/tests/__init__.py

# Starte pytest mit -v (verbose)
venv/bin/python -m pytest tests/ -v
```

### Problem: Pyright zeigt zu viele Fehler
**Das ist OK für Phase I!** Ziel ist nicht, alles zu fixen, sondern:
1. Kritische Fehler beheben
2. Andere dokumentieren mit `# type: ignore`

### Problem: CI-Jobs schlagen fehl
**Typischer Grund:** Python-Dependencies nicht installiert in CI

**Lösung:** Stelle sicher, dass `.github/workflows/lint.yaml` auf allen Jobs `pip install -r requirements-dev.txt` hat.

---

## Nächste Schritte nach Phase I

Nach Phase I sollte auf dem `main`-Branch gelten:

1. ✅ Alle Commits müssen durch **Ruff Check** gehen
2. ✅ Alle Commits müssen durch **Pyright Type Check** gehen  
3. ✅ Alle Commits müssen durch **pytest** gehen
4. ✅ Keine PR kann ohne **2 Status Checks** gemergt werden

**Dann:** Starten Sie mit Phase II (Coverage auf 80% erhöhen) – siehe `QUALITY-PLAN.md`

---

**Version:** 1.0  
**Geschätzte Bearbeitungszeit:** 3-4 Stunden  
**Schwierigkeitsgrad:** Mittel  
**Ergebnis:** Funktionierendes Quality-Gate für Phase I ✅
