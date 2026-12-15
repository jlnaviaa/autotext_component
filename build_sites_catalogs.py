#!/usr/bin/env python3
"""
build_sites_catalogs.py — Convierte los borradores Markdown extraídos de Google Sites
(`borradores_sites/sites_*.md` y `borradores_sites/sites_md/*.md`) en catálogos JSON
compactos bajo `web/data/` para el Compositor Modular AutoText v13 (0 tokens).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
BORRADORES = ROOT / "borradores_sites"
SITES_MD = BORRADORES / "sites_md"
OUT = ROOT / "web" / "data"

KEEP_UPPER = {
    "OD", "OI", "AO", "PIO", "LIO", "OCT", "YAG", "UV", "UI", "EDOF", "PRK",
    "LASIK", "SMILE", "MD", "PBX", "AM", "PM", "EPS", "IPS", "HC", "EHR", "GPAA",
    "DMRE", "IV", "III", "II", "I",
}
CIE_CODE_RE = re.compile(r"\b[hH]\d{3}\b")
VAR_PLACEHOLDER_RE = re.compile(r"\{\{[a-zA-Z0-9_]+\}\}")


def to_sentence_case_line(line: str) -> str:
    """Convierte una línea en MAYÚSCULAS sostenidas a Tipo oración preservando siglas clínicas y {{vars}}."""
    s = line.strip()
    if not s:
        return s
    # Proteger {{variables}}
    vars_found: list[str] = []
    def _save_var(m: re.Match[str]) -> str:
        vars_found.append(m.group(0))
        return f"__VAR{len(vars_found) - 1}__"
    s = VAR_PLACEHOLDER_RE.sub(_save_var, s)

    # Solo transformar si la línea tiene mayoría de letras en mayúscula
    letters = [ch for ch in s if ch.isalpha()]
    if letters and (sum(1 for ch in letters if ch.isupper()) / len(letters)) > 0.65:
        s = s.lower()
        # Capitalizar inicio de línea y tras punto / signo de cierre
        s = re.sub(r"(^|[.!?]\s+|:\s+)([a-záéíóúñü])", lambda m: m.group(1) + m.group(2).upper(), s)
        # Restaurar siglas clínicas conocidas
        for acr in KEEP_UPPER:
            s = re.sub(rf"\b{acr.lower()}\b", acr, s)
        # Restaurar códigos CIE-10 (H000..H999)
        s = CIE_CODE_RE.sub(lambda m: m.group(0).upper(), s)

    # Restaurar {{variables}}
    for idx, v in enumerate(vars_found):
        s = s.replace(f"__var{idx}__", v).replace(f"__VAR{idx}__", v)
    return s


def to_sentence_case_text(text: str) -> str:
    return "\n".join(to_sentence_case_line(ln) for ln in text.splitlines())


def read_blocks(path: Path) -> list[str]:
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    blocks = []
    for raw in text.split("\n\n"):
        line = raw.strip()
        if not line or line.startswith("<!--") or line.startswith("Jose Luis Navia Avila MD"):
            continue
        blocks.append(line)
    return blocks


def parse_patologias() -> list[dict[str, Any]]:
    blocks = read_blocks(BORRADORES / "sites_patologia.md")
    cie_re = re.compile(r"^(H\d{3})\s+(.+)$")
    # Encontrar el inicio del contenido real (segunda aparición de PARPADOS o primera con ANALISIS Y PLAN)
    start_idx = 0
    for i, b in enumerate(blocks):
        if i > 10 and b == "PARPADOS":
            start_idx = i
            break
    content = blocks[start_idx:]

    groups = {"PARPADOS", "CONJUNTIVA", "CRISTALINO", "GLAUCOMA", "RETINA", "VITREO"}
    current_group = "GENERAL"
    items: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    section = "analisis"

    for b in content:
        if b in groups:
            current_group = b.title()
            continue
        m = cie_re.match(b)
        if m:
            if cur:
                items.append(cur)
            cur = {
                "id": m.group(1),
                "group": current_group,
                "label": f"{m.group(1)} — {m.group(2).title()}",
                "analisis": [],
                "procedimiento": [],
            }
            section = "analisis"
            continue
        if cur is None:
            continue
        if b.upper() in ("ANALISIS Y PLAN", "ANÁLISIS Y PLAN"):
            section = "analisis"
            continue
        if b.upper() in ("CIRUGIA", "CIRUGÍA", "PROCEDIMIENTO", "LASER", "LÁSER", "CONSENTIMIENTO"):
            section = "procedimiento"
            continue
        cur[section].append(b)

    if cur:
        items.append(cur)

    result = []
    for it in items:
        an_txt = "\n".join(it["analisis"]).strip()
        pr_txt = "\n".join(it["procedimiento"]).strip()
        if not an_txt and not pr_txt:
            continue
        result.append(
            {
                "id": it["id"],
                "group": it["group"],
                "label": it["label"],
                "analisisText": f"{it['label']}\n{an_txt}".strip() if an_txt else "",
                "procedimientoText": f"Información de procedimiento ({it['label']})\n{pr_txt}".strip() if pr_txt else "",
            }
        )
    return result


def parse_convenios() -> list[dict[str, Any]]:
    blocks = read_blocks(BORRADORES / "sites_convenios.md")
    # Buscar la segunda aparición de REFERENCIA Y CONTRARREFERENCIA (inicio de fichas detalladas)
    idxs = [i for i, b in enumerate(blocks) if "REFERENCIA Y CONTRARREFERENCIA" in b.upper()]
    content = blocks[idxs[-1] + 1 :] if idxs else blocks

    items: list[dict[str, Any]] = []
    cur_name: str | None = None
    cur_lines: list[str] = []

    field_prefixes = (
        "Servicio:", "Horarios", "Horario", "Sábado", "Lunes", "Dirección:", "Teléfono",
        "Celular:", "WhatsApp:", "Whatsapp:", "Correo", "OPTOMETRA", "PBX", "Tel:", "Web:"
    )

    for b in content:
        is_field = any(b.startswith(p) for p in field_prefixes) or ":" in b[:24]
        is_heading = (not is_field) and (b == b.upper() or b.startswith("DOCTOR") or b.startswith("ÓPTICA") or b.startswith("OPTICA") or b.startswith("CALL CENTER"))
        if is_heading and len(b) > 3:
            if cur_name and cur_lines:
                items.append({"id": re.sub(r"[^a-z0-9]+", "_", cur_name.lower()).strip("_"), "label": cur_name.title(), "text": f"Referencia / Convenio: {cur_name}\n" + "\n".join(cur_lines)})
            cur_name = b
            cur_lines = []
        else:
            if cur_name:
                cur_lines.append(b)

    if cur_name and cur_lines:
        items.append({"id": re.sub(r"[^a-z0-9]+", "_", cur_name.lower()).strip("_"), "label": cur_name.title(), "text": f"Referencia / Convenio: {cur_name}\n" + "\n".join(cur_lines)})
    return items


def parse_medicamentos() -> list[dict[str, Any]]:
    blocks = read_blocks(BORRADORES / "sites_medicamentos.md")
    # Buscar segunda aparición de POSOPERATORIOS
    idxs = [i for i, b in enumerate(blocks) if b.upper() == "POSOPERATORIOS"]
    content = blocks[idxs[-1] :] if idxs else blocks

    groups = {
        "POSOPERATORIOS", "UNGÜENTOS", "ANTIBIOTICOS", "LIMPIADORES",
        "LUBRICANTES", "ANTIALERGICOS", "ANTIGLAUCOMATOSOS", "CORTICOIDES", "MIDRIATICOS",
    }
    sub_postop = {"CATARATA", "PTERIGION", "BLEFAROPLASTIA Y/O PARPADOS"}
    cur_group = "POSOPERATORIOS"
    cur_sub = ""
    items: list[dict[str, Any]] = []
    postop_buf: list[str] = []

    def flush_postop():
        nonlocal postop_buf
        if cur_sub and postop_buf:
            items.append({
                "id": "postop_" + re.sub(r"[^a-z0-9]+", "_", cur_sub.lower()).strip("_"),
                "group": "Posoperatorios",
                "label": f"Esquema Posoperatorio — {cur_sub.title()}",
                "text": "\n".join(postop_buf),
            })
            postop_buf = []

    for b in content:
        up = b.upper()
        if up in groups:
            flush_postop()
            cur_group = b.title()
            cur_sub = ""
            continue
        if cur_group.upper() == "POSOPERATORIOS" and up in sub_postop:
            flush_postop()
            cur_sub = b
            continue
        if cur_group.upper() == "POSOPERATORIOS":
            if cur_sub:
                postop_buf.append(b)
            continue
        clean = b.lstrip("●•- ").strip()
        if len(clean) < 8:
            continue
        short = clean.split(".", 1)[0][:68]
        items.append({
            "id": re.sub(r"[^a-z0-9]+", "_", short.lower()).strip("_")[:48],
            "group": cur_group,
            "label": short,
            "text": clean,
        })

    flush_postop()
    return items


def parse_procedimientos() -> list[dict[str, Any]]:
    mapping = [
        ("proc_catarata.md", "Facoemulsificación / Catarata"),
        ("proc_pterigion.md", "Pterigión con Autoinjerto"),
        ("proc_laser.md", "Procedimientos Láser (YAG / Iridotomía)"),
        ("proc_glaucoma.md", "Cirugía de Glaucoma"),
        ("proc_parpados.md", "Cirugía de Párpados / Blefaroplastia / Chalazión"),
        ("proc_estrabismo.md", "Cirugía de Estrabismo"),
    ]
    items: list[dict[str, Any]] = []
    for fname, label in mapping:
        blocks = read_blocks(SITES_MD / fname)
        # Quitar encabezado # PROCEDIMIENTOS si existe
        clean = [b for b in blocks if not b.startswith("#")]
        if not clean:
            continue
        items.append({
            "id": fname.replace(".md", ""),
            "label": label,
            "text": f"Descripción quirúrgica — {label} ({{{{ojo_intervenido}}}})\n" + "\n".join(clean),
        })
    return items


def parse_recomendaciones() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    # 1. Desde Google Sites rec_catarata.md
    cat_blocks = [b for b in read_blocks(SITES_MD / "rec_catarata.md") if not b.startswith("#")]
    if cat_blocks:
        items.append({
            "id": "rec_post_catarata_sites",
            "group": "Postoperatorias",
            "label": "Recomendaciones Postoperatorias — Cirugía de Catarata",
            "text": "\n".join(cat_blocks),
        })
    # 2. Recomendaciones prequirúrgicas generales (base editable)
    items.append({
        "id": "rec_prequirurgicas_general",
        "group": "Prequirúrgicas",
        "label": "Recomendaciones Prequirúrgicas Generales",
        "text": (
            "Recomendaciones previas a la cirugía ({{ojo_intervenido}})\n"
            "- Asistir en ayunas según indicación de anestesiología (si aplica sedación) y acompañado de un adulto responsable.\n"
            "- No suspender medicamentos de hipertensión arterial o diabetes salvo indicación médica específica.\n"
            "- Baño general el día del procedimiento; no aplicar maquillaje, cremas ni lociones en rostro o párpados.\n"
            "- Traer documento de identidad, órdenes vigentes y resultados de biometría/exámenes prequirúrgicos."
        ),
    })
    items.append({
        "id": "rec_post_pterigion",
        "group": "Postoperatorias",
        "label": "Recomendaciones Postoperatorias — Pterigión",
        "text": (
            "Recomendaciones posteriores a resección de pterigión ({{ojo_intervenido}})\n"
            "- Aplicar las gotas formuladas estrictamente según horario; separar 10 minutos si coinciden.\n"
            "- No frotar el ojo, evitar exposición directa al sol, polvo, viento, piscinas y maquillaje durante 30 días.\n"
            "- Usar gafas con filtro UV al salir a exteriores.\n"
            "- Consultar de inmediato ante dolor intenso, secreción purulenta o pérdida súbita de visión."
        ),
    })
    items.append({
        "id": "rec_post_laser",
        "group": "Postoperatorias",
        "label": "Recomendaciones Postoperatorias — Procedimiento Láser (YAG / Iridotomía)",
        "text": (
            "Recomendaciones posteriores a procedimiento láser ({{ojo_intervenido}})\n"
            "- Puede presentar visión borrosa transitoria o leves miodesopsias durante las primeras 24-48 horas.\n"
            "- Aplicar el antiinflamatorio tópico formulado según horario indicado.\n"
            "- Consultar por urgencias ante dolor ocular intenso, ojo rojo marcado, halos persistentes o destellos luminosos nuevos."
        ),
    })
    return items


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    datasets = {
        "catalog_patologias.json": parse_patologias(),
        "catalog_convenios.json": parse_convenios(),
        "catalog_medicamentos.json": parse_medicamentos(),
        "catalog_procedimientos.json": parse_procedimientos(),
        "catalog_recomendaciones.json": parse_recomendaciones(),
    }
    for fname, data in datasets.items():
        for row in data:
            for k in ("text", "analisisText", "procedimientoText"):
                if k in row and isinstance(row[k], str) and row[k]:
                    row[k] = to_sentence_case_text(row[k])
        (OUT / fname).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"[OK] web/data/{fname}: {len(data)} registros (Tipo oración)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
