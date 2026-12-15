---
id: rx_constructor_parametrizado
catalog: 08_formulacion_medica
title: "Constructor interactivo de fórmula médica parametrizada"
category: B
group: "Constructor de fórmula"
renderer: prescription
vars:
  - {"id":"nombre_medicamento","label":"Medicamento","type":"combobox","defaultValue":"Hialuronato de sodio","options":["Hialuronato de sodio","Carboximetilcelulosa","Moxifloxacino","Prednisolona","Nepafenaco","Timolol","Latanoprost"]}
  - {"id":"concentracion","label":"Concentración","type":"combobox","defaultValue":"0.4 %","options":["0.4 %","0.5 %","1 %","0.1 %","0.005 %"]}
  - {"id":"forma_farmaceutica","label":"Forma","type":"select","defaultValue":"solución oftálmica","options":["solución oftálmica","suspensión oftálmica","gel oftálmico","ungüento oftálmico","tableta"]}
  - {"id":"presentacion","label":"Presentación","type":"select","defaultValue":"frasco gotero","options":["frasco gotero","vial","tubo","caja"]}
  - {"id":"cantidad","label":"Cantidad","type":"number","defaultValue":"1"}
  - {"id":"dosis","label":"Dosis","type":"text","defaultValue":"Aplicar 1 gota"}
  - {"id":"frecuencia","label":"Cada","type":"number","defaultValue":"6"}
  - {"id":"tipo_frecuencia","label":"Unidad","type":"select","defaultValue":"horas","options":["horas","día","días"]}
  - {"id":"via_ojo","label":"Vía / ojo","type":"select","defaultValue":"en ambos ojos","options":["en ambos ojos","en ojo derecho","en ojo izquierdo","en ojo operado","vía oral"]}
  - {"id":"duracion","label":"Duración","type":"combobox","defaultValue":"durante 3 meses","options":["durante 7 días","durante 15 días","durante 1 mes","durante 3 meses"]}
  - {"id":"nota_uso","label":"Nota","type":"text","defaultValue":"Espaciar 10 minutos si coinciden colirios."}
siteSection: consulta_medicamentos
source: google_sites
---
{{nombre_medicamento}} {{concentracion}}, {{forma_farmaceutica}}, {{presentacion}}, cantidad {{cantidad}}. {{dosis}} cada {{frecuencia}} {{tipo_frecuencia}} {{via_ojo}} {{duracion}}. {{nota_uso}}
