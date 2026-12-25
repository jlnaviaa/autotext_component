---
id: rx_esquema_poslaser
catalog: 08_formulacion_medica
title: "Esquema farmacológico — Posterior a procedimiento láser (YAG / SLT)"
category: B
group: "Procedimientos láser"
vars:
  - {"id":"ojo","label":"Ojo","type":"select","defaultValue":"ojo derecho","options":["ojo derecho","ojo izquierdo","ambos ojos"]}
  - {"id":"medicamento_poslaser","label":"Medicamento tópico","type":"combobox","defaultValue":"CORTIOFTAL (prednisolona 1% suspensión oftálmica)","options":["CORTIOFTAL (prednisolona 1% suspensión oftálmica)","NEPAOFTAL (nepafenaco 0.1% suspensión oftálmica)","Prednisolona acetato 1 % suspensión oftálmica","Brimonidina 0.2 % solución oftálmica"]}
  - {"id":"frecuencia_poslaser","label":"Frecuencia","type":"select","defaultValue":"cada 6 horas","options":["cada 6 horas","cada 8 horas","cada 12 horas"]}
  - {"id":"duracion_poslaser","label":"Duración","type":"select","defaultValue":"7 días","options":["5 días","7 días","10 días","15 días"]}
siteSection: consulta_medicamentos
source: google_sites
---
Formulación médica posláser ({{ojo}}):
1. {{medicamento_poslaser}} — Cantidad: un (1) frasco. Aplicar una (1) gota {{frecuencia_poslaser}} en {{ojo}} durante {{duracion_poslaser}}.
