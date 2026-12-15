#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
autotext_ops.py — Herramienta Tier 0 (0 Tokens) para OpenClaw y CLI local.
Permite validar, compilar, crear checkpoints (git commit) y publicar (git push)
a Gitea (origin) y GitHub (github) de forma determinista y segura dentro de Autotext.
"""

import argparse
import json
import py_compile
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WEB_DIR = ROOT / "web"


def run_cmd(cmd: list[str], cwd: Path = ROOT, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True, check=check)


def validate_zero_token() -> int:
    errors = []
    warnings = []

    # 1. Compilacion estatica de scripts Python
    for py_file in sorted(ROOT.glob("*.py")):
        try:
            py_compile.compile(str(py_file), doraise=True)
        except py_compile.PyCompileError as exc:
            errors.append(f"Python syntax error en {py_file.name}: {exc}")

    # 2. Validar JSONs del proyecto
    json_files = list(ROOT.glob("*.json")) + list(WEB_DIR.glob("*.json"))
    for jf in sorted(json_files):
        try:
            json.loads(jf.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"JSON invalido en {jf.relative_to(ROOT)}: {exc}")

    # 3. Validar web/sitios_trabajo.json y web/politica_datos_personales.json
    sitios_path = WEB_DIR / "sitios_trabajo.json"
    if not sitios_path.exists():
        errors.append("Falta web/sitios_trabajo.json")
    else:
        data = json.loads(sitios_path.read_text(encoding="utf-8"))
        if not data.get("sitios"):
            errors.append("web/sitios_trabajo.json no contiene sitios.")

    # 4. Verificar que NINGUN HTML en web/ muestre el panel de edicion de plantilla o variables
    for html_file in sorted(WEB_DIR.glob("*.html")):
        content = html_file.read_text(encoding="utf-8", errors="ignore")
        if "<!-- COLUMNA 1: CONFIGURACIÓN" in content or 'id="save-app-btn"' in content:
            errors.append(f"{html_file.relative_to(ROOT)} expone panel de edicion de plantilla.")

    # 5. Verificar que los consentimientos informados en web/ NO contengan datos personales
    personal_pat = re.compile(r"\{\{\s*(nombre_paciente|documento_paciente)\s*\}\}", re.IGNORECASE)
    for html_file in sorted(WEB_DIR.glob("CONSENTIMIENTO_*.html")):
        content = html_file.read_text(encoding="utf-8", errors="ignore")
        if personal_pat.search(content):
            warnings.append(
                f"{html_file.relative_to(ROOT)} aun contiene variables de datos personales (Categoria A requiere sin datos)."
            )

    print(f"[VALIDATE] Directorio: {ROOT}")
    print(f"[VALIDATE] Errores: {len(errors)} | Advertencias: {len(warnings)}")
    for w in warnings:
        print(f"  [WARN] {w}")
    for e in errors:
        print(f"  [ERR]  {e}")
    return 1 if errors else 0


def cmd_status() -> int:
    print(f"[REPO] {ROOT}")
    r_branch = run_cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"])
    print(f"[BRANCH] {r_branch.stdout.strip()}")
    r_rem = run_cmd(["git", "remote", "-v"])
    print("[REMOTES]")
    for line in r_rem.stdout.strip().splitlines():
        print(f"  {line}")
    r_st = run_cmd(["git", "status", "--short"])
    changes = r_st.stdout.strip()
    print(f"[CHANGES]\n{changes if changes else '  (limpio)'}")
    return 0


def cmd_checkpoint(message: str, skip_build: bool = False) -> int:
    if not message.strip():
        print("[ERR] Debes indicar un mensaje de commit con --checkpoint \"<mensaje>\".")
        return 1

    if not skip_build:
        print("[1/3] Ejecutando build_autotext.py...")
        r_build = run_cmd([sys.executable, str(ROOT / "build_autotext.py")])
        if r_build.stdout:
            print(r_build.stdout.strip())
        if r_build.returncode != 0:
            print(r_build.stderr.strip())
            return r_build.returncode

    print("[2/3] Validacion estatica 0 tokens...")
    if validate_zero_token() != 0:
        print("[ERR] Checkpoint abortado por errores de validacion.")
        return 1

    print("[3/3] Creando git commit (checkpoint local)...")
    run_cmd(["git", "add", "-A"])
    r_diff = run_cmd(["git", "diff", "--cached", "--quiet"])
    if r_diff.returncode == 0:
        print("[INFO] No hay cambios nuevos para commitear.")
        return 0

    r_commit = run_cmd(["git", "commit", "-m", message])
    print(r_commit.stdout.strip())
    if r_commit.returncode != 0:
        print(r_commit.stderr.strip())
        return r_commit.returncode
    print("[OK] Checkpoint (commit) creado. Usa --publish para subir a Gitea y GitHub.")
    return 0


def cmd_publish(remote_opt: str) -> int:
    if validate_zero_token() != 0:
        print("[ERR] Publicacion abortada por errores de validacion.")
        return 1

    r_branch = run_cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"])
    branch = r_branch.stdout.strip() or "main"

    targets = []
    if remote_opt in ("both", "gitea"):
        targets.append(("origin", "Gitea"))
    if remote_opt in ("both", "github"):
        targets.append(("github", "GitHub"))

    exit_code = 0
    for remote_name, label in targets:
        print(f"[PUSH] Subiendo rama '{branch}' a {label} ({remote_name})...")
        r_push = run_cmd(["git", "push", remote_name, branch])
        if r_push.stdout:
            print(r_push.stdout.strip())
        if r_push.stderr:
            print(r_push.stderr.strip())
        if r_push.returncode != 0:
            print(f"[ERR] Fallo push hacia {label} ({remote_name}).")
            exit_code = r_push.returncode
        else:
            print(f"[OK] Publicado en {label} ({remote_name}).")
    return exit_code


def main() -> int:
    parser = argparse.ArgumentParser(description="Operaciones Tier 0 de AutoText para OpenClaw.")
    parser.add_argument("--status", action="store_true", help="Muestra estado git y remotos.")
    parser.add_argument("--validate", action="store_true", help="Ejecuta validacion 0 tokens.")
    parser.add_argument("--checkpoint", metavar="MSG", help="Compila, valida y hace git commit.")
    parser.add_argument("--skip-build", action="store_true", help="Omite build_autotext.py en checkpoint.")
    parser.add_argument("--publish", action="store_true", help="Hace git push a Gitea y/o GitHub.")
    parser.add_argument(
        "--remote",
        choices=["both", "gitea", "github"],
        default="both",
        help="Destino de --publish (default: both).",
    )
    args = parser.parse_args()

    if args.status:
        return cmd_status()
    if args.validate:
        return validate_zero_token()
    if args.checkpoint:
        return cmd_checkpoint(args.checkpoint, skip_build=args.skip_build)
    if args.publish:
        return cmd_publish(args.remote)

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
