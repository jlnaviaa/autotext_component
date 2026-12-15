---
id: id_paciente_efimero
catalog: 01_identificacion
title: "Identificación básica del paciente (efímera)"
category: B
group: "Identificación"
vars:
  - {"id":"nombre_paciente","label":"Nombre del paciente","type":"text","defaultValue":"","placeholder":"Nombre y apellidos"}
  - {"id":"documento_paciente","label":"Documento de identidad","type":"text","defaultValue":"","placeholder":"CC / TI / CE / RC"}
  - {"id":"fecha_atencion","label":"Fecha de atención","type":"date","defaultValue":""}
  - {"id":"entidad_aseguradora","label":"Entidad o convenio","type":"combobox","defaultValue":"consulta particular","options":["consulta particular","EPS régimen contributivo","EPS régimen subsidiado","medicina prepagada","póliza de salud"]}
---
Paciente: {{nombre_paciente}}.
Documento de identificación: {{documento_paciente}}.
Fecha de atención: {{fecha_atencion}}.
Modalidad o aseguradora: {{entidad_aseguradora}}.
