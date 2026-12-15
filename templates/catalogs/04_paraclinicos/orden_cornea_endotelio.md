---
id: orden_cornea_endotelio
catalog: 04_paraclinicos
title: "Solicitud de topografía/tomografía corneal y recuento endotelial"
category: A
group: "Órdenes diagnósticas"
vars:
  - {"id":"estudio_corneal","label":"Estudio corneal","type":"select","defaultValue":"tomografía corneal de Scheimpflug (Pentacam) y microscopía especular (recuento endotelial)","options":["tomografía corneal de Scheimpflug (Pentacam) y microscopía especular (recuento endotelial)","microscopía especular para recuento de células endoteliales","topografía corneal computarizada y paquimetría ultrasónica"]}
  - {"id":"lateralidad","label":"Lateralidad","type":"select","defaultValue":"ambos ojos","options":["ojo derecho","ojo izquierdo","ambos ojos"]}
---
Solicitud de paraclínicos: Se ordena {{estudio_corneal}} en {{lateralidad}}.
