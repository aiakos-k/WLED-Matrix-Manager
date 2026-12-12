<!-- https://contributors.home-assistant.io/apps/reference/#keeping-a-changelog -->
## 0.11.1

**Quality Gates: Phase I - CI Infrastructure Fix**

- Fix GitHub Actions CI pipeline: include production dependencies in `requirements-dev.txt`
  - Resolves `ModuleNotFoundError: No module named 'fastapi'` preventing test execution in CI
  - Dev environment now properly installs all backend dependencies via `-r requirements.txt`
  - Ensures pytest and pyright have access to all necessary modules (FastAPI, aiohttp, SQLAlchemy, etc.)
- Upgrade Ruff linter from `>=0.8.0` to `>=0.17.6`
  - Align with latest linting standards
  - Benefit from performance improvements and new lint rules
- Maintain stable test suite: 377/377 tests passing (100% pass rate)
- CI status checks now fully functional for backend validation

## 0.11.0

**Quality Gates: Phase I - Infrastructure Stabilization**

- Stabilize backend test suite to 100% pass rate (377/377 tests passing)
  - Fix mock initialization in `test_ha_entity_sync.py` (23 tests)
  - Fix database fixture dependency in `test_router_endpoints.py` (25 tests)
  - Align endpoint test assertions with actual API behavior (3 tests)
- Increase test coverage to 69% (up from 25%)
  - 100% coverage: `binary_format.py`, `models.py`
  - 94% coverage: `device_controller.py`
  - 91% coverage: `image_converter.py`
  - 76% coverage: `ha_client.py`
- Fix code formatting and linting violations (Ruff)
- Establish stable baseline for Phase II (Coverage Expansion)

## 0.10.2

- Fix the broken user interface after an add-on update: `index.html` is now
  served with `no-cache, no-store, must-revalidate`. The browser cached the
  HTML of the previous release heuristically and requested the asset files of
  the old release, which no longer exist (`404 Not Found` for
  `/assets/index-<hash>.js`).
- Serve the hashed asset files with `public, max-age=31536000, immutable`
- Serve `index.html` for unknown paths without a file extension, so that
  client-side routes (e.g. `/scenes/42/edit`) survive a page reload
- Publish the CI images into a single GHCR package
  (`ghcr.io/aiakos-k/addon-wled-matrix-manager`): the per-architecture images
  as `<version>-<arch>`, the multi-architecture manifest as `<version>` and
  `latest`

## 0.10.1

- Bump @ant-design/icons from 6.2.2 to 6.3.4
- Bump typescript from 6.0.3 to 7.0.2 and remove the removed `baseUrl` option
  from `tsconfig.json` (use `paths` with relative entries instead)
- Bump @vitejs/plugin-react from 6.0.1 to 6.3.0
- Bump react and @types/react from 19.2.5 to 19.3.1
- Bump fastapi from 0.136.1 to 0.165.0
- Bump pydantic from 2.13.3 to 2.14.4
- Bump numpy from 1.26.2 to 2.5.5
- Bump pyyaml from 6.0.1 to 6.0.4
- Bump python-json-logger from 4.1.0 to 4.2.0
- Modernize the Python type hints (`dict`/`list` instead of `typing.Dict`,
  `X | None` instead of `Optional[X]`) and fix all Ruff findings
- Remove unused imports and dead code in the frontend (Biome clean)

## 0.10.0

- Remove the `image:` field from `config.yaml`, so the Supervisor builds the
  add-on locally from the Dockerfile (local code changes are used directly)
- Replace the deprecated `build.yaml` with `ARG BUILD_FROM` in the Dockerfile
- Rename the deprecated `map: addon_config` to `map: app_config`
- Migrate the service definitions from the legacy `/etc/services.d` layout to
  S6 overlay v3 (`/etc/s6-overlay/s6-rc.d`) with a user bundle
- Use `TARGETARCH` instead of `BUILD_ARCH` for the tempio download
- Add the `io.hass.*` image labels
- Migrate the Biome configuration to schema 2.x and fix the reported findings
- Stop tracking `node_modules/`

## 0.9.6

- Remove legacy switch.wled_scene_* entities on startup

## 0.9.5

- Fix TypeScript 6.0 build error (baseUrl ignoreDeprecations)

## 0.9.4

- HA Entity Sync without number in entity ID
- HA Entity Sync: exclusive playback on turn_on (stops other scenes)
- Bump tj-actions/changed-files from 46 to 47
- Bump actions/checkout from 4 to 6
- Bump github/codeql-action from 3 to 4
- Bump fastapi from 0.104.1 to 0.136.0
- Bump aiosqlite from 0.19.0 to 0.22.1
- Bump pydantic-settings from 2.13.1 to 2.14.0
- Bump python-json-logger from 2.0.7 to 4.1.0
- Bump vite from 8.0.8 to 8.0.9
- Bump antd from 5.29.3 to 6.3.6
- Bump @biomejs/biome from 1.9.4 to 2.4.12
- Bump uvicorn from 0.24.0 to 0.44.0
- Bump typescript from 5.9.3 to 6.0.3


## 0.9.3

- HA Enity Sync without number

## 0.9.2

- Bump @vitejs/plugin-react from 4.7.0 to 6.0.1
- Bump @ant-design/icons from 5.6.1 to 6.1.1
- Bump react-router-dom from 6.30.3 to 7.14.1

## 0.9.1

- Bump pillow from 10.1.0 to 12.2.0
- Bump python-multipart from 0.0.6 to 0.0.26
- Bump pydantic from 2.5.0 to 2.12.5
- Bump react and @types/react
- Bump react-dom and @types/react-dom
- Bump python-dotenv from 1.0.0 to 1.2.2
- Bump pydantic-settings from 2.1.0 to 2.13.1
- Bump eslint from 8.57.1 to 10.2.0
- Bump @typescript-eslint/eslint-plugin from 6.21.0 to 8.58.1
- Bump vite from 5.4.21 to 8.0.8

## 0.9.0

- WLED Matrix Manager: Pixel-Art Scene Editor & Playback
- WLED device management with Auto-Discovery from Home Assistant
- UDP DNRGB + JSON API communication with WLED devices
- Frame-based animations with configurable loop mode
- Home Assistant integration: Scenes as Switch entities
- Scene import/export in .ledm binary format
- Image upload and conversion to pixel data
- Solid-black pre-entry to prevent flash on UDP start
- License changed to EUPL-1.2

## 0.8.0

- Initial architecture: FastAPI + React + Ingress


