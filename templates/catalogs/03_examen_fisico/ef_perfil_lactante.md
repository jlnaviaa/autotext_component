---
id: ef_perfil_lactante
catalog: 03_examen_fisico
title: "Plantilla lactante — Examen oftalmológico"
category: A
group: "Plantillas por edad"
siteSection: consulta_plantillas
source: google_sites
vars:
  - {"id":"av_od","label":"AVSC OD","type":"text","defaultValue":"Fija, sigue y mantiene."}
  - {"id":"av_oi","label":"AVSC OI","type":"text","defaultValue":"Fija, sigue y mantiene."}
  - {"id":"mov_ext","label":"Movimientos extraoculares","type":"text","defaultValue":"Hirschberg centrado. Cover test negativo."}
  - {"id":"ext_od","label":"Examen externo OD","type":"text","defaultValue":"Bordes palpebrales normales. Puntos lagrimales bien. Pestañas normales."}
  - {"id":"ext_oi","label":"Examen externo OI","type":"text","defaultValue":"Bordes palpebrales normales. Puntos lagrimales bien. Pestañas normales."}
  - {"id":"conjuntiva_od","label":"Conjuntiva OD","type":"text","defaultValue":"Conjuntiva sana."}
  - {"id":"conjuntiva_oi","label":"Conjuntiva OI","type":"text","defaultValue":"Conjuntiva sana."}
  - {"id":"cornea_od","label":"Córnea OD","type":"text","defaultValue":"Córnea transparente."}
  - {"id":"cornea_oi","label":"Córnea OI","type":"text","defaultValue":"Córnea transparente."}
  - {"id":"camara_od","label":"Cámara ant. OD","type":"text","defaultValue":"Cámara anterior formada y amplia."}
  - {"id":"camara_oi","label":"Cámara ant. OI","type":"text","defaultValue":"Cámara anterior formada y amplia."}
  - {"id":"iris_od","label":"Iris OD","type":"text","defaultValue":"Iris normal."}
  - {"id":"iris_oi","label":"Iris OI","type":"text","defaultValue":"Iris normal."}
  - {"id":"cris_od","label":"Cristalino OD","type":"text","defaultValue":"Cristalino claro en posición anatómica."}
  - {"id":"cris_oi","label":"Cristalino OI","type":"text","defaultValue":"Cristalino claro en posición anatómica."}
  - {"id":"vitreo_od","label":"Vítreo OD","type":"text","defaultValue":"Vítreo transparente."}
  - {"id":"vitreo_oi","label":"Vítreo OI","type":"text","defaultValue":"Vítreo transparente."}
  - {"id":"retina_od","label":"Retina OD","type":"text","defaultValue":"Retina adherida. Disco de aspecto normal. Vasculatura sana."}
  - {"id":"retina_oi","label":"Retina OI","type":"text","defaultValue":"Retina adherida. Disco de aspecto normal. Vasculatura sana."}
  - {"id":"exc_od","label":"Excavación OD","type":"text","defaultValue":"0.2"}
  - {"id":"exc_oi","label":"Excavación OI","type":"text","defaultValue":"0.2"}
---
Agudeza visual lejos
Sin corrección   Ojo derecho {{av_od}} Ojo izquierdo {{av_oi}}

Movimientos extraoculares
{{mov_ext}}

Examen externo
Ojo derecho. {{ext_od}}
Ojo izquierdo. {{ext_oi}}

Polo anterior
Ojo derecho. {{conjuntiva_od}} {{cornea_od}} {{camara_od}} {{iris_od}} {{cris_od}}
Ojo izquierdo. {{conjuntiva_oi}} {{cornea_oi}} {{camara_oi}} {{iris_oi}} {{cris_oi}}

Polo posterior
Ojo derecho. {{vitreo_od}} {{retina_od}} Excavación {{exc_od}}.
Ojo izquierdo. {{vitreo_oi}} {{retina_oi}} Excavación {{exc_oi}}.

Presión intraocular
No se toma por edad del paciente.
