---
id: dx_h402_gpac
catalog: 05_analisis_diagnostico
title: "Diagnóstico y análisis — H402 Glaucoma crónico de ángulo cerrado"
category: A
group: "Glaucoma"
vars:
  - {"id":"ojo","label":"Lateralidad","type":"select","defaultValue":"ambos ojos","options":["ojo derecho","ojo izquierdo","ambos ojos"]}
  - {"id":"conducta_gpac","label":"Conducta clínica","type":"select","defaultValue":"Paciente con control adecuado de la presión intraocular. Se logra PIO meta. Continúa tratamiento.","options":["Paciente con control adecuado de la presión intraocular. Se logra PIO meta. Continúa tratamiento.","Paciente con riesgo de cierre angular por cámara anterior estrecha; se indica la realización prioritaria de iridotomía asistida con láser e iridoplastia asistida con láser para prevenir el cierre angular. La iridotomía es un procedimiento láser (no es cirugía) en el que se realiza una perforación al iris que previene el bloqueo pupilar (glaucoma agudo). La iridoplastia es un procedimiento en el que la parte más periférica del iris se trata con un láser que encoge y reduce el grosor del tejido y previene el cierre angular. Durante o después de estos procedimientos se puede presentar dolor, hemorragia, visión borrosa y aumento de la presión intraocular, generalmente de forma transitoria; el resto de las estructuras del globo ocular no son modificadas.","Paciente sin control adecuado de la presión intraocular con pérdida del campo visual y alto riesgo de empeoramiento de la enfermedad; por tanto, se indica cirugía filtrante."]}
siteSection: consulta_patologia
source: google_sites
---
Impresión diagnóstica: H402 Glaucoma crónico de ángulo cerrado en {{ojo}}.

Análisis y plan: {{conducta_gpac}}
