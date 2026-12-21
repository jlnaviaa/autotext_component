#!/usr/bin/env python3
"""
build_modular.py — Compilador Modular Tier 0 (0 tokens, 100% stdlib) para AutoText v13.

Lee componentes vivos (`templates/components/*.md`) y recetas de plantillas
(`templates/pages/*.md`), resuelve `use` + `overrides`, valida reglas clínicas A/B/C
y genera:
  - web/data/<ID>.json        (consumido por la plantilla universal web/viewer.html)
  - web/data/catalog.json     (índice de plantillas modulares)
  - Opcional (--sync-legacy): inyecta variables y texto en <ID>.html y web/<ID>.html
    para mantener compatibilidad offline (file://) con el motor v12.
"""

from __future__ import annotations

import argparse
import copy
import html as html_lib
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

from fhir_mapper import (
    CATALOG_FHIR_SPECS,
    extract_icd10_codes,
    infer_variable_fhir_descriptor,
)

ROOT_DIR = Path(__file__).resolve().parent
COMPONENTS_DIR = ROOT_DIR / "templates" / "components"
PAGES_DIR = ROOT_DIR / "templates" / "pages"
CATALOGS_V14_DIR = ROOT_DIR / "templates" / "catalogs"
WEB_DATA_DIR = ROOT_DIR / "web" / "data"

PERSONAL_DATA_RE = re.compile(
    r"(^|[\s_\-])(nombres?|apellidos?|paciente|documento|c[eé]dula|identificaci[oó]n|"
    r"fecha_actual|fecha_consulta|tel[eé]fono|celular|correo|direcci[oó]n|historia|\bhc\b)($|[\s_\-])",
    re.IGNORECASE,
)
VAR_TOKEN_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")


def parse_md_document(path: Path) -> tuple[dict[str, Any], str]:
    """Parsea un archivo .md con frontmatter YAML compacto (sin dependencias externas)."""
    raw = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    if not raw.startswith("---\n"):
        raise ValueError(f"{path.name}: falta bloque frontmatter '---' al inicio.")

    parts = raw.split("\n---\n", 1)
    if len(parts) != 2:
        if raw.endswith("\n---"):
            fm_text = raw[4:-4]
            body = ""
        else:
            raise ValueError(f"{path.name}: bloque frontmatter sin cierre '---'.")
    else:
        fm_text = parts[0][4:]
        body = parts[1].strip()

    meta: dict[str, Any] = {}
    current_list_key: str | None = None

    for lineno, line in enumerate(fm_text.splitlines(), start=2):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        if stripped.startswith("- "):
            if current_list_key is None:
                raise ValueError(f"{path.name}:{lineno}: elemento de lista sin clave padre.")
            item_raw = stripped[2:].strip()
            if item_raw.startswith("{") or item_raw.startswith("[") or item_raw.startswith('"'):
                try:
                    item = json.loads(item_raw)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"{path.name}:{lineno}: JSON inválido en lista: {exc}") from exc
            else:
                item = item_raw
            meta[current_list_key].append(item)
            continue

        if ":" in stripped:
            key, val = stripped.split(":", 1)
            key = key.strip()
            val = val.strip()
            if val == "":
                meta[key] = []
                current_list_key = key
            elif val == "[]":
                meta[key] = []
                current_list_key = None
            elif val.startswith("{") or val.startswith("[") or val.startswith('"'):
                meta[key] = json.loads(val)
                current_list_key = None
            else:
                meta[key] = val
                current_list_key = None
        else:
            raise ValueError(f"{path.name}:{lineno}: línea no reconocida en frontmatter: {line}")

    return meta, body


def load_components() -> dict[str, dict[str, Any]]:
    """Carga todos los componentes vivos desde templates/components/*.md."""
    components: dict[str, dict[str, Any]] = {}
    if not COMPONENTS_DIR.exists():
        return components

    for md_file in sorted(COMPONENTS_DIR.glob("*.md")):
        meta, body = parse_md_document(md_file)
        comp_id = str(meta.get("id") or md_file.stem).strip()
        components[comp_id] = {
            "id": comp_id,
            "title": str(meta.get("title") or comp_id),
            "vars": meta.get("vars") or [],
            "body": body,
            "source": str(md_file.relative_to(ROOT_DIR)).replace("\\", "/"),
        }
    return components


def compile_page(page_path: Path, components: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Ensambla una plantilla resolviendo componentes vivos + overrides."""
    meta, extra_body = parse_md_document(page_path)
    page_id = str(meta.get("id") or page_path.stem).strip()
    title = str(meta.get("title") or page_id)
    category = str(meta.get("category") or "A").upper()
    sections = meta.get("sections") or []

    assembled_vars: list[dict[str, Any]] = []
    seen_var_ids: set[str] = set()
    assembled_blocks: list[str] = []
    components_used: list[str] = []
    structured_sections: list[dict[str, Any]] = []

    for sec in sections:
        if isinstance(sec, str):
            sec = {"use": sec}
        comp_id = sec.get("use")
        if not comp_id:
            if "text" in sec:
                inline_text = str(sec["text"]).strip()
                assembled_blocks.append(inline_text)
                structured_sections.append(
                    {
                        "id": f"inline_{len(structured_sections) + 1}",
                        "title": str(sec.get("title") or f"Bloque {len(structured_sections) + 1}"),
                        "source": str(page_path.relative_to(ROOT_DIR)).replace("\\", "/"),
                        "variables": [],
                        "body": inline_text,
                    }
                )
            continue
        if comp_id not in components:
            raise KeyError(f"{page_path.name}: componente desconocido '{comp_id}'.")

        comp = components[comp_id]
        components_used.append(comp_id)
        overrides: dict[str, dict[str, Any]] = sec.get("overrides") or {}
        exclude_vars: set[str] = set(sec.get("exclude") or [])
        sec_vars: list[dict[str, Any]] = []

        for raw_var in comp["vars"]:
            var_obj = copy.deepcopy(raw_var)
            vid = var_obj["id"]
            if vid in exclude_vars:
                continue
            if vid in overrides:
                var_obj.update(overrides[vid])
            sec_vars.append(var_obj)
            if vid not in seen_var_ids:
                seen_var_ids.add(vid)
                assembled_vars.append(var_obj)
            else:
                # Si ya existía pero hay override puntual, actualizarla
                if vid in overrides:
                    for existing in assembled_vars:
                        if existing["id"] == vid:
                            existing.update(overrides[vid])
                            break

        block_text = str(sec.get("bodyOverride") or comp["body"]).strip()
        if block_text:
            assembled_blocks.append(block_text)
        structured_sections.append(
            {
                "id": comp_id,
                "title": str(sec.get("title") or comp["title"]),
                "source": comp["source"],
                "variables": sec_vars,
                "body": block_text,
            }
        )

    # Variables propias de la página (si se declararon en frontmatter)
    page_own_vars: list[dict[str, Any]] = []
    for page_var in meta.get("vars") or []:
        vid = page_var["id"]
        var_copy = copy.deepcopy(page_var)
        page_own_vars.append(var_copy)
        if vid not in seen_var_ids:
            seen_var_ids.add(vid)
            assembled_vars.append(var_copy)

    if extra_body or page_own_vars:
        if extra_body:
            assembled_blocks.append(extra_body)
        structured_sections.append(
            {
                "id": f"{page_id.lower()}_body",
                "title": str(meta.get("bodyTitle") or title),
                "source": str(page_path.relative_to(ROOT_DIR)).replace("\\", "/"),
                "variables": page_own_vars,
                "body": extra_body,
            }
        )

    template_text = "\n\n".join(assembled_blocks).strip()

    # Validación determinista (0 tokens): Regla Categoría A sin datos personales
    if category == "A":
        for v in assembled_vars:
            hay = f"{v.get('id', '')} {v.get('label', '')}"
            if PERSONAL_DATA_RE.search(hay):
                raise ValueError(
                    f"{page_id} (Categoría A): variable prohibida de dato personal detectada -> {v.get('id')}"
                )

    # Validación determinista: todas las {{vars}} del texto deben existir en variables
    referenced = set(VAR_TOKEN_RE.findall(template_text))
    missing = sorted(referenced - seen_var_ids)
    if missing:
        raise ValueError(f"{page_id}: variables referenciadas sin definición -> {missing}")

    return {
        "schemaVersion": "14.0",
        "id": page_id,
        "title": title,
        "category": category,
        "mode": str(meta.get("mode") or "ehr"),
        "addons": meta.get("addons") or [],
        "components": components_used,
        "sections": structured_sections,
        "variables": assembled_vars,
        "templateText": template_text,
    }


def enforce_print_header_margin(html: str) -> str:
    """Garantiza un encabezado libre real de 3 cm al imprimir (sin colapso de thead en Chromium)."""
    html = re.sub(
        r'\.print-header-space\s*\{[^}]*\}',
        (
            '.print-table thead { display: table-header-group !important; }\n'
            '            .print-table tfoot { display: table-footer-group !important; }\n'
            '            .print-header-space {\n'
            '                display: block !important;\n'
            '                height: 3cm !important;\n'
            '                min-height: 3cm !important;\n'
            '                line-height: 3cm !important;\n'
            '                visibility: hidden;\n'
            '            }'
        ),
        html,
        count=1,
        flags=re.DOTALL,
    )
    html = html.replace(
        '<div class="print-header-space"></div>',
        '<div class="print-header-space">&nbsp;</div>',
    )
    html = html.replace(
        '<div class="print-footer-space"></div>',
        '<div class="print-footer-space">&nbsp;</div>',
    )
    return html


def sync_legacy_html(compiled: dict[str, Any]) -> list[str]:
    """Inyecta variables y texto compilado en <ID>.html y web/<ID>.html si existen."""
    updated: list[str] = []
    vars_json = json.dumps(compiled["variables"], indent=2, ensure_ascii=False)
    tpl_text = compiled["templateText"]

    var_pattern = re.compile(
        r'(<script id="variables-data" type="application/json">\s*)(.*?)(\s*</script>)',
        re.DOTALL,
    )
    txt_pattern = re.compile(
        r'(<script id="template-text-data" type="text/plain">\s*)(.*?)(\s*</script>)',
        re.DOTALL,
    )

    for target in (ROOT_DIR / f"{compiled['id']}.html", ROOT_DIR / "web" / f"{compiled['id']}.html"):
        if not target.exists():
            continue
        html = target.read_text(encoding="utf-8")
        new_html, n1 = var_pattern.subn(lambda m: f"{m.group(1)}{vars_json}{m.group(3)}", html, count=1)
        new_html, n2 = txt_pattern.subn(lambda m: f"{m.group(1)}{tpl_text}{m.group(3)}", new_html, count=1)
        new_html = enforce_print_header_margin(new_html)
        if n1 == 1 and n2 == 1:
            target.write_text(new_html, encoding="utf-8")
            updated.append(str(target.relative_to(ROOT_DIR)).replace("\\", "/"))
    return updated


def build_universal_viewer() -> str:
    """Genera web/viewer.html (motor universal v13) que carga cualquier web/data/<ID>.json."""
    shell_source = ROOT_DIR / "web" / "ADULTO_PLANTILLA.html"
    if not shell_source.exists():
        raise FileNotFoundError(f"No se encontró la plantilla base del motor v12: {shell_source}")

    html = shell_source.read_text(encoding="utf-8")

    # 1. Vaciar datos inyectados (el viewer universal carga JSON dinámicamente)
    html = re.sub(
        r'(<script id="variables-data" type="application/json">\s*)(.*?)(\s*</script>)',
        r'\1[]\3',
        html,
        count=1,
        flags=re.DOTALL,
    )
    html = re.sub(
        r'(<script id="template-text-data" type="text/plain">\s*)(.*?)(\s*</script>)',
        r'\1\3',
        html,
        count=1,
        flags=re.DOTALL,
    )

    # 2. Título genérico inicial + selector modular en el header
    html = re.sub(
        r'<title>.*?</title>',
        '<title>AutoText Universal v13</title>',
        html,
        count=1,
        flags=re.DOTALL,
    )
    html = re.sub(
        r'(<input type="text" id="template-title"[^>]*value=")[^"]*(")',
        r'\1Cargando plantilla...\2',
        html,
        count=1,
    )
    switcher_html = (
        '<div style="display: flex; align-items: center; gap: 6px;">\n'
        '                <span style="font-size: 0.78rem; color: var(--text-muted);">🧩 Plantilla:</span>\n'
        '                <select id="modular-tpl-switcher" class="btn btn-sm" style="max-width: 240px;" '
        'title="Cambiar entre plantillas modulares JSON"></select>\n'
        '            </div>'
    )
    html = html.replace("            <div>\n            </div>\n        </header>", f"            {switcher_html}\n        </header>", 1)

    # 2b. Inyectar contenedor de módulos componibles encima del formulario dinámico
    addons_bar_html = (
        '<div id="modular-addons-panel" style="display:none; margin-bottom:12px; padding:10px; '
        'border:1px solid var(--border-color); border-radius:8px; background:rgba(79,70,229,0.04);">\n'
        '                    <div style="font-size:0.8rem; font-weight:700; color:var(--primary-color); margin-bottom:8px;">'
        '🧩 Módulos Inyectables (se concatenan al texto con variables sincronizadas)</div>\n'
        '                    <div id="modular-addons-controls" style="display:flex; flex-direction:column; gap:8px;"></div>\n'
        '                    <div id="modular-addons-active" style="display:flex; flex-wrap:wrap; gap:6px; margin-top:8px;"></div>\n'
        '                </div>\n'
        '                <div class="dynamic-form-grid" id="dynamic-form">'
    )
    html = html.replace('<div class="dynamic-form-grid" id="dynamic-form">', addons_bar_html, 1)

    # 3. Convertir DOMContentLoaded a async e inyectar carga dinámica de web/data/<tpl>.json + addons
    old_loader = """        // Inicialización
        document.addEventListener('DOMContentLoaded', () => {"""
    new_loader = """        // Carga modular JSON + Compositor de Módulos Inyectables (AutoText Universal v13)
        let modularBaseTemplateText = '';
        let modularInjectedBlocks = [];

        function rebuildModularTemplateText() {
            const parts = [];
            if (modularBaseTemplateText && modularBaseTemplateText.trim()) {
                parts.push(modularBaseTemplateText.trim());
            }
            modularInjectedBlocks.forEach(b => {
                if (b.text && b.text.trim()) parts.push(b.text.trim());
            });
            templateText = parts.join('\\n\\n');
            if (elements.templateTextData) elements.templateTextData.textContent = templateText;
            if (elements.templateText) elements.templateText.value = templateText;
            renderModularActiveChips();
            if (typeof generateResult === 'function') {
                generateResult();
            } else if (typeof renderForm === 'function') {
                renderForm();
            }
        }

        function renderModularActiveChips() {
            const box = document.getElementById('modular-addons-active');
            if (!box) return;
            box.innerHTML = '';
            modularInjectedBlocks.forEach((blk, idx) => {
                const chip = document.createElement('span');
                chip.style.cssText = 'display:inline-flex;align-items:center;gap:6px;padding:3px 8px;border-radius:999px;font-size:0.74rem;background:#eef2ff;color:#3730a3;border:1px solid #c7d2fe;';
                const lbl = document.createElement('span');
                lbl.textContent = blk.label;
                const rm = document.createElement('button');
                rm.type = 'button';
                rm.textContent = '✕';
                rm.title = 'Quitar módulo';
                rm.style.cssText = 'border:none;background:transparent;color:#4338ca;cursor:pointer;font-weight:700;padding:0 2px;';
                rm.addEventListener('click', () => {
                    modularInjectedBlocks.splice(idx, 1);
                    rebuildModularTemplateText();
                });
                chip.appendChild(lbl);
                chip.appendChild(rm);
                box.appendChild(chip);
            });
        }

        function appendModularBlock(label, text) {
            if (!text || !text.trim()) return;
            modularInjectedBlocks.push({ label, text: text.trim() });
            rebuildModularTemplateText();
            if (typeof showToast === 'function') showToast(`➕ Módulo inyectado: ${label}`);
        }

        function populateGroupedSelect(sel, items, placeholder) {
            sel.innerHTML = '';
            const defOpt = document.createElement('option');
            defOpt.value = '';
            defOpt.textContent = placeholder;
            sel.appendChild(defOpt);
            const grouped = new Map();
            items.forEach((it, idx) => {
                const g = it.group || 'General';
                if (!grouped.has(g)) grouped.set(g, []);
                grouped.get(g).push({ it, idx });
            });
            grouped.forEach((arr, gName) => {
                const parent = grouped.size > 1 ? document.createElement('optgroup') : sel;
                if (grouped.size > 1) {
                    parent.label = gName;
                    sel.appendChild(parent);
                }
                arr.forEach(({ it, idx }) => {
                    const opt = document.createElement('option');
                    opt.value = String(idx);
                    opt.textContent = it.label || it.id;
                    parent.appendChild(opt);
                });
            });
        }

        async function setupModularAddons(addons) {
            const panel = document.getElementById('modular-addons-panel');
            const controls = document.getElementById('modular-addons-controls');
            if (!panel || !controls || !Array.isArray(addons) || addons.length === 0) return;
            panel.style.display = 'block';
            controls.innerHTML = '';

            const catalogMeta = {
                patologias: { file: 'data/catalog_patologias.json', placeholder: '🩺 Seleccionar Patología (CIE-10)...', dual: true },
                convenios: { file: 'data/catalog_convenios.json', placeholder: '🏥 Seleccionar Convenio / Referencia...', btn: '➕ Referencia' },
                medicamentos: { file: 'data/catalog_medicamentos.json', placeholder: '💊 Seleccionar Medicamento / Esquema...', btn: '➕ Fórmula' },
                recomendaciones: { file: 'data/catalog_recomendaciones.json', placeholder: '📋 Seleccionar Recomendaciones Pre/Post...', btn: '➕ Recomendación' },
                procedimientos: { file: 'data/catalog_procedimientos.json', placeholder: '🔪 Seleccionar Descripción Quirúrgica / Láser...', btn: '➕ Cargar Descripción' }
            };

            for (const key of addons) {
                const cfg = catalogMeta[key];
                if (!cfg) continue;
                try {
                    const res = await fetch(cfg.file, { cache: 'no-store' });
                    if (!res.ok) continue;
                    const items = await res.json();
                    const row = document.createElement('div');
                    row.style.cssText = 'display:flex;flex-wrap:wrap;gap:6px;align-items:center;';
                    const sel = document.createElement('select');
                    sel.className = 'btn btn-sm';
                    sel.style.cssText = 'flex:1;min-width:180px;text-align:left;';
                    populateGroupedSelect(sel, items, cfg.placeholder);
                    row.appendChild(sel);

                    if (cfg.dual) {
                        const btnAn = document.createElement('button');
                        btnAn.type = 'button';
                        btnAn.className = 'btn btn-sm';
                        btnAn.textContent = '➕ Análisis / Rec.';
                        btnAn.addEventListener('click', () => {
                            if (sel.value === '') return;
                            const it = items[Number(sel.value)];
                            if (it && it.analisisText) appendModularBlock(it.id + ' Análisis', it.analisisText);
                        });
                        row.appendChild(btnAn);

                        const btnPr = document.createElement('button');
                        btnPr.type = 'button';
                        btnPr.className = 'btn btn-sm';
                        btnPr.textContent = '➕ Info Proc.';
                        btnPr.addEventListener('click', () => {
                            if (sel.value === '') return;
                            const it = items[Number(sel.value)];
                            if (it && it.procedimientoText) {
                                appendModularBlock(it.id + ' Proc.', it.procedimientoText);
                            } else if (typeof showToast === 'function') {
                                showToast('ℹ️ Esta patología no tiene bloque quirúrgico adicional.');
                            }
                        });
                        row.appendChild(btnPr);
                    } else {
                        const btn = document.createElement('button');
                        btn.type = 'button';
                        btn.className = 'btn btn-sm';
                        btn.textContent = cfg.btn;
                        btn.addEventListener('click', () => {
                            if (sel.value === '') return;
                            const it = items[Number(sel.value)];
                            if (it && it.text) appendModularBlock(it.label, it.text);
                        });
                        row.appendChild(btn);
                    }
                    controls.appendChild(row);
                } catch (e) {
                    console.warn('No se pudo cargar catálogo:', key, e);
                }
            }
        }

        async function loadModularTemplateJson() {
            const params = new URLSearchParams(window.location.search);
            const rawTpl = (params.get('tpl') || 'ADULTO_PLANTILLA').trim();
            const tplId = /^[A-Za-z0-9_-]+$/.test(rawTpl) ? rawTpl : 'ADULTO_PLANTILLA';

            const switcher = document.getElementById('modular-tpl-switcher');
            if (switcher) {
                try {
                    const catRes = await fetch('data/catalog.json', { cache: 'no-store' });
                    if (catRes.ok) {
                        const cat = await catRes.json();
                        switcher.innerHTML = '';
                        (cat.templates || []).forEach(item => {
                            const opt = document.createElement('option');
                            opt.value = item.id;
                            opt.textContent = item.title || item.id;
                            if (item.id === tplId) opt.selected = true;
                            switcher.appendChild(opt);
                        });
                        switcher.addEventListener('change', () => {
                            const nextUrl = new URL(window.location.href);
                            nextUrl.searchParams.set('tpl', switcher.value);
                            nextUrl.hash = '';
                            window.location.href = nextUrl.toString();
                        });
                    }
                } catch (e) {
                    console.warn('Catálogo modular no disponible:', e);
                }
            }

            try {
                const res = await fetch(`data/${tplId}.json`, { cache: 'no-store' });
                if (!res.ok) throw new Error(`HTTP ${res.status} al cargar data/${tplId}.json`);
                const payload = await res.json();
                modularBaseTemplateText = payload.templateText || '';
                modularInjectedBlocks = [];
                if (elements.variablesData) {
                    elements.variablesData.textContent = JSON.stringify(payload.variables || []);
                }
                if (elements.templateTextData) {
                    elements.templateTextData.textContent = modularBaseTemplateText;
                }
                if (elements.templateTitle && payload.title) {
                    elements.templateTitle.value = payload.title;
                    elements.templateTitle.setAttribute('value', payload.title);
                    document.title = `Plantilla: ${payload.title}`;
                }
                await setupModularAddons(payload.addons || []);
                return true;
            } catch (err) {
                console.error('Error cargando JSON modular:', err);
                if (elements.templateTitle) {
                    elements.templateTitle.value = `Error cargando ${tplId}`;
                }
                if (elements.resultText) {
                    elements.resultText.textContent =
                        `No se pudo cargar data/${tplId}.json.\\n` +
                        `Si abriste viewer.html con doble clic (file://), el navegador bloquea fetch() por CORS.\\n` +
                        `Ábrelo desde GitHub Pages o un servidor HTTP local (ej. python -m http.server), ` +
                        `o usa la versión autocontenida web/${tplId}.html.`;
                }
                return false;
            }
        }

        // Inicialización
        document.addEventListener('DOMContentLoaded', async () => {
            await loadModularTemplateJson();"""

    if old_loader not in html:
        raise RuntimeError("No se encontró el marcador de inicialización DOMContentLoaded en la plantilla base.")
    html = html.replace(old_loader, new_loader, 1)

    html = enforce_print_header_margin(html)

    viewer_path = ROOT_DIR / "web" / "viewer.html"
    viewer_path.write_text(html, encoding="utf-8")
    return str(viewer_path.relative_to(ROOT_DIR)).replace("\\", "/")


def sync_from_openclaw_workspace() -> int:
    """Sincroniza ficheros .md validados desde Agent/OpenClaw/catalogs hacia templates/catalogs."""
    try:
        from audit_catalogs_md import audit_file, generate_openclaw_index, resolve_openclaw_workspace
    except Exception as exc:
        print(f"[WARN] No se pudo cargar audit_catalogs_md ({exc}); usando catálogos locales.")
        return 0

    oc_ws = resolve_openclaw_workspace()
    if not oc_ws or not (oc_ws / "catalogs").exists():
        print("[OFFLINE] Workspace OpenClaw en NAS no disponible; compilando desde réplica local templates/catalogs.")
        return 0

    generate_openclaw_index(oc_ws)
    nas_autotext_cat = oc_ws.parent.parent / "Proyectos" / "Autotext" / "templates" / "catalogs"
    synced_count = 0
    inferred_count = 0
    blocked_count = 0

    infer_file_fn = None
    try:
        from infer_vars_medgemma2 import infer_file as _infer_file_fn

        infer_file_fn = _infer_file_fn
    except Exception:
        infer_file_fn = None

    for md_src in sorted((oc_ws / "catalogs").rglob("*.md")):
        if md_src.name.startswith("_"):
            continue
        rel_sub = md_src.relative_to(oc_ws / "catalogs")
        local_mirror = CATALOGS_V14_DIR / rel_sub
        is_new_or_modified = (not local_mirror.exists()) or (local_mirror.read_bytes() != md_src.read_bytes())

        if is_new_or_modified and infer_file_fn is not None:
            raw_src = md_src.read_text(encoding="utf-8", errors="replace")
            try:
                src_meta, src_body = parse_md_document(md_src)
                inf_flag = str(src_meta.get("varsInference") or "").strip().lower()
                declared_ids = {
                    str(v["id"]) for v in (src_meta.get("vars") or []) if isinstance(v, dict) and v.get("id")
                }
                used_ids = set(VAR_TOKEN_RE.findall(src_body))
                has_undeclared = bool(used_ids - declared_ids)
                has_raw_gaps = bool(re.search(r"_{3,}|\[ojo\]|\[lio\]|\[lente", src_body, re.IGNORECASE))
                needs_inference = (inf_flag == "auto") or has_undeclared or (not declared_ids and has_raw_gaps)
            except Exception:
                needs_inference = "varsInference: auto" in raw_src

            if needs_inference:
                inf_res = infer_file_fn(md_src, dry_run=False, auto_confirm=True)
                if inf_res.get("updated"):
                    inferred_count += 1
                    print(
                        f"[AUTO-INFER] {rel_sub} -> {inf_res.get('varsInference')} "
                        f"({inf_res.get('variables_count', 0)} vars)"
                    )

        res = audit_file(md_src, base_dir=oc_ws)
        if not res["passed"]:
            blocked_count += 1
            print(f"[SUPERVISOR BLOCK] {rel_sub}: {len(res['violations'])} hallazgo(s) pendientes de corrección.")
            continue

        for dest_root in (CATALOGS_V14_DIR, nas_autotext_cat):
            try:
                dest_file = dest_root / rel_sub
                dest_file.parent.mkdir(parents=True, exist_ok=True)
                if not dest_file.exists() or dest_file.read_bytes() != md_src.read_bytes():
                    shutil.copy2(md_src, dest_file)
                    if dest_root == CATALOGS_V14_DIR:
                        synced_count += 1
            except Exception:
                continue

    print(
        f"[OPENCLAW SYNC] Sincronizados: {synced_count} cambios nuevos | "
        f"Variables inferidas: {inferred_count} | "
        f"Bloqueados por supervisor: {blocked_count}"
    )
    return 0


def compile_v14_catalogs(out_dir: Path, compiled_pages: list[dict[str, Any]]) -> Path | None:
    """Compila las 14 carpetas templates/catalogs/<01..14>_*/*.md en catalogs_v14.json."""
    if not CATALOGS_V14_DIR.exists():
        return None

    catalogs_map: dict[str, list[dict[str, Any]]] = {}
    total_items = 0

    for cat_folder in sorted(p for p in CATALOGS_V14_DIR.iterdir() if p.is_dir()):
        cat_id = cat_folder.name
        items: list[dict[str, Any]] = []

        if cat_id == "03_examen_fisico":
            for cp in compiled_pages:
                if cp.get("id") == "ADULTO_PLANTILLA":
                    adult_vars = []
                    for rv in cp.get("variables") or []:
                        if isinstance(rv, dict) and rv.get("id"):
                            vc = copy.deepcopy(rv)
                            vc["fhir"] = infer_variable_fhir_descriptor(
                                str(vc["id"]),
                                str(vc.get("label") or ""),
                                str(vc.get("type") or "text"),
                                cat_id,
                            )
                            adult_vars.append(vc)
                    items.append(
                        {
                            "id": "ef_perfil_adulto_completo",
                            "catalogType": cat_id,
                            "category": "A",
                            "group": "Perfiles por edad",
                            "label": "Examen físico oftalmológico completo — Adulto",
                            "body": cp.get("templateText") or "",
                            "variables": adult_vars,
                            "renderer": "template",
                            "siteSection": "consulta_plantillas",
                            "source": "google_sites",
                            "fhirResourceType": CATALOG_FHIR_SPECS[cat_id]["resourceType"],
                            "fhirSectionLoinc": CATALOG_FHIR_SPECS[cat_id]["sectionLoinc"],
                        }
                    )

        for md_file in sorted(cat_folder.glob("*.md")):
            if md_file.name.startswith("_"):
                continue
            meta, body = parse_md_document(md_file)
            item_id = str(meta.get("id") or md_file.stem).strip()
            item_title = str(meta.get("title") or item_id).strip()
            enriched_vars: list[dict[str, Any]] = []
            for rv in meta.get("vars") or []:
                if isinstance(rv, dict) and rv.get("id"):
                    vc = copy.deepcopy(rv)
                    vc["fhir"] = infer_variable_fhir_descriptor(
                        str(vc["id"]),
                        str(vc.get("label") or ""),
                        str(vc.get("type") or "text"),
                        cat_id,
                    )
                    enriched_vars.append(vc)
            cat_fhir = CATALOG_FHIR_SPECS.get(cat_id, CATALOG_FHIR_SPECS["03_examen_fisico"])
            icd_codes = extract_icd10_codes(f"{item_title}\n{body}")
            entry: dict[str, Any] = {
                "id": item_id,
                "catalogType": cat_id,
                "category": str(meta.get("category") or "A").upper(),
                "group": str(meta.get("group") or "").strip(),
                "label": item_title,
                "body": body,
                "variables": enriched_vars,
                "renderer": str(meta.get("renderer") or "template").strip(),
                "fhirResourceType": cat_fhir["resourceType"],
                "fhirSectionLoinc": cat_fhir["sectionLoinc"],
            }
            if icd_codes:
                entry["icd10Codes"] = icd_codes
            site_section = str(meta.get("siteSection") or "").strip()
            if site_section:
                entry["siteSection"] = site_section
            source_val = str(meta.get("source") or "").strip()
            if source_val:
                entry["source"] = source_val
            items.append(entry)

        catalogs_map[cat_id] = items
        total_items += len(items)

    out_file = out_dir / "catalogs_v14.json"
    payload = {
        "schemaVersion": "14.2-fhir-r4",
        "fhirVersion": "4.0.1",
        "catalogCount": len(catalogs_map),
        "itemCount": total_items,
        "catalogs": catalogs_map,
    }
    out_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out_file


def main() -> int:
    parser = argparse.ArgumentParser(description="Compilador modular JSON para AutoText v13 (0 tokens).")
    parser.add_argument("--page", help="Compilar solo una página específica (ej. ADULTO_PLANTILLA).")
    parser.add_argument(
        "--sync-legacy",
        action="store_true",
        help="Sincronizar también <ID>.html y web/<ID>.html para uso offline file://.",
    )
    parser.add_argument(
        "--build-viewer",
        action="store_true",
        help="Generar/actualizar la plantilla universal web/viewer.html.",
    )
    parser.add_argument(
        "--out-dir",
        default=None,
        help="Directorio de salida para JSON compilados y catálogos (por defecto: web/data).",
    )
    parser.add_argument(
        "--sync-from-openclaw",
        action="store_true",
        help="Auditar y sincronizar cambios .md desde Agent/OpenClaw/catalogs antes de compilar.",
    )
    parser.add_argument(
        "--v14-only",
        action="store_true",
        help="Generar y sincronizar unicamente los 3 JSONs v14 (catalogs_v14, politica, sitios) y marca de agua.",
    )
    args = parser.parse_args()

    if args.sync_from_openclaw:
        sync_from_openclaw_workspace()

    components = load_components()
    if not components:
        print("[ERROR] No se encontraron componentes en templates/components/", file=sys.stderr)
        return 1

    out_dir = Path(args.out_dir).resolve() if args.out_dir else WEB_DATA_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    page_files = sorted(PAGES_DIR.glob("*.md"))
    if args.page:
        page_files = [p for p in page_files if p.stem == args.page]
        if not page_files:
            print(f"[ERROR] No se encontró la página: {args.page}", file=sys.stderr)
            return 1

    catalog_entries: list[dict[str, Any]] = []
    compiled_pages_list: list[dict[str, Any]] = []
    for pf in page_files:
        compiled = compile_page(pf, components)
        compiled_pages_list.append(compiled)
        if not args.v14_only:
            out_path = out_dir / f"{compiled['id']}.json"
            out_path.write_text(json.dumps(compiled, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            catalog_entries.append(
                {
                    "id": compiled["id"],
                    "title": compiled["title"],
                    "category": compiled["category"],
                    "mode": compiled["mode"],
                    "addons": compiled["addons"],
                    "components": compiled["components"],
                    "variableCount": len(compiled["variables"]),
                    "dataUrl": f"data/{compiled['id']}.json",
                    "viewerUrl": f"viewer.html?tpl={compiled['id']}",
                }
            )
            msg = f"[OK] {compiled['id']} -> {out_path} ({len(compiled['variables'])} vars, {len(compiled['sections'])} secciones)"
            if args.sync_legacy:
                synced = sync_legacy_html(compiled)
                if synced:
                    msg += f" | legacy synced: {', '.join(synced)}"
            print(msg)

    if not args.v14_only:
        catalog_path = out_dir / "catalog.json"
        catalog_path.write_text(
            json.dumps({"schemaVersion": "14.1", "templates": catalog_entries}, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"[OK] Catálogo modular actualizado -> {catalog_path} ({len(catalog_entries)} plantilla(s))")

    v14_out = compile_v14_catalogs(out_dir, compiled_pages_list)
    if v14_out:
        print(f"[OK] 14 catálogos clínicos compilados -> {v14_out}")

    # Sincronizar catálogos auxiliares, sitios de trabajo, exámenes por edad y marca de agua
    if out_dir != WEB_DATA_DIR.resolve():
        for extra_json in ("politica_datos_personales.json", "sitios_trabajo.json"):
            src = ROOT_DIR / "web" / extra_json
            if src.exists():
                shutil.copy2(src, out_dir / src.name)

        # Copiar marca de agua Verum SVG para impresión offline PWA
        watermark_src = ROOT_DIR / "marca_agua" / "Plantilla_Verum.svg"
        if watermark_src.exists():
            watermark_dir = out_dir.parent / "marca_agua"
            watermark_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(watermark_src, watermark_dir / watermark_src.name)

        if args.v14_only:
            print(f"[OK] Modo --v14-only: catalogs_v14.json, politica, sitios y marca de agua sincronizados -> {out_dir}")
        else:
            for cat_file in sorted(WEB_DATA_DIR.glob("catalog_*.json")):
                shutil.copy2(cat_file, out_dir / cat_file.name)

            # Generar catalog_examen_fisico.json (Adulto + rangos pediátricos desde HTML legacy)
            exam_catalog: list[dict[str, Any]] = []
            adulto_json = out_dir / "ADULTO_PLANTILLA.json"
            if adulto_json.exists():
                adulto_data = json.loads(adulto_json.read_text(encoding="utf-8"))
                exam_catalog.append(
                    {
                        "id": "exam_adulto",
                        "group": "Adulto",
                        "label": "Examen Oftalmológico Adulto",
                        "variables": adulto_data.get("variables") or [],
                        "text": adulto_data.get("templateText") or "",
                    }
                )

            legacy_exams = [
                ("EXAMEN_PEDIATRICO_NINO.html", "exam_nino", "Pediátrico", "Examen Oftalmológico Pediátrico (Niño)"),
                ("EXAMEN_LACTANTE.html", "exam_lactante", "Lactante", "Examen Oftalmológico Lactante"),
                ("EXAMEN_NEONATO.html", "exam_neonato", "Neonato", "Examen Oftalmológico Neonato"),
            ]
            for fname, eid, group, label in legacy_exams:
                html_path = ROOT_DIR / "web" / fname
                if not html_path.exists():
                    html_path = ROOT_DIR / fname
                if not html_path.exists():
                    continue
                raw_html = html_path.read_text(encoding="utf-8", errors="replace")
                m_vars = re.search(r'<script id="variables-data" type="application/json">(.*?)</script>', raw_html, re.S)
                m_text = re.search(r'<script id="template-text-data" type="text/plain">(.*?)</script>', raw_html, re.S)
                if m_vars and m_text:
                    try:
                        parsed_vars = json.loads(m_vars.group(1))
                    except json.JSONDecodeError:
                        parsed_vars = []
                    exam_catalog.append(
                        {
                            "id": eid,
                            "group": group,
                            "label": label,
                            "variables": parsed_vars,
                            "text": html_lib.unescape(m_text.group(1)).strip(),
                        }
                    )

            (out_dir / "catalog_examen_fisico.json").write_text(
                json.dumps(exam_catalog, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            print(f"[OK] Catálogos, exámenes por edad ({len(exam_catalog)}) y marca de agua sincronizados -> {out_dir}")

    if args.build_viewer:
        viewer_rel = build_universal_viewer()
        print(f"[OK] Plantilla universal generada -> {viewer_rel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
