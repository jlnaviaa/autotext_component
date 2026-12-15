---
id: ef_control_posoperatorio
catalog: 03_examen_fisico
title: "Examen físico — Control posoperatorio oftalmológico"
category: A
group: "Posoperatorio"
vars:
  - {"id":"ojo","label":"Ojo evaluado","type":"select","defaultValue":"ojo derecho","options":["ojo derecho","ojo izquierdo","ambos ojos"]}
  - {"id":"av_control","label":"AV de control","type":"text","defaultValue":"20/25"}
  - {"id":"hallazgo_segmento","label":"Hallazgo principal en biomicroscopía","type":"select","defaultValue":"LIO en cámara posterior centrado, sin células en cámara anterior","options":["LIO en cámara posterior centrado, sin células en cámara anterior","injerto conjuntival adherido y lecho donante normal","ampolla filtrante formada, cámara anterior amplia y limpia"]}
  - {"id":"nota_pio","label":"Registro de PIO","type":"select","defaultValue":"No se toma PIO por posoperatorio mediato.","options":["No se toma PIO por posoperatorio mediato.","PIO normal a la tonometría de control."]}
siteSection: consulta_postoperatorio
source: google_sites
---
Examen oftalmológico en {{ojo}}:
- Agudeza visual (AV): {{av_control}}.
- Biomicroscopía: conjuntiva tranquila, córnea transparente, cámara anterior amplia y limpia, iris normal; {{hallazgo_segmento}}.
- Fondo de ojo: retina adherida y vítreo transparente; sin otros detalles valorables por miosis.
- {{nota_pio}}
