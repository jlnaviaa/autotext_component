#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pruebas unitarias deterministas (Tier 0, 0 tokens cloud) para el motor de inferencia
de variables clínicas (`infer_vars_medgemma2.py` + `scripts/build_canonical_vars.py`).
Se ejecutan en HP-ENVY sin requerir LEGION encendido.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import infer_vars_medgemma2 as ivm  # noqa: E402
from audit_catalogs_md import CATALOGS_DIR, parse_frontmatter  # noqa: E402
from scripts.build_canonical_vars import build_canonical_registry  # noqa: E402


class TestInferVarsMedGemma2(unittest.TestCase):
    def test_canonical_registry_generation_readonly(self) -> None:
        reg = build_canonical_registry(CATALOGS_DIR)
        self.assertGreater(reg["scannedFiles"], 0)
        self.assertGreater(reg["uniqueVariables"], 0)
        self.assertIn("ojo", reg["variables"])
        self.assertLessEqual(len(reg["priorityPromptSummary"]), 25)

    def test_tier0_fallback_marks_pending_and_infers_types(self) -> None:
        draft = (
            "Paciente programado para capsulotomía láser YAG en ojo derecho "
            "con energía ___ mJ y ___ disparos. Control en 15 días."
        )
        res = ivm.infer_document(
            body=draft,
            catalog_id="07_descripcion_procedimiento",
            title="Nota de procedimiento — Capsulotomía láser YAG",
            category="A",
            tier0_only=True,
        )
        self.assertEqual(res["varsInference"], "tier0_pending")
        ids = {v["id"]: v for v in res["variables"]}
        self.assertIn("ojo", ids)
        self.assertEqual(ids["ojo"]["type"], "select")
        self.assertIn("energia_mj", ids)
        self.assertEqual(ids["energia_mj"]["type"], "number")
        self.assertIn("cantidad_disparos", ids)
        self.assertEqual(ids["cantidad_disparos"]["type"], "number")
        self.assertIn("seguimiento", ids)
        self.assertEqual(ids["seguimiento"]["type"], "select")

        # Validar que el Markdown renderizado pasa audit_catalogs_md.py con 0 violaciones
        rendered = ivm.render_md_document(
            {
                "id": "proc_yag_test",
                "catalog": "07_descripcion_procedimiento",
                "title": "Nota de procedimiento — Capsulotomía láser YAG",
                "category": "A",
                "vars": res["variables"],
                "varsInference": res["varsInference"],
            },
            res["body"],
        )
        audit = ivm.validate_rendered_markdown(rendered, "proc_yag_test.md", "07_descripcion_procedimiento")
        self.assertTrue(audit["passed"], f"Violaciones inesperadas: {audit['violations']}")

    def test_tier0_bilateral_od_oi_grid_compatibility(self) -> None:
        draft = "Presión intraocular por tonometría de aplanación.\nOD: ___ mmHg.\nOI: ___ mmHg."
        res = ivm.infer_document(
            body=draft,
            catalog_id="03_examen_fisico",
            title="Examen físico — Tonometría",
            category="A",
            tier0_only=True,
        )
        ids = [v["id"] for v in res["variables"]]
        self.assertIn("pio_od", ids)
        self.assertIn("pio_oi", ids)
        self.assertIn("{{pio_od}} mmHg", res["body"])
        self.assertIn("{{pio_oi}} mmHg", res["body"])

    def test_medgemma2_structured_output_mock_and_canonical_alignment(self) -> None:
        fake_slm_response = (
            "Se realiza facoemulsificación en {{ojo}} con implante de LIO {{lente_intraocular}} de {{poder_lio}} D.",
            [
                {"id": "ojo", "label": "Ojo operado", "type": "select", "defaultValue": "Ojo derecho", "options": ["Ojo derecho", "Ojo izquierdo", "Ambos ojos"]},
                {"id": "lente_intraocular", "label": "Lente intraocular (LIO)", "type": "combobox", "defaultValue": "monofocal asférica plegable de una pieza"},
                {"id": "poder_lio", "label": "Poder del LIO (D)", "type": "number", "defaultValue": "21.0"},
                {"id": "variable_no_usada", "label": "Sobrante", "type": "text", "defaultValue": "x"},
            ],
        )

        with (
            mock.patch.object(ivm, "resolve_ollama_url_for_inference", return_value="http://LEGION:11434"),
            mock.patch.object(ivm, "pick_available_model", return_value="medgemma2-oftalmo:latest"),
            mock.patch.object(ivm, "infer_with_medgemma2", return_value=fake_slm_response),
        ):
            res = ivm.infer_document(
                body="Se realiza facoemulsificación en ojo derecho con implante de LIO de 21.0 D.",
                catalog_id="07_descripcion_procedimiento",
                title="Descripción quirúrgica — Facoemulsificación",
                category="A",
            )

        self.assertEqual(res["varsInference"], "medgemma2")
        self.assertEqual(res["model"], "medgemma2-oftalmo:latest")
        ids = {v["id"]: v for v in res["variables"]}
        self.assertEqual(set(ids.keys()), {"ojo", "lente_intraocular", "poder_lio"})
        # Verificar minúscula inline normalizada
        self.assertEqual(ids["ojo"]["defaultValue"], "ojo derecho")
        # Verificar herencia de opciones canónicas en combobox LIO
        self.assertGreaterEqual(len(ids["lente_intraocular"].get("options") or []), 3)

    def test_category_a_blocks_personal_data_variables(self) -> None:
        fake_slm_response = (
            "El paciente {{nombre_paciente}} con documento {{documento_paciente}} autoriza cirugía en {{ojo}}.",
            [
                {"id": "nombre_paciente", "label": "Nombre del paciente", "type": "text", "defaultValue": "Juan Pérez"},
                {"id": "documento_paciente", "label": "Documento", "type": "text", "defaultValue": "123456"},
                {"id": "ojo", "label": "Lateralidad", "type": "select", "defaultValue": "ojo derecho", "options": ["ojo derecho", "ojo izquierdo", "ambos ojos"]},
            ],
        )

        with (
            mock.patch.object(ivm, "resolve_ollama_url_for_inference", return_value="http://LEGION:11434"),
            mock.patch.object(ivm, "pick_available_model", return_value="medgemma2-oftalmo:latest"),
            mock.patch.object(ivm, "infer_with_medgemma2", return_value=fake_slm_response),
        ):
            res = ivm.infer_document(
                body="El paciente autoriza cirugía en ojo derecho.",
                catalog_id="06_consentimiento_informado",
                title="Consentimiento informado — Prueba",
                category="A",
            )

        ids = [v["id"] for v in res["variables"]]
        self.assertEqual(ids, ["ojo"])
        self.assertNotIn("nombre_paciente", res["body"])
        self.assertNotIn("documento_paciente", res["body"])

        rendered = ivm.render_md_document(
            {
                "id": "consentimiento_test",
                "catalog": "06_consentimiento_informado",
                "title": "Consentimiento informado — Prueba",
                "category": "A",
                "vars": res["variables"],
                "varsInference": res["varsInference"],
            },
            res["body"],
        )
        audit = ivm.validate_rendered_markdown(rendered, "consentimiento_test.md", "06_consentimiento_informado")
        self.assertTrue(audit["passed"], f"Violaciones inesperadas: {audit['violations']}")

    def test_infer_file_preserves_metadata_and_refines_pending(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cat_dir = Path(tmpdir) / "05_analisis_diagnostico"
            cat_dir.mkdir(parents=True, exist_ok=True)
            md_file = cat_dir / "dx_prueba.md"
            md_file.write_text(
                "---\n"
                "id: dx_prueba\n"
                "catalog: 05_analisis_diagnostico\n"
                'title: "Diagnóstico — Prueba clínica"\n'
                "category: A\n"
                'group: "Cristalino"\n'
                "vars: []\n"
                "siteSection: consulta_patologia\n"
                "source: google_sites\n"
                "varsInference: auto\n"
                "---\n"
                "Impresión diagnóstica: H250 Catarata evolutiva en ojo derecho. Control en 6 meses.\n",
                encoding="utf-8",
            )

            # Paso 1: sin LEGION -> fallback Tier 0 + tier0_pending
            info1 = ivm.infer_file(md_file, tier0_only=True, dry_run=False, auto_confirm=True)
            self.assertTrue(info1["updated"])
            self.assertTrue(info1["audit_passed"])
            self.assertEqual(info1["varsInference"], "tier0_pending")

            meta1, _body1, err1 = parse_frontmatter(md_file.read_text(encoding="utf-8"), md_file.name)
            self.assertEqual(err1, [])
            self.assertEqual(meta1.get("siteSection"), "consulta_patologia")
            self.assertEqual(meta1.get("source"), "google_sites")
            self.assertEqual(meta1.get("group"), "Cristalino")
            self.assertEqual(meta1.get("varsInference"), "tier0_pending")

            # Paso 2: llega LEGION -> refina a medgemma2 preservando metadatos
            fake_refined = (
                "Impresión diagnóstica: H250 Catarata evolutiva en {{ojo}}. Control en {{seguimiento}}.",
                [
                    {"id": "ojo", "label": "Lateralidad", "type": "select", "defaultValue": "ojo derecho", "options": ["ojo derecho", "ojo izquierdo", "ambos ojos"]},
                    {"id": "seguimiento", "label": "Tiempo de seguimiento", "type": "select", "defaultValue": "6 meses", "options": ["3 meses", "6 meses", "1 año"]},
                ],
            )
            with (
                mock.patch.object(ivm, "resolve_ollama_url_for_inference", return_value="http://LEGION:11434"),
                mock.patch.object(ivm, "pick_available_model", return_value="medgemma2-oftalmo:latest"),
                mock.patch.object(ivm, "infer_with_medgemma2", return_value=fake_refined),
            ):
                info2 = ivm.infer_file(md_file, dry_run=False, auto_confirm=True)

            self.assertTrue(info2["updated"])
            self.assertTrue(info2["audit_passed"])
            self.assertEqual(info2["varsInference"], "medgemma2")
            meta2, _body2, _err2 = parse_frontmatter(md_file.read_text(encoding="utf-8"), md_file.name)
            self.assertEqual(meta2.get("siteSection"), "consulta_patologia")
            self.assertEqual(meta2.get("varsInference"), "medgemma2")

    def test_hl7_fhir_r4_universal_bundle_and_master_sheet_bridge(self) -> None:
        draft = (
            "Impresión diagnóstica: H251 Catarata senil nuclear en ojo derecho. "
            "PIO OD: ___ mmHg. PIO OI: ___ mmHg. "
            "Se programa facoemulsificación con LIO ___ de ___ D."
        )
        res = ivm.infer_document(
            body=draft,
            catalog_id="05_analisis_diagnostico",
            title="Diagnóstico — H251 Catarata senil nuclear",
            category="A",
            tier0_only=True,
        )
        self.assertEqual(res["fhirResourceType"], "Condition")
        self.assertIn("H25.1", res["icd10Codes"])

        bundle = res["fhirBundle"]
        self.assertEqual(bundle["resourceType"], "Bundle")
        self.assertEqual(bundle["type"], "collection")

        resources = [e["resource"] for e in bundle["entry"]]
        res_types = [r["resourceType"] for r in resources]
        self.assertIn("Patient", res_types)
        self.assertIn("Composition", res_types)
        self.assertIn("Condition", res_types)
        self.assertIn("Device", res_types)
        self.assertIn("Observation", res_types)

        # Categoría A: Patient estrictamente anonimizado (ANONYED, sin PII)
        patient = next(r for r in resources if r["resourceType"] == "Patient")
        self.assertEqual(patient["id"], "patient-anonymous")
        self.assertNotIn("name", patient)
        self.assertNotIn("identifier", patient)
        self.assertEqual(patient["meta"]["security"][0]["code"], "ANONYED")

        # Condition con codificación CIE-10 estándar OMS (http://hl7.org/fhir/sid/icd-10)
        cond = next(r for r in resources if r["resourceType"] == "Condition")
        self.assertEqual(cond["code"]["coding"][0]["system"], "http://hl7.org/fhir/sid/icd-10")
        self.assertEqual(cond["code"]["coding"][0]["code"], "H25.1")

        # Device LIO y Observation poder_lio mapeados a Master_Sheet
        dev = next(r for r in resources if r["resourceType"] == "Device")
        self.assertEqual(dev["extension"][0]["valueString"], "Device.implant.type")

        obs_power = next(
            r for r in resources
            if r["resourceType"] == "Observation"
            and r.get("code", {}).get("coding", [{}])[0].get("code") == "79901-5"
        )
        self.assertEqual(obs_power["valueQuantity"]["code"], "diop")
        self.assertEqual(obs_power["extension"][0]["valueString"], "Observation.lensPower")

    def test_select_fewshot_examples_by_catalog_and_fallback(self) -> None:
        exact = ivm.select_fewshot_examples("07_descripcion_procedimiento", max_examples=2)
        self.assertGreaterEqual(len(exact), 1)
        self.assertEqual(exact[0]["catalog"], "07_descripcion_procedimiento")

        fallback = ivm.select_fewshot_examples("99_catalogo_inexistente", max_examples=2)
        self.assertEqual(len(fallback), 2)
        self.assertFalse(fallback[0]["is_negative_control"])
        self.assertTrue(fallback[1]["is_negative_control"])

    def test_alias_map_canonicalizes_legacy_ids_in_postprocess(self) -> None:
        reg = {
            "variables": {},
            "alias_map": {"ojo_intervenido": "ojo", "poder_lente": "poder_lio"},
        }
        body = "Faco en {{ojo_intervenido}} con LIO de {{poder_lente}} D."
        vars_in = [
            {"id": "ojo_intervenido", "label": "Ojo", "type": "select", "defaultValue": "ojo derecho", "options": ["ojo derecho", "ojo izquierdo"]},
            {"id": "poder_lente", "label": "Poder", "type": "number", "defaultValue": "21.0"},
        ]
        out_body, out_vars, notes = ivm.postprocess_inferred_result(
            body, vars_in, "07_descripcion_procedimiento", "A", reg
        )
        self.assertIn("{{ojo}}", out_body)
        self.assertIn("{{poder_lio}}", out_body)
        self.assertNotIn("{{ojo_intervenido}}", out_body)
        self.assertEqual([v["id"] for v in out_vars], ["ojo", "poder_lio"])
        self.assertTrue(any("Alias canónico" in n for n in notes))

    def test_infer_with_medgemma2_injects_fewshot_messages_into_payload(self) -> None:
        captured: list[dict] = []

        class _FakeResp:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self) -> bytes:
                body = json.dumps(
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "body": "Nota en {{ojo}}.",
                                    "variables": [
                                        {
                                            "id": "ojo",
                                            "label": "Ojo",
                                            "type": "select",
                                            "defaultValue": "ojo derecho",
                                            "options": ["ojo derecho", "ojo izquierdo"],
                                        }
                                    ],
                                }
                            )
                        }
                    }
                )
                return body.encode("utf-8")

        def _fake_urlopen(req, timeout=180):
            captured.append(json.loads(req.data.decode("utf-8")))
            return _FakeResp()

        with mock.patch("urllib.request.urlopen", side_effect=_fake_urlopen):
            res_on = ivm.infer_with_medgemma2(
                body="Nota en ojo derecho.",
                catalog_id="07_descripcion_procedimiento",
                title="Prueba fewshot",
                category="A",
                canonical_registry={"priorityPromptSummary": []},
                base_url="http://LEGION:11434",
                model="medgemma2-oftalmo:latest",
                use_fewshot=True,
            )
            res_off = ivm.infer_with_medgemma2(
                body="Nota en ojo derecho.",
                catalog_id="07_descripcion_procedimiento",
                title="Prueba sin fewshot",
                category="A",
                canonical_registry={"priorityPromptSummary": []},
                base_url="http://LEGION:11434",
                model="medgemma2-oftalmo:latest",
                use_fewshot=False,
            )

        self.assertIsNotNone(res_on)
        self.assertIsNotNone(res_off)
        # Con few-shot: system + (user/assistant * N) + user final => > 2 mensajes
        self.assertGreater(len(captured[0]["messages"]), 2)
        self.assertEqual(captured[0]["messages"][1]["role"], "user")
        self.assertEqual(captured[0]["messages"][2]["role"], "assistant")
        # Sin few-shot: solo system + user
        self.assertEqual(len(captured[1]["messages"]), 2)

    def test_record_feedback_updates_prefs_and_optionally_appends_gold(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            md_file = tmp / "ficha_demo.md"
            md_file.write_text(
                "---\n"
                "id: ficha_demo\n"
                "catalog: 08_formulacion_medica\n"
                'title: "Demo feedback"\n'
                "category: B\n"
                "vars:\n"
                '  - {"id":"ojo","label":"Ojo","type":"select","defaultValue":"ojo derecho","options":["ojo derecho","ojo izquierdo"]}\n'
                "---\n"
                "Aplicar en {{ojo}}.\n",
                encoding="utf-8",
            )
            prefs_file = tmp / "prefs.json"
            gold_file = tmp / "gold.jsonl"

            r1 = ivm.record_feedback(
                md_file, prefs_path=prefs_file, gold_path=gold_file, notes="Ajuste 1", append_gold=True
            )
            r2 = ivm.record_feedback(
                md_file, prefs_path=prefs_file, gold_path=gold_file, notes="Ajuste 2", append_gold=True
            )
            self.assertTrue(r1["ok"] and r2["ok"])
            prefs = json.loads(prefs_file.read_text(encoding="utf-8"))
            self.assertEqual(prefs["total_user_improvements_learned"], 2)
            self.assertEqual(len(prefs["feedback_history"]), 2)
            # Deduplicación por id en JSONL
            gold_lines = [ln for ln in gold_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
            self.assertEqual(len(gold_lines), 1)
            self.assertEqual(json.loads(gold_lines[0])["notes"], "Ajuste 2")

    def test_select_fewshot_examples_respects_exclude_ids(self) -> None:
        selected = ivm.select_fewshot_examples(
            "07_descripcion_procedimiento",
            max_examples=2,
            exclude_ids={"gold_cu2_07_proc_faco"},
        )
        self.assertGreaterEqual(len(selected), 1)
        self.assertNotIn("gold_cu2_07_proc_faco", [ex["id"] for ex in selected])

    def test_builtin_lio_fallback_uses_six_approved_options(self) -> None:
        lio = ivm.BUILTIN_CANONICAL_FALLBACK["lente_intraocular"]
        self.assertEqual(lio["defaultValue"], "monofocal")
        self.assertEqual(
            lio["options"],
            [
                "monofocal",
                "monofocal tórico",
                "de visión extendida",
                "de visión extendida tórico",
                "de visión continua",
                "de visión continua tórico",
            ],
        )


if __name__ == "__main__":
    unittest.main()
