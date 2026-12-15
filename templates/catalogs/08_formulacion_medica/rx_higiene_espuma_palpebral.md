---
id: rx_higiene_espuma_palpebral
catalog: 08_formulacion_medica
title: "Formulación — Higiene palpebral (espuma o gel oftálmico)"
category: A
group: "Higiene palpebral"
vars:
  - {"id":"producto","label":"Limpiador palpebral","type":"select","defaultValue":"Frex-Clean espuma limpiadora palpebral","options":["Frex-Clean espuma limpiadora palpebral","Blephagel gel oftálmico limpiador","Sprainer espuma limpiadora palpebral"]}
  - {"id":"frecuencia","label":"Frecuencia de lavado","type":"select","defaultValue":"dos o tres veces a la semana","options":["una vez al día en la noche","dos veces al día (mañana y noche)","dos o tres veces a la semana"]}
  - {"id":"ojo","label":"Área de aplicación","type":"select","defaultValue":"ambos ojos","options":["ojo derecho","ojo izquierdo","ambos ojos"]}
  - {"id":"cantidad","label":"Cantidad formulada","type":"select","defaultValue":"un (1) frasco / tubo","options":["un (1) frasco / tubo","dos (2) frascos / tubos"]}
siteSection: consulta_medicamentos
source: google_sites
---
- {{producto}}. Lavar suavemente párpados y pestañas de {{ojo}} {{frecuencia}}, enjuagando según indicación del producto. Cantidad: {{cantidad}}.
