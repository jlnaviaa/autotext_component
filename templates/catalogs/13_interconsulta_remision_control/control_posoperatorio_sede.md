---
id: control_posoperatorio_sede
catalog: 13_interconsulta_remision_control
title: "Cita de control posoperatorio y sede de atención"
category: C
group: "Control y seguimiento"
vars:
  - {"id":"control_fecha","label":"Fecha de control","type":"date","defaultValue":"hoy"}
  - {"id":"control_hora","label":"Hora de control","type":"time","defaultValue":"08:00"}
  - {"id":"sede_control","label":"Sede de control","type":"select","defaultValue":"Centro Profesional Edificio Vida (Edificio de Colores), torre 1, consultorio 1122; calle 5D # 38A-35, Santiago de Cali, Valle del Cauca.","options":["Centro Profesional Edificio Vida (Edificio de Colores), torre 1, consultorio 1122; calle 5D # 38A-35, Santiago de Cali, Valle del Cauca.","Clínica Nuestra Señora del Palmar, consultorio 104; calle 31 # 31-63, Palmira, Valle del Cauca (WhatsApp 316 4499355 / Cel. 304 2502027)."]}
---
Próximo control por oftalmología: {{control_fecha}} a las {{control_hora}}.
Sede de atención: {{sede_control}}
