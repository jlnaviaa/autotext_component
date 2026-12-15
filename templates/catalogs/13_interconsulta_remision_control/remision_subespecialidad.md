---
id: remision_subespecialidad
catalog: 13_interconsulta_remision_control
title: "Orden clínica de interconsulta / remisión a subespecialidad"
category: A
group: "Remisiones clínicas"
vars:
  - {"id":"especialidad_destino","label":"Especialidad destino","type":"combobox","defaultValue":"supraespecialidad de retina y vítreo","options":["supraespecialidad de retina y vítreo","supraespecialidad de glaucoma","supraespecialidad de córnea y segmento anterior","supraespecialidad de oculoplástica y órbita","oftalmología pediátrica y estrabismo","optometría clínica y refracción final","rehabilitación visual y baja visión","medicina interna / anestesiología prequirúrgica"]}
  - {"id":"prioridad_remision","label":"Prioridad","type":"select","defaultValue":"prioritaria ambulatoria","options":["prioritaria ambulatoria","programada por consulta externa","urgente"]}
  - {"id":"motivo_remision","label":"Resumen y objetivo clínico","type":"textarea","defaultValue":"Se remite con hallazgos descritos e imágenes diagnósticas para concepto especializado y definición de conducta integral."}
---
Interconsulta / remisión ({{prioridad_remision}}): Se solicita valoración por {{especialidad_destino}}. {{motivo_remision}}
