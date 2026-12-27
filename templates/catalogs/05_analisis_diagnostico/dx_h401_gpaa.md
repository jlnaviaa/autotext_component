---
id: dx_h401_gpaa
catalog: 05_analisis_diagnostico
title: "Diagnóstico y análisis — H401 Glaucoma primario de ángulo abierto"
category: A
group: "Glaucoma"
vars:
  - {"id":"ojo","label":"Lateralidad","type":"select","defaultValue":"ambos ojos","options":["ojo derecho","ojo izquierdo","ambos ojos"]}
  - {"id":"conducta_gpaa","label":"Conducta clínica","type":"select","defaultValue":"Paciente con historia de glaucoma en tratamiento con control adecuado de la presión intraocular. Continúa igual tratamiento.","options":["Paciente con historia de glaucoma en tratamiento con control adecuado de la presión intraocular. Continúa igual tratamiento.","La trabeculoplastia láser es un procedimiento láser (no es cirugía) que busca aumentar el flujo de salida del humor acuoso (líquido intraocular) para reducir la presión intraocular y detener el empeoramiento del glaucoma. Este láser se aplica sobre el ángulo camerular.","Paciente sin control adecuado de la presión intraocular por lo que se decide la realización de cirugía filtrante para preservar la función visual residual del paciente."]}
siteSection: consulta_patologia
source: google_sites
---
Impresión diagnóstica: H401 Glaucoma primario de ángulo abierto en {{ojo}}.

Análisis y plan: {{conducta_gpaa}}
