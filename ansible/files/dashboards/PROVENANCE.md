# Provenance des dashboards copiés

Les dashboards de la communauté (Node Exporter Full, Slurm DashboardV2) ne sont pas ici : ils se chargent par identifiant et révision de grafana.com (`ansible/monitoring.yml`). Ceux-ci sont les dashboards des exporters du propriétaire, copiés avec `git show <commit>:<chemin>` : le contenu est celui du commit, pas celui du disque du moment.

| Dépôt | Licence | Commit | Fichier source | Copie | SHA-256 |
|---|---|---|---|---|---|
| fjacquet/idrac_exporter | MIT | `8ab83ef574fc80b19e81002a754f85c53f7b00fa` | `grafana/idrac.json` | `physical/iDRAC/idrac.json` | `ced04f3e9105a7301e533101efbdb069c4d6ed414341cdf64478d0653376426c` |
| fjacquet/idrac_exporter | MIT | `8ab83ef574fc80b19e81002a754f85c53f7b00fa` | `grafana/idrac_overview.json` | `physical/iDRAC/idrac_overview.json` | `6cfb790044dffb1a9be8b7413fb2ed4f924590b0217d266e067b63e1a675b752` |
| fjacquet/idrac_exporter | MIT | `8ab83ef574fc80b19e81002a754f85c53f7b00fa` | `grafana/pdu.json` | `physical/iDRAC/pdu.json` | `82b3fee8aa79d6f870ba38de2cb96ed06d269a763d18000ab0b690684570939b` |
| fjacquet/idrac_exporter | MIT | `8ab83ef574fc80b19e81002a754f85c53f7b00fa` | `grafana/status-alternative.json` | `physical/iDRAC/status-alternative.json` | `76e050a03c5272f2c1e23f883715ebc426a8656d9dd70d904cbebd736848ac1b` |
| fjacquet/pscale_exporter | Apache-2.0 | `966238d101b3869fa5a830de686286f05c6bff36` | `grafana/provisioning/dashboards/json/PowerScale/powerscale-advanced.json` | `physical/PowerScale/powerscale-advanced.json` | `74c00021abd02abd888c88121fe0e0f08e90f16522fad1b8b6e321cc4b8d57ed` |
| fjacquet/pscale_exporter | Apache-2.0 | `966238d101b3869fa5a830de686286f05c6bff36` | `grafana/provisioning/dashboards/json/PowerScale/powerscale-capacity-sla.json` | `physical/PowerScale/powerscale-capacity-sla.json` | `b90cfe8985e710dbce16d1e3c3c5effce3451f40db027a5a20988663d5f6fc6b` |
| fjacquet/pscale_exporter | Apache-2.0 | `966238d101b3869fa5a830de686286f05c6bff36` | `grafana/provisioning/dashboards/json/PowerScale/powerscale-overview.json` | `physical/PowerScale/powerscale-overview.json` | `32664666a51a4fd2faa542684d535f4441f5fbf3905f43bb03ec5da9dcc190c0` |
| fjacquet/pscale_exporter | Apache-2.0 | `966238d101b3869fa5a830de686286f05c6bff36` | `grafana/provisioning/dashboards/json/PowerScale/powerscale-workloads.json` | `physical/PowerScale/powerscale-workloads.json` | `e9b998187bdf879ba19e392d85ea7ad7567ff959e8a0e2b5f2e320ca632b4d0c` |

`Cluster/hpc-cluster.json` (dans `aws/` et `physical/`) est écrit pour ce dépôt, sans source externe : il n'a pas de somme ici, un test vérifie que les deux copies sont identiques.

Tous lisent leur source par la variable de dashboard `datasource` (vérifié à la copie). Non repris : `cee-exporter.json` (identifiant de source figé `cee-prometheus`, sans rapport) et `node-exporter-full.json` (doublon du 1860).

Pour mettre à jour : recopier avec `git show <nouveau commit>:<chemin>`, relancer `scripts/check.sh`, puis remplacer le commit et les sommes ci-dessus.
