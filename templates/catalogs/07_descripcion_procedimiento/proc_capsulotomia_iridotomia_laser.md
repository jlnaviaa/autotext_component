---
id: proc_capsulotomia_iridotomia_laser
catalog: 07_descripcion_procedimiento
title: "Nota de procedimiento — Capsulotomía o iridotomía con láser YAG"
category: A
group: "Procedimientos láser"
vars:
  - {"id":"modalidad_laser","label":"Procedimiento realizado","type":"select","defaultValue":"Capsulotomía posterior con láser YAG","options":["Capsulotomía posterior con láser YAG","Iridotomía periférica con láser YAG","Iridoplastia periférica con láser"]}
  - {"id":"ojo_intervenido","label":"Ojo","type":"select","defaultValue":"ojo derecho","options":["ojo derecho","ojo izquierdo","ambos ojos"]}
  - {"id":"energia_laser","label":"Energía por pulso","type":"text","defaultValue":"1.6 mJ"}
  - {"id":"numero_disparos","label":"Número de disparos","type":"text","defaultValue":"18 disparos"}
  - {"id":"resultado_laser","label":"Resultado inmediato","type":"combobox","defaultValue":"eje visual central libre y transparente sin marcas en el LIO","options":["eje visual central libre y transparente sin marcas en el LIO","iridotomía permeable con paso franco de humor acuoso y pigmento desde cámara posterior","contracción estromal periférica con ampliación del ángulo camerular"]}
siteSection: procedimientos
source: google_sites
---
Nota de procedimiento — {{modalidad_laser}} ({{ojo_intervenido}}):
Previa instilación de anestesia tópica y colocación de lente de contacto específico en {{ojo_intervenido}}, se aplican {{numero_disparos}} con energía de {{energia_laser}}, logrando {{resultado_laser}}. Procedimiento bien tolerado y sin complicaciones inmediatas.
