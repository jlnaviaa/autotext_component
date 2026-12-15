---
id: orden_oct_macula_nervio
catalog: 04_paraclinicos
title: "Solicitud de OCT macular y de nervio óptico (RNFL / células ganglionares)"
category: A
group: "Órdenes diagnósticas"
vars:
  - {"id":"protocolo_oct","label":"Protocolo de OCT","type":"select","defaultValue":"nervio óptico (RNFL) y complejo de células ganglionares maculares","options":["nervio óptico (RNFL) y complejo de células ganglionares maculares","mácula de alta definición (cubo macular y cortes radiales)","segmento anterior y ángulo camerular","angiografía por tomografía de coherencia óptica (OCTA) macular"]}
  - {"id":"lateralidad","label":"Lateralidad","type":"select","defaultValue":"ambos ojos","options":["ojo derecho","ojo izquierdo","ambos ojos"]}
---
Solicitud de paraclínicos: Se ordena tomografía de coherencia óptica (OCT) de {{protocolo_oct}} en {{lateralidad}}.
