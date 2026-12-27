---
id: dx_h001_chalazion
catalog: 05_analisis_diagnostico
title: "Diagnóstico y análisis — H001 Chalazión"
category: A
group: "Párpados"
vars:
  - {"id":"ojo","label":"Lateralidad","type":"select","defaultValue":"ambos ojos","options":["ojo derecho","ojo izquierdo","ambos ojos"]}
  - {"id":"conducta_chalazion","label":"Conducta clínica","type":"select","defaultValue":"Se indica aseo palpebral, calor húmedo y seco dos o tres veces a la semana en párpados de ambos ojos.","options":["Se indica aseo palpebral, calor húmedo y seco dos o tres veces a la semana en párpados de ambos ojos.","Paciente con cuadro de chalazión persistente. Se indica realización de drenaje y resección de chalazión bajo anestesia local. Se explica que la cirugía consiste en resecar la lesión. Los riesgos relacionados a este procedimiento consisten en infección, hemorragia y reaparición de la masa. En los casos que la lesión reaparezca es indispensable realizar un estudio histopatológico de la lesión para determinar si es una lesión tumoral."]}
  - {"id":"tiempo_control","label":"Cita de control","type":"text","defaultValue":"1 mes"}
siteSection: consulta_patologia
source: google_sites
---
Impresión diagnóstica: H001 Chalazión en {{ojo}}.

Análisis y plan: {{conducta_chalazion}} Cita oftalmología por consulta externa en {{tiempo_control}}.
