---
id: orden_campo_visual
catalog: 04_paraclinicos
title: "Solicitud de campo visual computarizado"
category: A
group: "Órdenes diagnósticas"
vars:
  - {"id":"estrategia_cv","label":"Estrategia campimétrica","type":"combobox","defaultValue":"umbral blanco-blanco 24-2 SITA Standard","options":["umbral blanco-blanco 24-2 SITA Standard","umbral central 10-2 SITA Standard","umbral 30-2 SITA Fast","campo visual cinético / baja visión"]}
  - {"id":"lateralidad","label":"Lateralidad","type":"select","defaultValue":"ambos ojos","options":["ojo derecho","ojo izquierdo","ambos ojos"]}
---
Solicitud de paraclínicos: Se ordena campimetría computarizada estrategia {{estrategia_cv}} de {{lateralidad}} con estímulo tamaño III.
