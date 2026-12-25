---
id: proc_excimer_lasik_prk
catalog: 07_descripcion_procedimiento
title: "Descripción quirúrgica — Cirugía refractiva con láser excímer (LASIK / PRK)"
category: A
group: "Cirugía refractiva"
siteSection: procedimientos
source: google_sites
vars:
  - {"id":"tecnica_excimer","label":"Técnica refractiva","type":"select","defaultValue":"LASIK","options":["LASIK","PRK","femto-LASIK"]}
  - {"id":"ojo","label":"Ojo","type":"select","defaultValue":"ambos ojos","options":["ambos ojos","ojo derecho","ojo izquierdo"]}
  - {"id":"zona_optica_mm","label":"Zona óptica","type":"text","defaultValue":"6.5 mm"}
  - {"id":"ablacion_micras","label":"Profundidad de ablación","type":"text","defaultValue":"58 micras"}
  - {"id":"lecho_residual_micras","label":"Lecho estromal residual","type":"text","defaultValue":"340 micras"}
  - {"id":"mitomicina_c","label":"Adyuvante intraoperatorio","type":"select","defaultValue":"no aplica","options":["no aplica","mitomicina C al 0.02 % durante 20 segundos con lavado abundante con BSS","mitomicina C al 0.02 % durante 30 segundos con lavado abundante con BSS"]}
---
Descripción quirúrgica — Cirugía refractiva con láser excímer ({{tecnica_excimer}} en {{ojo}}):
Previa asepsia y antisepsia, campos estériles, blefarostato y anestesia tópica en {{ojo}}, se prepara la superficie corneal según técnica {{tecnica_excimer}} y se realiza fotoablación con láser excímer centrada sobre eje visual con zona óptica de {{zona_optica_mm}}, profundidad de ablación de {{ablacion_micras}} y lecho estromal residual estimado de {{lecho_residual_micras}}. Uso intraoperatorio de adyuvante: {{mitomicina_c}}. Lavado de interfase o lecho con BSS, verificación de alineación corneal y protección ocular final. Procedimiento ambulatorio bien tolerado y sin complicaciones inmediatas.
