---
id: rx_hipotensores_glaucoma
catalog: 08_formulacion_medica
title: "Formulación — Hipotensores oculares (manejo médico de glaucoma)"
category: B
group: "Glaucoma"
vars:
  - {"id":"hipotensor_ocular","label":"Hipotensor ocular","type":"combobox","defaultValue":"Latanoprost 0.005 % solución oftálmica (1 gota cada 24 horas a las 21:00)","options":["Latanoprost 0.005 % solución oftálmica (1 gota cada 24 horas a las 21:00)","Timolol 0.5 % solución oftálmica (1 gota cada 12 horas a las 8:00 y 20:00)","Dorzolamida 2 % + timolol 0.5 % solución oftálmica (1 gota cada 12 horas)","Brimonidina 0.2 % solución oftálmica (1 gota cada 12 horas)","Brinzolamida 1 % + timolol 0.5 % suspensión oftálmica (1 gota cada 12 horas)"]}
  - {"id":"lateralidad","label":"Lateralidad","type":"select","defaultValue":"ambos ojos","options":["ojo derecho","ojo izquierdo","ambos ojos"]}
  - {"id":"frascos_glaucoma","label":"Cantidad de frascos","type":"number","defaultValue":"3"}
siteSection: consulta_medicamentos
source: google_sites
---
Fórmula médica crónica: {{hipotensor_ocular}} en {{lateralidad}}, uso continuo durante 3 meses. Cantidad: {{frascos_glaucoma}} frascos.
