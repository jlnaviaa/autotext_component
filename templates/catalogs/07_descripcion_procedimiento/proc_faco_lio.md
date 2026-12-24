---
id: proc_faco_lio
catalog: 07_descripcion_procedimiento
title: "Descripción quirúrgica — Facoemulsificación más implante de LIO (catarata / RLE)"
category: A
group: "Cirugía de catarata"
siteSection: procedimientos
source: google_sites
vars:
  - {"id":"ojo","label":"Ojo intervenido","type":"select","defaultValue":"ojo derecho","options":["ojo derecho","ojo izquierdo","ambos ojos"]}
  - {"id":"proposito_qx","label":"Propósito quirúrgico","type":"select","defaultValue":"cirugía de catarata","options":["cirugía de catarata","extracción de cristalino con propósito refractivo"]}
  - {"id":"anestesia_faco","label":"Anestesia","type":"combobox","defaultValue":"tópica más sedoanalgesia intravenosa","options":["tópica más sedoanalgesia intravenosa","bloqueo subtenoniano más sedación","bloqueo peribulbar"]}
  - {"id":"longitud_axial_mm","label":"Longitud axial","type":"text","defaultValue":"23.40 mm"}
  - {"id":"queratometria_k1_k2","label":"Queratometría K1 / K2","type":"text","defaultValue":"K1 43.25 D / K2 44.00 D"}
  - {"id":"acd_mm","label":"ACD","type":"text","defaultValue":"3.15 mm"}
  - {"id":"formula_biometria","label":"Fórmula biométrica","type":"select","defaultValue":"Barrett Universal II","options":["Barrett Universal II","Barrett Toric","Kane","SRK/T","Haigis"]}
  - {"id":"refraccion_objetivo","label":"Refracción objetivo","type":"text","defaultValue":"-0.25 D"}
  - {"id":"lente_intraocular","label":"Tipo de LIO","type":"combobox","defaultValue":"monofocal","options":["monofocal","monofocal tórico","de visión extendida","de visión extendida tórico","de visión continua","de visión continua tórico"]}
  - {"id":"marca_modelo_lio","label":"Marca y modelo LIO","type":"combobox","defaultValue":"Alcon Clareon monofocal","options":["Alcon Clareon monofocal","Alcon Clareon PanOptix","Alcon Clareon Vivity","Tecnis Eyhance","Tecnis Odyssey","Zeiss At Lara","Zeiss At Lisa"]}
  - {"id":"poder_lio","label":"Poder LIO","type":"text","defaultValue":"+21.0 D"}
  - {"id":"constante_a","label":"Constante A","type":"text","defaultValue":"119.1"}
  - {"id":"eje_torico","label":"Eje tórico","type":"text","defaultValue":"no aplica"}
---
Descripción quirúrgica — Facoemulsificación con implante de LIO por {{proposito_qx}} ({{ojo}}):
Biometría: longitud axial {{longitud_axial_mm}}, queratometría {{queratometria_k1_k2}}, ACD {{acd_mm}}, fórmula {{formula_biometria}}, refracción objetivo {{refraccion_objetivo}}.
Técnica: Previa asepsia y antisepsia con iodopovidona al 5 %, campos estériles y blefarostato en {{ojo}} bajo anestesia {{anestesia_faco}}, se realizan paracentesis, viscoelástico en cámara anterior, CCC centrada e incisión corneal de 2.75 mm. Hidrodisección, facoemulsificación del núcleo mediante técnica quick-chop y aspiración bimanual de restos corticales. Se implanta en saco capsular LIO {{lente_intraocular}} ({{marca_modelo_lio}}), poder {{poder_lio}}, constante A {{constante_a}}, eje tórico {{eje_torico}}, bien centrado. Aspiración de viscoelástico, hidratación de incisiones verificando hermeticidad y protección ocular sin complicaciones.
