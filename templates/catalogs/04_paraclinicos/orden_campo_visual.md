---
id: orden_campo_visual
catalog: 04_paraclinicos
title: "Solicitud: Campo visual computarizado (CUPS 950505)"
category: A
group: "Órdenes diagnósticas (CUPS)"
vars:
  - {"id":"ojo","label":"Lateralidad","type":"select","defaultValue":"ambos ojos","options":["ojo derecho","ojo izquierdo","ambos ojos"]}
  - {"id":"estrategia_cv","label":"Estrategia campimétrica","type":"combobox","defaultValue":"umbral blanco-blanco 24-2 SITA Standard","options":["umbral blanco-blanco 24-2 SITA Standard","umbral central 10-2 SITA Standard","umbral 30-2 SITA Fast","campo visual cinético / baja visión"]}
---
Solicitud de paraclínico (CUPS 950505): Estudio de campo visual central o periférico computarizado de {{ojo}}, estrategia {{estrategia_cv}} con estímulo tamaño III.
