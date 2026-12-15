---
id: datos_paciente_efimeros
title: Datos del paciente (efímeros)
category: B
vars:
  - {"id": "nombres_apellidos", "label": "Nombre del paciente", "type": "text", "defaultValue": "", "ephemeral": true}
  - {"id": "documento_paciente", "label": "Documento / ID", "type": "text", "defaultValue": "", "ephemeral": true}
  - {"id": "fecha_actual", "label": "Fecha", "type": "date", "defaultValue": "hoy", "ephemeral": true}
  - {"id": "ojo_intervenido", "label": "Ojo", "type": "select", "options": ["ojo derecho", "ojo izquierdo", "ambos ojos"], "defaultValue": "ojo derecho"}
---
Paciente: {{nombres_apellidos}}
Documento: {{documento_paciente}}
Fecha: {{fecha_actual}}
Ojo: {{ojo_intervenido}}
