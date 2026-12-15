---
id: motivo_enfermedad_actual
catalog: 02_anamnesis_antecedentes
title: "Motivo de consulta y enfermedad actual oftalmológica"
category: A
group: "Anamnesis"
vars:
  - {"id":"sintoma_principal","label":"Síntoma cardinal","type":"combobox","defaultValue":"disminución progresiva de la agudeza visual lejana y cercana","options":["disminución progresiva de la agudeza visual lejana y cercana","sensación de cuerpo extraño, ardor y lagrimeo intermitente","aparición de miodesopsias y fotopsias recientes","crecimiento fibrovascular nasal con hiperemia ocasional","control periódico de patología ocular crónica"]}
  - {"id":"lateralidad","label":"Lateralidad","type":"select","defaultValue":"ambos ojos","options":["ojo derecho","ojo izquierdo","ambos ojos"]}
  - {"id":"tiempo_evolucion","label":"Tiempo de evolución","type":"combobox","defaultValue":"6 meses","options":["48 horas","1 semana","1 mes","3 meses","6 meses","más de 1 año"]}
  - {"id":"sintomas_negativos","label":"Síntomas negativos relevantes","type":"text","defaultValue":"Niega trauma ocular reciente, diplopía, dolor ocular agudo o pérdida súbita de la visión."}
---
Enfermedad actual: Cuadro clínico de {{tiempo_evolucion}} de evolución consistente en {{sintoma_principal}} en {{lateralidad}}. {{sintomas_negativos}}
