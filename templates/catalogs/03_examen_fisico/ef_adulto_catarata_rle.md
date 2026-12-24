---
id: ef_adulto_catarata_rle
catalog: 03_examen_fisico
title: "Examen físico — Valoración prequirúrgica de catarata y RLE (OD | OI)"
category: A
group: "Cirugía de catarata y RLE"
siteSection: consulta_prequirurgico
vars:
  - {"id":"avsc_od","label":"AVSC OD","type":"text","defaultValue":"20/60"}
  - {"id":"avsc_oi","label":"AVSC OI","type":"text","defaultValue":"20/40"}
  - {"id":"avcc_od","label":"AVCC OD","type":"text","defaultValue":"20/40"}
  - {"id":"avcc_oi","label":"AVCC OI","type":"text","defaultValue":"20/25"}
  - {"id":"rx_od","label":"Refracción OD","type":"text","defaultValue":"-1.00 -0.75 x 180°"}
  - {"id":"rx_oi","label":"Refracción OI","type":"text","defaultValue":"-0.75 -0.50 x 170°"}
  - {"id":"pio_od","label":"PIO OD","type":"text","defaultValue":"14 mmHg"}
  - {"id":"pio_oi","label":"PIO OI","type":"text","defaultValue":"14 mmHg"}
  - {"id":"cris_od","label":"Cristalino OD","type":"combobox","defaultValue":"catarata nuclear N2C1P0 (LOCS III)","options":["catarata nuclear N2C1P0 (LOCS III)","catarata corticonuclear N3C2P1 (LOCS III)","catarata subcapsular posterior N1C1P3 (LOCS III)","cristalino claro en posición anatómica"]}
  - {"id":"cris_oi","label":"Cristalino OI","type":"combobox","defaultValue":"catarata nuclear N2C1P0 (LOCS III)","options":["catarata nuclear N2C1P0 (LOCS III)","catarata corticonuclear N3C2P1 (LOCS III)","catarata subcapsular posterior N1C1P3 (LOCS III)","cristalino claro en posición anatómica"]}
  - {"id":"exc_od","label":"Excavación OD","type":"text","defaultValue":"0.3"}
  - {"id":"exc_oi","label":"Excavación OI","type":"text","defaultValue":"0.3"}
---
Examen físico oftalmológico prequirúrgico (catarata / RLE):
- AVSC: OD {{avsc_od}} | OI {{avsc_oi}}.
- AVCC: OD {{avcc_od}} | OI {{avcc_oi}}.
- Refracción: OD {{rx_od}} | OI {{rx_oi}}.
- PIO: OD {{pio_od}} | OI {{pio_oi}}.
- Cristalino: OD {{cris_od}} | OI {{cris_oi}}.
- Excavación papilar: OD {{exc_od}} | OI {{exc_oi}}.
