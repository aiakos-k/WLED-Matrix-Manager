# 📋 Quality-Engineering für WLED Matrix Manager – Dokumentationsübersicht

**Projektstatus:** Home Assistant Add-on mit Quality-Gate-Modernisierung  
**Zielzustand:** Vollständiges, reproduzierbares Quality-Engineering nach HA-Standards  
**Timeline:** Phasen I-III über 2-3 Wochen

---

## 📚 Dokumentation (Diese Dateien)

### 1. **QUALITY-AUDIT.md** (~430 Zeilen)
   **Zielgruppe:** Führungskraft, Architekt, Reviewer  
   **Inhalt:**
   - ✅ Vollständige Bestandsaufnahme des aktuellen Zustands
   - ✅ Analyse aller Qualitätsebenen (Ruff, Typecheck, Tests, CI/CD)
   - ✅ Gap-Analyse: Was existiert, was fehlt
   - ✅ Best-Practice-Bewertung der Architektur
   - ⚠️ **Kritische Erkenntnisse:** 0 Unit-Tests, kein Typecheck, Ruff nicht in CI

   **Wie lesen:** Linear durchgehen, verstehen Sie den aktuellen Zustand

---

### 2. **QUALITY-PLAN.md** (~590 Zeilen)
   **Zielgruppe:** Entwickler, die implementieren  
   **Inhalt:**
   - ✅ 4 Implementierungs-Phasen (I-IV)
   - ✅ Für jede Phase: Konkrete Dateiänderungen, Code-Beispiele, Aufwand
   - ✅ Abhängigkeitsmatrix zwischen Phasen
   - ✅ Abnahmekriterien für jede Phase

   **Wie lesen:** Nach Phase durchgehen, Phase I implementieren

---

### 3. **PHASE-I-QUICKSTART.md** (~750 Zeilen)
   **Zielgruppe:** Entwickler, die heute anfangen  
   **Inhalt:**
   - ✅ Schritt-für-Schritt-Rezept für Phase I
   - ✅ Alle Dateien mit exakten Code-Snippets
   - ✅ Lokale Verifikation nach jedem Schritt
   - ✅ Häufige Probleme + Lösungen
   - ✅ Checkliste zur Abnahme

   **Wie lesen:** Springen Sie zu "Schritt 1", arbeiten Sie reihum durch

---

## 🎯 Quick Navigation nach Rolle

### "Ich bin Architekt – Was ist der Plan?"
1. Lesen: `QUALITY-AUDIT.md` Sections 2-3 (Ist-Zustand, Gap-Analyse)
2. Lesen: `QUALITY-PLAN.md` Sections "Übersicht" + "Phase I"
3. → Ergebnis: 10-15 Minuten, verstehen Sie den Scope

### "Ich implementiere Phase I"
1. Lesen: `PHASE-I-QUICKSTART.md` komplett (20 Minuten)
2. Folgen Sie Schritt 1-6 reihum (3-4 Stunden Arbeit)
3. Prüfen Sie die Verifikations-Checkliste
4. → Ergebnis: Ruff + Pyright + pytest in CI

### "Ich überprüfe Phase I"
1. Lesen: `QUALITY-AUDIT.md` Section 3 (Kritische Fehler)
2. Lesen: `PHASE-I-QUICKSTART.md` "Verifikations-Checkliste"
3. Führen Sie lokal aus:
   ```bash
   cd wled_matrix_manager/backend
   ruff check . --diff
   pyright
   pytest tests/ -v
   ```
4. → Ergebnis: Bestätigung, dass alle Gates funktionieren

---

## 🔥 Kritische Erkenntnisse aus dem Audit

| Problem | Risiko | Lösung | Priorität |
|---------|--------|--------|-----------|
| **0 Unit-Tests** | Regressions, Production-Fehler | pytest + Fixtures | 🔴 Kritisch |
| **Kein Typecheck** | Type-Fehler erst zur Laufzeit | Pyright strict mode | 🔴 Kritisch |
| **Ruff nicht in CI** | Linting-Fehler werden übersehen | CI-Job hinzufügen | 🔴 Kritisch |
| **Keine Branch Protection** | Merge ohne Checks möglich | GitHub Settings | 🔴 Kritisch |
| **Keine DB-Migrationen** | Zukünftige Schema-Updates problematisch | Alembic (Phase IV) | 🟠 Hoch |
| **WebSocket ohne Tests** | Live-Preview-Fehler unerkannt | WS-Tests (Phase II) | 🟠 Hoch |

---

## 📊 Implementierungs-Fahrplan

```
Jetzt (Woche 1)
│
├─→ Phase I: Basis-Gates (1-2 Tage)
│   • Ruff in CI
│   • Pyright strict mode
│   • Erste Tests (20% Coverage)
│   • Branch Protection
│   👉 Dann: Jede PR muss Tests + Types + Lint bestehen
│
├─→ Phase II: Testabdeckung (3-4 Tage)
│   • Coverage auf 80%
│   • Integration-Tests
│   • WebSocket-Tests
│   👉 Dann: Echte Testqualität für kritische Pfade
│
└─→ Phase III: Mutation Testing (2-3 Tage)
    • mutmut einführen
    • Mutation Score > 80%
    • CI-Integration
    👉 Dann: Tests sind selbst getestet

📅 Gesamt: 2-3 Wochen, teils parallelisierbar
```

---

## 💡 Warum Phasen I-III sinnvoll sind

### Phase I: Basis-Gates
**Ohne diese:** Jeder Commit kann Fehler einführen, die erst in Production auffallen.  
**Mit Phase I:** Type-Fehler + Lint-Fehler + kritische Test-Fehler werden vor Merge erkannt.

### Phase II: Testabdeckung
**Ohne diese:** "Grüne Tests" können falsch sein; Bugs in untesteten Pads.  
**Mit Phase II:** Mindestens 80% des Codes wird von Tests ausgeführt.

### Phase III: Mutation Testing
**Ohne diese:** "Coverage 80%" bedeutet nicht "80% der Bugs erkannt".  
**Mit Phase III:** Tests sind selbst getestet – echte Test-Qualität.

---

## 🏠 Home Assistant Spezifika

Dieses Quality-Gate ist **speziell für HA Add-ons angepasst**:

1. ✅ **Alpine Linux** – Python-Abhängigkeiten müssen auf Alpine laufen
2. ✅ **SQLite in `/data/`** – Test-Fixtures verwenden in-memory SQLite
3. ✅ **WebSocket über Ingress-Proxy** – Path-Normalisierung beachten
4. ✅ **S6 overlay v3** – Container-spezifische Logging-Konfiguration
5. ✅ **Multi-Arch Build** – aarch64 + amd64 in einem GHCR-Package

**Wichtig:** Dieser Plan ist **nicht einfach aus einem Standalone-Projekt kopiert** – er berücksichtigt alle HA-Besonderheiten.

---

## ✅ Abnahmekriterien nach Phase III

Wenn Sie alle 3 Phasen abschließen:

```bash
# Lokale Entwicklung
cd wled_matrix_manager/backend
venv/bin/python -m ruff check .              # ✅ Keine Fehler
venv/bin/python -m ruff format --check .     # ✅ Gut formatiert
venv/bin/python -m pyright                   # ✅ Strikte Typen
venv/bin/python -m pytest tests/ -v --cov=app --cov-fail-under=80
  # ✅ Alle Tests grün
  # ✅ Coverage >= 80%
venv/bin/python -m mutmut run --tests-dir tests
  # ✅ Mutation Score > 80%

# GitHub Actions
# → Alle PRs werden automatisch geprüft
# → Merge blockiert bei Fehler
# → Jeder Commit ist getestet + typisiert + Coverage-validiert
```

---

## 📋 Häufig gestellte Fragen

### F: "Ist Phase I optional?"
**A:** Nein. Phase I (Ruff + Pyright + Tests) ist **kritisch**. Die anderen 2 Phasen sind sukzessiv.

### F: "Wie lange dauert Phase I?"
**A:** 3-4 Stunden konzentrierte Arbeit. Mit `PHASE-I-QUICKSTART.md` sollte es am selben Tag gehen.

### F: "Muss ich den ganzen Code refaktorieren?"
**A:** Nein. Phase I akzeptiert bis zu 20 legitime `# type: ignore` Kommentare. Incremental verbessern ist OK.

### F: "Werden die Tests zu komplex?"
**A:** Nein. Ziel ist "aussagekräftige Tests", nicht "max Coverage". Tests sollten lesbar und wartbar sein.

### F: "Verlangsamt Testing den Development Workflow?"
**A:** Ja, aber nur um ~5-10 Sekunden pro Local Commit. GitHub Actions dauert ~2-3 Minuten extra. Das ist akzeptabel für Production-Qualität.

### F: "Was ist, wenn ich einen Breaking Change brauche?"
**A:** Dokumentieren Sie es klar in der PR + CHANGELOG. Die Tests sollten trotzdem bestanden werden (oder Sie müssen Tests anpassen).

---

## 🚀 Los geht's

### Nächster Schritt: Phase I starten

```bash
# 1. Diese Datei(en) lesen
# → Lesen Sie PHASE-I-QUICKSTART.md komplett (20 min)

# 2. Schritt 1-2 implementieren
# → Ruff + GitHub Actions erweitern (15 min)

# 3. Schritt 3 implementieren
# → Pyright konfigurieren + lokale Typfehler beheben (1-2h)

# 4. Schritt 4 implementieren
# → Erste Tests schreiben (1-2h)

# 5. Schritt 5-6 implementieren
# → Branch Protection + AGENTS.md (20 min)

# 6. Lokale Verifikation
# → Alle Checks lokal grün? ✅

# 7. Commit + PR
# → Push, CI läuft, Merge wenn grün ✅
```

**Geschätzter Zeitaufwand:** 3-4 Stunden ⏱️

---

## 📞 Support & Referenzen

**Bei Fragen zu:**
- **Audit-Ergebnissen** → Siehe `QUALITY-AUDIT.md`
- **Maßnahmenplan-Details** → Siehe `QUALITY-PLAN.md`
- **Konkrete Implementierung** → Siehe `PHASE-I-QUICKSTART.md`

**Externe Ressourcen:**
- Ruff: https://docs.astral.sh/ruff/
- Pyright: https://microsoft.github.io/pyright/
- pytest: https://docs.pytest.org/
- FastAPI Testing: https://fastapi.tiangolo.com/advanced/async-tests/
- mutmut: https://mutmut.readthedocs.io/

---

## 📝 Versionshistorie

| Version | Datum | Änderung |
|---------|-------|----------|
| 1.0 | 2026-12-02 | Initial: Audit + Plan + Quickstart |

---

**Erstellt:** 2026-12-02  
**Agent:** Copilot Code Review  
**Status:** ✅ Dokumentation vollständig  
**Nächster Schritt:** Phase I Implementierung
