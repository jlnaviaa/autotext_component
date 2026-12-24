---
id: control_posoperatorio_sede
catalog: 13_interconsulta_remision_control
title: "Cita de control posoperatorio y sede de atención"
category: C
group: "Control y seguimiento"
vars:
  - {"id":"control_dia","label":"Día de control (DD)","type":"text","defaultValue":"25"}
  - {"id":"control_mes","label":"Mes de control (MM)","type":"select","defaultValue":"diciembre","options":["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"]}
  - {"id":"control_anio","label":"Año de control (AAAA)","type":"text","defaultValue":"2026"}
  - {"id":"control_hora","label":"Hora de control (opcional)","type":"text","defaultValue":"8:00 a. m."}
  - {"id":"sede_control","label":"Sede de control","type":"select","defaultValue":"Centro Profesional Edificio Vida (Edificio de Colores), torre 1, consultorio 1122; calle 5D # 38A-35, Santiago de Cali, Valle del Cauca.","options":["Centro Profesional Edificio Vida (Edificio de Colores), torre 1, consultorio 1122; calle 5D # 38A-35, Santiago de Cali, Valle del Cauca.","Clínica Nuestra Señora del Palmar, consultorio 104; calle 31 # 31-63, Palmira, Valle del Cauca (WhatsApp 316 4499355 / Cel. 304 2502027)."]}
---
Próximo control por oftalmología: {{control_dia}} de {{control_mes}} de {{control_anio}} a las {{control_hora}}.
Sede de atención: {{sede_control}}
