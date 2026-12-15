---
id: orden_biometria_lio
catalog: 04_paraclinicos
title: "Solicitud de biometría óptica interferométrica (cálculo de LIO)"
category: A
group: "Órdenes diagnósticas"
vars:
  - {"id":"lateralidad","label":"Lateralidad","type":"select","defaultValue":"ambos ojos","options":["ojo derecho","ojo izquierdo","ambos ojos"]}
  - {"id":"formula_biometria","label":"Fórmula / meta refractiva","type":"combobox","defaultValue":"Barrett Universal II con meta de emetropía","options":["Barrett Universal II con meta de emetropía","Barrett Toric Calculator con queratometría total","SRK/T y Haigis comparadas","Barrett True-K poscirugía refractiva"]}
---
Solicitud de paraclínicos: Se ordena biometría óptica interferométrica de {{lateralidad}} con cálculo de poder de LIO mediante fórmula {{formula_biometria}}.
