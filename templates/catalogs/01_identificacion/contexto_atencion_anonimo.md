---
id: contexto_atencion_anonimo
catalog: 01_identificacion
title: "Contexto clínico de atención (sin datos personales)"
category: A
group: "Contexto clínico"
vars:
  - {"id":"tipo_consulta","label":"Tipo de atención","type":"select","defaultValue":"consulta externa de primera vez","options":["consulta externa de primera vez","control de oftalmología","control posoperatorio","valoración prioritaria"]}
  - {"id":"acompanante_estado","label":"Condición de ingreso","type":"select","defaultValue":"ingresa por sus propios medios, alerta y orientado","options":["ingresa por sus propios medios, alerta y orientado","ingresa en compañía de familiar responsable","ingresa en silla de ruedas con acompañante"]}
  - {"id":"sede_consulta","label":"Sede de atención","type":"select","defaultValue":"Centro Profesional Edificio Vida (Edificio de Colores), torre 1, consultorio 1122; dirección calle # 5D 38A-35, Santiago de Cali, Valle del Cauca.","options":["Centro Profesional Edificio Vida (Edificio de Colores), torre 1, consultorio 1122; dirección calle # 5D 38A-35, Santiago de Cali, Valle del Cauca.","Clínica Nuestra Señora del Palmar, consultorio 104; dirección calle 31 # 31-63, Palmira, Valle del Cauca."]}
---
Modalidad de atención: {{tipo_consulta}}.
Condición de ingreso: Paciente quien {{acompanante_estado}}.
Sede: {{sede_consulta}}
