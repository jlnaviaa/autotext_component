---
id: dx_h110_pterigion
catalog: 05_analisis_diagnostico
title: "Diagnóstico y análisis — H110 Pterigión"
category: A
group: "Conjuntiva"
vars:
  - {"id":"ojo","label":"Lateralidad","type":"select","defaultValue":"ojo derecho","options":["ojo derecho","ojo izquierdo","ambos ojos"]}
  - {"id":"conducta","label":"Conducta clínica","type":"select","defaultValue":"Paciente con cuadro de pterigión sintomático. Se recomienda protección de factores ambientales que desencadenan ojo seco.","options":["Paciente con cuadro de pterigión sintomático. Se recomienda protección de factores ambientales que desencadenan ojo seco.","Paciente que cursa con cuadro de pterigión sintomático; se indica resección de pterigión con injerto de conjuntiva. El procedimiento consiste en la resección de la lesión de conjuntiva y reconstrucción de la superficie ocular con o sin la aplicación de agentes antimitóticos para reducir la cicatrización hipertrófica de la conjuntiva. Los riesgos de la cirugía consisten en aparición de infección, hemorragia, reaparición de la lesión y riesgos imprevistos como el compromiso de la visión, los músculos extraoculares y la estructura del globo ocular."]}
  - {"id":"tiempo_control","label":"Cita de control","type":"text","defaultValue":"6 meses"}
siteSection: consulta_patologia
source: google_sites
---
Impresión diagnóstica: H110 Pterigión en {{ojo}}.

Plan y análisis: {{conducta}} Cita oftalmología por consulta externa en {{tiempo_control}}.
