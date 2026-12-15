---
id: control_posoperatorio_sede
catalog: 13_interconsulta_remision_control
title: "Cita de control posoperatorio y sede de atención"
category: C
group: "Control y seguimiento"
vars:
  - {"id":"control_fecha_texto","label":"Fecha y hora o lapso de control","type":"combobox","defaultValue":"24 horas posteriores al procedimiento","options":["24 horas posteriores al procedimiento","7 días por consulta externa","1 mes con exámenes solicitados","3 meses para control de seguimiento","6 meses por consulta externa"]}
  - {"id":"sede_control","label":"Sede de control","type":"select","defaultValue":"Centro Profesional Edificio Vida (Edificio de Colores), torre 1, consultorio 1122; dirección calle # 5D 38A-35, Santiago de Cali, Valle del Cauca.","options":["Centro Profesional Edificio Vida (Edificio de Colores), torre 1, consultorio 1122; dirección calle # 5D 38A-35, Santiago de Cali, Valle del Cauca.","Clínica Nuestra Señora del Palmar, consultorio 104; dirección calle 31 # 31-63, Palmira, Valle del Cauca."]}
---
Control por oftalmología: Asistir en {{control_fecha_texto}}.
Sede de atención: {{sede_control}}
