#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
eval_var_inference.py — Benchmark local Tier 0/2 y exportador QLoRA para
la inferencia de variables clínicas de AutoText v14 (0 tokens cloud).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from infer_vars_medgemma2 import (  # noqa: E402
    GOLD_DATASET_PATH,
    infer_document,
    load_canonical_registry,
    load_gold_examples,
    render_md_document,
    resolve_ollama_url_for_inference,
    validate_rendered_markdown,
)

DEFAULT_MODELS = "medgemma2-oftalmo,medgemma2-26b-oftalmo,qwen2.5:14b"
DEFAULT_REPORT_PATH = ROOT_DIR / "training_memory" / "benchmark_var_inference.json"

QLORA_SYSTEM_PROMPT = (
    "Eres el motor de inferencia de variables clínicas de AutoText v14 (oftalmología en español). "
    "Devuelve únicamente JSON válido con la estructura {\"body\": \"...\", \"variables\": [...]} "
    "cumpliendo: IDs canónicos en snake_case, formato Tipo oración con siglas médicas en MAYÚSCULAS "
    "(OD, OI, AO, AV, AVSC, AVCC, PIO, LIO, RLE, ACD, LOCS, EDOF, YAG, OFTAMOX, CORTIOFTAL, NEPAOFTAL), "
    "pares bilaterales _od/_oi en examen físico, 0 datos personales en Categoría A, "
    "correspondencia 1:1 entre {{id}} y variables, y 0 sobre-parametrización en catálogos 09 y 14."
)


def list_installed_models(base_url: str) -> list[str]:
    """Consulta /api/tags en Ollama y devuelve la lista de nombres instalados."""
    req = urllib.request.Request(f"{base_url.rstrip('/')}/api/tags", method="GET")
    with urllib.request.urlopen(req, timeout=4.0) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return [str(m.get("name") or "") for m in data.get("models") or [] if m.get("name")]


def resolve_model_tag(requested: str, installed: list[str]) -> str | None:
    """Resuelve alias con o sin ':latest' contra la lista de modelos instalados."""
    req_clean = requested.strip()
    if req_clean in installed:
        return req_clean
    base = req_clean.split(":", 1)[0]
    for inst in installed:
        if inst == f"{req_clean}:latest" or inst.split(":", 1)[0] == base:
            return inst
    return None


def score_example(ex: dict[str, Any], pred_vars: list[dict[str, Any]], audit_passed: bool) -> dict[str, Any]:
    """Calcula precision, recall, f1 y forbidden_hits para un ejemplo gold."""
    expected_ids = {str(v["id"]).strip() for v in (ex.get("expected_vars") or []) if isinstance(v, dict) and v.get("id")}
    pred_ids = {str(v["id"]).strip() for v in pred_vars if isinstance(v, dict) and v.get("id")}
    forbidden_ids = {str(x).strip() for x in (ex.get("must_not_create_vars") or []) if x}
    forbidden_hits = sorted(pred_ids & forbidden_ids)

    if not expected_ids:
        score = 1.0 if not pred_ids else 0.0
        precision = score
        recall = score
        f1 = score
    else:
        tp = len(expected_ids & pred_ids)
        precision = tp / len(pred_ids) if pred_ids else 0.0
        recall = tp / len(expected_ids)
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    return {
        "id": str(ex.get("id") or ""),
        "catalog": str(ex.get("catalog") or ""),
        "is_negative_control": bool(ex.get("is_negative_control")),
        "expected_count": len(expected_ids),
        "predicted_count": len(pred_ids),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "forbidden_hits": forbidden_hits,
        "audit_passed": bool(audit_passed),
    }


def evaluate_target(
    label: str,
    examples: list[dict[str, Any]],
    registry: dict[str, Any],
    *,
    tier0_only: bool = False,
    ollama_url: str = "",
    model_name: str = "",
    use_fewshot: bool = True,
    leave_one_out: bool = True,
) -> dict[str, Any]:
    """Ejecuta evaluación completa sobre examples y resume métricas agregadas."""
    rows: list[dict[str, Any]] = []
    latencies: list[float] = []

    for ex in examples:
        t0 = time.perf_counter()
        ex_id = str(ex.get("id") or "")
        exclude_ids = {ex_id} if (leave_one_out and ex_id) else None
        res = infer_document(
            body=str(ex.get("input_draft") or ""),
            catalog_id=str(ex.get("catalog") or "05_analisis_diagnostico"),
            title=str(ex.get("title") or ex.get("id") or "Evaluacion"),
            category=str(ex.get("category") or "A"),
            tier0_only=tier0_only,
            ollama_url=ollama_url,
            preferred_model=model_name,
            canonical_registry=registry,
            use_fewshot=use_fewshot,
            exclude_gold_ids=exclude_ids,
        )
        elapsed = time.perf_counter() - t0
        latencies.append(elapsed)

        doc_meta: dict[str, Any] = {
            "id": ex_id or "eval_item",
            "catalog": str(ex.get("catalog") or "05_analisis_diagnostico"),
            "title": str(ex.get("title") or ex_id or "Evaluacion"),
            "category": str(ex.get("category") or "A"),
            "vars": res["variables"],
            "varsInference": res["varsInference"],
        }
        if ex.get("source") or len(res["body"].encode("utf-8")) > 1500:
            doc_meta["source"] = str(ex.get("source") or "google_sites")
        rendered = render_md_document(doc_meta, res["body"])
        if "source" not in doc_meta and len(rendered.encode("utf-8")) > 2048:
            doc_meta["source"] = "google_sites"
            rendered = render_md_document(doc_meta, res["body"])
        audit = validate_rendered_markdown(
            rendered,
            f"{ex.get('id', 'eval_item')}.md",
            str(ex.get("catalog") or "05_analisis_diagnostico"),
        )
        scored = score_example(ex, res["variables"], audit["passed"])
        scored["engine"] = res["varsInference"]
        scored["latency_s"] = round(elapsed, 3)
        rows.append(scored)

    n = len(rows) or 1
    avg_p = sum(r["precision"] for r in rows) / n
    avg_r = sum(r["recall"] for r in rows) / n
    avg_f1 = sum(r["f1"] for r in rows) / n
    total_forbidden = sum(len(r["forbidden_hits"]) for r in rows)
    audit_rate = sum(1 for r in rows if r["audit_passed"]) / n
    avg_lat = sum(latencies) / n

    return {
        "model": label,
        "status": "evaluated",
        "examples_count": len(rows),
        "precision": round(avg_p, 4),
        "recall": round(avg_r, 4),
        "f1": round(avg_f1, 4),
        "forbidden_hits": total_forbidden,
        "audit_pass_rate": round(audit_rate, 4),
        "avg_latency_s": round(avg_lat, 3),
        "details": rows,
    }


def export_qlora_jsonl(examples: list[dict[str, Any]], out_path: Path) -> int:
    """Exporta ejemplos gold en formato conversacional SFT/QLoRA ({messages: [...]})"""
    lines: list[str] = []
    for ex in examples:
        assistant_obj = {
            "body": str(ex.get("expected_body") or ""),
            "variables": list(ex.get("expected_vars") or []),
        }
        row = {
            "messages": [
                {"role": "system", "content": QLORA_SYSTEM_PROMPT},
                {"role": "user", "content": str(ex.get("input_draft") or "").strip()},
                {"role": "assistant", "content": json.dumps(assistant_obj, ensure_ascii=False)},
            ]
        }
        lines.append(json.dumps(row, ensure_ascii=False))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return len(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark local Tier 0/2 y exportador QLoRA para inferencia {{vars}}.")
    parser.add_argument("--ollama-url", default="", help="URL explícita de Ollama (ej. http://192.168.0.212:11434).")
    parser.add_argument("--models", default=DEFAULT_MODELS, help="Modelos separados por coma.")
    parser.add_argument("--gold", default=str(GOLD_DATASET_PATH), help="Ruta al dataset JSONL gold.")
    parser.add_argument("--include-tier0", action="store_true", help="Incluir línea base heurística Tier 0.")
    parser.add_argument("--no-fewshot", action="store_true", help="Desactivar ejemplos few-shot en la evaluación.")
    parser.add_argument("--allow-self-fewshot", action="store_true", help="Permitir que un ejemplo sea su propio few-shot (desactiva leave-one-out).")
    parser.add_argument("--export-qlora", default="", help="Ruta JSONL de salida para entrenamiento QLoRA futuro.")
    parser.add_argument("--out-report", default=str(DEFAULT_REPORT_PATH), help="Ruta JSON del reporte de benchmark.")
    args = parser.parse_args()

    gold_path = Path(args.gold)
    examples = load_gold_examples(gold_path)
    if not examples:
        print(f"[ERROR] No se encontraron ejemplos válidos en {gold_path}", file=sys.stderr)
        return 1

    registry = load_canonical_registry()
    requested_models = [m.strip() for m in args.models.split(",") if m.strip()]
    results: list[dict[str, Any]] = []

    if args.include_tier0:
        results.append(
            evaluate_target(
                "tier0_heuristics",
                examples,
                registry,
                tier0_only=True,
                use_fewshot=False,
            )
        )

    resolved_url = resolve_ollama_url_for_inference(args.ollama_url)
    installed: list[str] = []
    if resolved_url:
        try:
            installed = list_installed_models(resolved_url)
        except Exception:
            resolved_url = None

    for req_model in requested_models:
        if not resolved_url:
            results.append({"model": req_model, "status": "offline", "examples_count": 0})
            continue
        matched_tag = resolve_model_tag(req_model, installed)
        if not matched_tag:
            results.append({"model": req_model, "status": "not_installed", "examples_count": 0})
            continue
        results.append(
            evaluate_target(
                matched_tag,
                examples,
                registry,
                tier0_only=False,
                ollama_url=resolved_url,
                model_name=matched_tag,
                use_fewshot=not args.no_fewshot,
                leave_one_out=not args.allow_self_fewshot,
            )
        )

    qlora_count = 0
    if args.export_qlora:
        qlora_count = export_qlora_jsonl(examples, Path(args.export_qlora))

    report = {
        "schema_version": "1.0.0",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "ollama_url": resolved_url or "",
        "gold_dataset": str(gold_path),
        "examples_count": len(examples),
        "fewshot_enabled": not args.no_fewshot,
        "leave_one_out": not args.allow_self_fewshot,
        "qlora_exported_count": qlora_count,
        "results": results,
    }

    report_path = Path(args.out_report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"[BENCHMARK] Examples={len(examples)} | Ollama={resolved_url or 'OFFLINE'} | QLoRA={qlora_count}")
    for r in results:
        if r["status"] != "evaluated":
            print(f"  {r['model']:<28} status={r['status']}")
        else:
            print(
                f"  {r['model']:<28} F1={r['f1']:.3f} P={r['precision']:.3f} R={r['recall']:.3f} "
                f"forb={r['forbidden_hits']} audit={r['audit_pass_rate']:.2f} lat={r['avg_latency_s']:.2f}s"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
