---
id: lectura_paraclinicos_aportados
catalog: 04_paraclinicos
title: "Reporte e interpretación clínica de paraclínicos aportados"
category: A
group: "Lectura de resultados"
vars:
  - {"id":"examen_revisado","label":"Estudio evaluado","type":"combobox","defaultValue":"biometría óptica interferométrica","options":["biometría óptica interferométrica","OCT de nervio óptico (RNFL) y células ganglionares","OCT macular","campo visual computarizado 24-2","microscopía especular endotelial","tomografía corneal Pentacam"]}
  - {"id":"hallazgos_paraclinico","label":"Interpretación clínica","type":"textarea","defaultValue":"Buena confiabilidad técnica; parámetros biométricos consistentes entre ambos ojos sin alertas ectásicas."}
---
Lectura de paraclínicos ({{examen_revisado}}): {{hallazgos_paraclinico}}
