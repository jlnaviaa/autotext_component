---
id: proc_capsulotomia_iridotomia_laser
catalog: 07_descripcion_procedimiento
title: "Nota de procedimiento — Capsulotomía o iridotomía con láser YAG"
category: A
group: "Procedimientos láser"
vars:
  - {"id":"modalidad_laser","label":"Procedimiento realizado","type":"select","defaultValue":"Capsulotomía posterior con láser YAG","options":["Capsulotomía posterior con láser YAG","Iridotomía periférica con láser YAG","Vitreolisis con láser YAG","Iridoplastia periférica con láser"]}
  - {"id":"ojo","label":"Ojo","type":"select","defaultValue":"ojo derecho","options":["ojo derecho","ojo izquierdo","ambos ojos"]}
  - {"id":"lente_contacto_laser","label":"Lente de contacto","type":"select","defaultValue":"lente de capsulotomía","options":["lente de capsulotomía","lente de iridotomía","lente de vitreolisis"]}
  - {"id":"energia_mj","label":"Energía por pulso","type":"text","defaultValue":"1.6 mJ"}
  - {"id":"cantidad_disparos","label":"Cantidad de disparos","type":"text","defaultValue":"18 disparos"}
  - {"id":"resultado_laser","label":"Resultado inmediato","type":"combobox","defaultValue":"capsulotomía en raqueta con base inferior dejando eje visual central libre y transparente sin marcas en el LIO","options":["capsulotomía en raqueta con base inferior dejando eje visual central libre y transparente sin marcas en el LIO","iridotomía permeable con paso franco de humor acuoso y pigmento de cámara posterior a cámara anterior","fragmentación y vaporización satisfactoria de la opacidad vítrea sin compromiso lenticular ni retiniano","contracción estromal periférica con ampliación del ángulo camerular"]}
siteSection: procedimientos
source: google_sites
---
Nota de procedimiento — {{modalidad_laser}} ({{ojo}}):
Previa instilación de anestesia tópica y colocación de {{lente_contacto_laser}} en {{ojo}}, se aplican {{cantidad_disparos}} con energía de {{energia_mj}}, logrando {{resultado_laser}}. Procedimiento ambulatorio bien tolerado y sin complicaciones inmediatas.
