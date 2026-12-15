# Experience 404 — 3.1.0-alpha.2

Development candidate. The published package remains 3.0 RC7. This change keeps the 19 existing modules and introduces a guided entry route, not a second engine or a web IDE.

## First project
1. Open the desktop studio, Inicio → Nuevo videojuego.
2. Select a new folder name (ASCII letters, digits, spaces, dash or underscore), an existing parent directory and one of three Godot templates. Choose genre, target playtime and platforms as planning goals.
3. Create project: the framework, presets, experience-plan.json and START-HERE.md are written in a new directory. No existing directory is overwritten. No engine execution or GitHub publication.
4. The Godot Command Center opens. The next folder dialog suggests the created project. Choose Abrir editor Godot, locate Godot 4.6 stable and explicitly authorize trusted code. Run and play; use Probar HORROR LAB or Probar framework Godot depending on the template.
5. Check matching export templates, export to a new directory outside the source, verify the build. See 404 Academy in the desktop header.

The starter scenes are minimal; HORROR LAB is a short greybox. Genre and target duration do not generate campaign content. Steam Deck is a Linux target goal, not a verified compatibility claim. A new Godot folder is standalone, not auto-registered in the portfolio of Git repositories. The existing factory, AI creator, publisher and other modules are retained; rule-based templates are not a bundled LLM. No local HTTP service, automatic publication, web IDE or native release gate is added.

## CLI
    python studio.py experience plan . "Demo" --profile horror
    python studio.py experience create . "Demo" --profile horror --platform windows --platform web
    python studio.py experience academy --query exportacion

Use a new name for each creation. The plan is read-only. Failed configuration preserves the newly generated project and reports the failure; do not overwrite or delete it automatically.

## Academy
Eight lessons, shared structured source docs/academy.json and static HTML docs/academy.html. Search works offline in desktop; web search requires JavaScript, content remains available without it. Published RC7 users can follow manual Godot routes; Experience CLI and wizard require the 3.1 candidate. The Academy is a presentation/documentation page, not an engine. No new screenshots claimed. The installed guide includes the source data, the web page and styling.

## Validation
Unit tests: three actual templates, presets, plan, invalid input, no overwrite, failure preservation, course search and HTML consistency. Tk smoke: actual create button, duplicate rejection and course filter; existing desktop smoke verifies home route. Chromium: desktop/mobile navigation, search, category, reset, command and link. Installer candidate workflow retains upgrade verification and source artifacts. Physical Windows/Linux/controller, accessibility, license and independent acceptance remain pending. No GOLD.

## Alpha 1 corrective validation
Initial Quality and installed candidate tests failed because the Academy manual allowlist rejected OMEGA-2.1-QA.md. Permit dotted version segments without permitting separators, leading dots or empty segments; regression test covers the actual manual and traversal cases. Re-run all gates before acceptance.

## Alpha 1: regresión AutoUpdate
Quality de 95d0391 registró 703/718 y 15 errores por plataforma. El actualizador solo reconocía RC/estable. Se añade orden alfa < beta < RC < estable y selección conservadora de canal. Se conservan validaciones de URL, SHA, PE, consentimiento y fixtures. Pendiente revalidación CI completa.
