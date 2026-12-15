# AutoText Component (v14)

Compositor clínico oftalmológico modular (**React 19 + TypeScript + Vite + PWA Offline**), desacoplado de AutoText v13 como fuente única de verdad para los **14 catálogos clínicos `.md`**, variables interactivas `{{variable}}`, filtro rápido por las 9 secciones de Google Sites, impresión Carta con marca de agua (`Plantilla_Verum.svg`) y curación local con **OpenClaw + MedGemma 2**.

## Despliegue en Vivo (GitHub Pages)
- **URL:** `https://jlnaviaa.github.io/autotext_component/`
- **CI/CD:** Despliegue automático en cada push a `main` mediante [`.github/workflows/deploy-pages.yml`](.github/workflows/deploy-pages.yml).

## Arquitectura Modular
- `templates/catalogs/01..14/`: Fichas clínicas `.md` depuradas (86 fichas importadas de Google Sites + 14 fichas funcionales base en catálogos sin página propia en Sites), con frontmatter YAML y correspondencia 1:1 de `{{variables}}`.
- `build_modular.py --v14-only`: Compila `catalogs_v14.json`, `politica_datos_personales.json`, `sitios_trabajo.json` y `marca_agua/Plantilla_Verum.svg` hacia `app/public/data/`.
- `audit_catalogs_md.py --strict`: Auditor determinista Tier 0 (0 tokens cloud) de formato "Tipo oración", nomenclatura oftalmológica en MAYÚSCULAS (`OD`, `OI`, `PIO`, `LIO`, `CIE-10`), pureza por catálogo y política de datos personales.
- `curate_catalogs_openclaw.py`: Curador local conectado a `LEGION:11434` (prioridad: `medgemma2-oftalmo`, fallback: `qwen2.5:14b` / `corrector-es`).
- `app/`: Interfaz React 19 + PWA offline con grilla 2 columnas OD/OI, Omnibox en 1 paso y combobox LIO editable.

## Comandos Rápidos (Desarrollo Local)

```powershell
# 1. Auditar catálogos (Tier 0, 0 tokens)
python .\audit_catalogs_md.py --strict --summary-json

# 2. Compilar datos v14 y ejecutar interfaz en desarrollo
cd app
npm install
npm run dev

# 3. Compilar PWA de producción y correr pruebas unitarias
npm run typecheck
npm test
npm run build

# 4. Validación de calidad y seguridad (Gauntlet 0 tokens)
powershell -ExecutionPolicy Bypass -File .\test-quality.ps1
```

## Repositorios Sincronizados
- **Gitea local (NAS):** `ssh://git@NAS-760025.local:2222/jlnaviaa/autotext_component.git`
- **GitHub (Pages):** `https://github.com/jlnaviaa/autotext_component.git`
