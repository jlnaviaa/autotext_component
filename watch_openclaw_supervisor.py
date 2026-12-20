#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
watch_openclaw_supervisor.py — Vigía Supervisor Determinista Tier 0 (0 Tokens Cloud)
para monitorear el trabajo real de OpenClaw (:18799) sobre /root/.openclaw/workspace/catalogs/
y el estado de inferencia activa en LEGION (:11434).

Modos:
  --once       : Inspección instantánea (detecta si OpenClaw está activo o IDLE, muestra diffs reales en disco y audita).
  --wait       : Espera hasta que cualquier turno activo de OpenClaw hacia :11434 termine (IDLE) y audita el resultado.
  --auto-sync  : Si hay cambios válidos con 0 violaciones, sincroniza automáticamente hacia AutoText v14.
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR))

from audit_catalogs_md import audit_file, generate_openclaw_index, resolve_openclaw_workspace
from infer_vars_medgemma2 import resolve_ollama_url_for_inference


def check_ollama_and_openclaw_activity(nas_ip: str = "192.168.0.21", port: int = 11434) -> dict[str, object]:
    """Verifica si Ollama (:11434 en LEGION o local) está en línea y si hay inferencia activa desde OpenClaw."""
    ollama_url = resolve_ollama_url_for_inference()
    ollama_online = bool(ollama_url)
    loaded_models: list[str] = []
    if ollama_url:
        try:
            with urllib.request.urlopen(f"{ollama_url}/api/ps", timeout=2.5) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    loaded_models = [m.get("name", "") for m in data.get("models", [])]
        except Exception:
            pass

    # Comprobar conexiones TCP ESTABLISHED al puerto 11434 desde el NAS (solo aplica ejecutando en LEGION)
    active_nas_inference = False
    if ollama_url and ("127.0.0.1" in ollama_url or "localhost" in ollama_url):
        try:
            proc = subprocess.run(
                ["netstat", "-an"],
                capture_output=True,
                text=True,
                encoding="cp850",
                errors="replace",
                timeout=4,
                check=False,
            )
            for ln in (proc.stdout or "").splitlines():
                if f":{port}" in ln and "ESTABLISHED" in ln and nas_ip in ln:
                    active_nas_inference = True
                    break
        except Exception:
            pass

    if not ollama_online:
        state_txt = "OFFLINE (LEGION :11434 apagado — modo fallback Tier 0 disponible)"
    elif active_nas_inference:
        state_txt = f"WORKING (Inferencia activa desde OpenClaw en {ollama_url})"
    else:
        state_txt = f"IDLE (En línea en {ollama_url})"

    return {
        "ollama_online": ollama_online,
        "ollama_url": ollama_url or "",
        "loaded_models": loaded_models,
        "openclaw_busy": active_nas_inference,
        "state": state_txt,
    }


def snapshot_openclaw_vs_baseline(oc_ws: Path, baseline_cat_dir: Path) -> dict[str, object]:
    oc_cat = oc_ws / "catalogs"
    oc_files = sorted(f for f in oc_cat.rglob("*.md") if not f.name.startswith("_"))

    diffs: list[dict[str, object]] = []
    failures: list[dict[str, object]] = []
    pending_medgemma2: list[str] = []

    for f in oc_files:
        rel = str(f.relative_to(oc_cat)).replace("\\", "/")
        raw_bytes = f.read_bytes()
        sha = hashlib.sha256(raw_bytes).hexdigest()[:12]
        mtime = datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")

        res = audit_file(f, base_dir=oc_ws)
        if res.get("vars_inference") in {"tier0_pending", "auto"}:
            pending_medgemma2.append(rel)
        if not res["passed"]:
            failures.append(res)

        base_f = baseline_cat_dir / rel
        oc_txt = raw_bytes.decode("utf-8", errors="replace").replace("\r\n", "\n")
        base_txt = (
            base_f.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
            if base_f.exists()
            else ""
        )
        if oc_txt != base_txt:
            diff_lines = list(
                difflib.unified_diff(
                    base_txt.splitlines(),
                    oc_txt.splitlines(),
                    fromfile=f"baseline/{rel}",
                    tofile=f"openclaw/{rel}",
                    lineterm="",
                )
            )
            diffs.append({
                "file": rel,
                "mtime": mtime,
                "sha256": sha,
                "passed_audit": res["passed"],
                "diff_preview": diff_lines[:30],
            })

    return {
        "total_files": len(oc_files),
        "modified_count": len(diffs),
        "failed_audit_count": len(failures),
        "pending_medgemma2_count": len(pending_medgemma2),
        "pending_medgemma2_files": pending_medgemma2,
        "modified_files": diffs,
        "failures": failures,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Vigía Supervisor Tier 0 para OpenClaw -> AutoText v14")
    parser.add_argument("--once", action="store_true", help="Ejecutar inspección instantánea y salir")
    parser.add_argument("--wait", action="store_true", help="Esperar hasta que OpenClaw quede IDLE")
    parser.add_argument("--timeout", type=int, default=240, help="Tiempo máximo de espera en --wait (segundos)")
    parser.add_argument("--auto-sync", action="store_true", help="Sincronizar automáticamente cambios válidos a AutoText v14")
    args = parser.parse_args()

    oc_ws = resolve_openclaw_workspace()
    if not oc_ws or not (oc_ws / "catalogs").exists():
        print("[ERROR] No se encontró Agent/OpenClaw/catalogs en el NAS.")
        return 1

    baseline_dir = ROOT_DIR / "templates" / "catalogs"
    act = check_ollama_and_openclaw_activity()

    if args.wait and act["openclaw_busy"]:
        print(f"[SUPERVISOR] Detectada inferencia en curso desde OpenClaw; esperando finalización (máx {args.timeout}s)...")
        deadline = time.time() + args.timeout
        while time.time() < deadline:
            time.sleep(4)
            act = check_ollama_and_openclaw_activity()
            if not act["openclaw_busy"]:
                break

    generate_openclaw_index(oc_ws)
    snap = snapshot_openclaw_vs_baseline(oc_ws, baseline_dir)

    print("======================================================================")
    print("  REPORTE DE SUPERVISIÓN AGY — ESTADO DE OPENCLAW Y CATÁLOGOS .MD")
    print("======================================================================")
    print(f"  - Estado OpenClaw / Ollama : {act['state']}")
    print(f"  - Modelos en VRAM/RAM      : {', '.join(act['loaded_models']) or '(ninguno cargado)'}")
    print(f"  - Ficheros auditados       : {snap['total_files']} (Fallidos: {snap['failed_audit_count']})")
    print(f"  - Cola MedGemma 2 pendiente: {snap['pending_medgemma2_count']} (ejecutar: python .\\infer_vars_medgemma2.py --refine-pending)")
    print(f"  - Cambios nuevos en disco  : {snap['modified_count']} respecto a AutoText v14")
    print("----------------------------------------------------------------------")

    for mod in snap["modified_files"]:
        status_tag = "PASS" if mod["passed_audit"] else "FAIL"
        print(f"  [MODIFICADO - {status_tag}] {mod['file']} ({mod['mtime']}):")
        for dln in mod["diff_preview"]:
            print(f"    {dln}")

    for fail in snap["failures"]:
        print(f"  [VIOLACIÓN] {fail['file']}:")
        for v in fail["violations"]:
            print(f"    - [{v['type']}] ({v['loc']}) {v['detail']}")

    if args.auto_sync and snap["modified_count"] > 0 and snap["failed_audit_count"] == 0:
        build_script = ROOT_DIR / "build_modular.py"
        out_data = ROOT_DIR / "app" / "public" / "data"
        cmd = [sys.executable, str(build_script), "--sync-from-openclaw"]
        if out_data.parent.exists():
            cmd.extend(["--out-dir", str(out_data)])
        subprocess.run(cmd, check=False)

    return 1 if snap["failed_audit_count"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
