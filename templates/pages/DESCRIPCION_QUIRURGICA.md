---
id: DESCRIPCION_QUIRURGICA
title: Descripción Quirúrgica y Láser
category: A
mode: surgical
addons: ["procedimientos"]
vars:
  - {"id": "ojo_intervenido", "label": "Ojo intervenido", "type": "select", "options": ["ojo derecho", "ojo izquierdo", "ambos ojos"], "defaultValue": "ojo derecho"}
  - {"id": "lente_intraocular", "label": "Lente intraocular (si aplica)", "type": "text", "defaultValue": "monofocal"}
sections: []
---
Procedimiento en {{ojo_intervenido}}.
