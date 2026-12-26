# Kartoffel TTS für Home Assistant

Add-on für deutsche Sprachausgabe mit Kartoffel-TinyVoca-Nano über Wyoming. Bedienung: [DOCS.md](kartoffel_tts/DOCS.md).

## Installation

[![Repository zu Home Assistant hinzufügen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FJabe%2Fha-kartoffel-tts)

Oder von Hand: Im Add-on-Store im Menü oben rechts **Repositories** öffnen und `https://github.com/Jabe/ha-kartoffel-tts` eintragen. Danach **Kartoffel TTS** installieren und starten.

Home Assistant baut das Image bei der Installation selbst (`amd64` und `aarch64`) und braucht dafür Internet. Danach läuft alles lokal.

## Tests

`KARTOFFEL_MODEL_DIR` zeigt auf eine Kopie des Modell-Repositorys:

```bash
cd kartoffel_tts
pip install -r requirements.txt pytest
KARTOFFEL_MODEL_DIR=/pfad/zum/modell PYTHONPATH=. python -m pytest tests
```

## Herkunft und Lizenzen

- Modell und Stimmen: [Kartoffel-TinyVoca-Nano](https://huggingface.co/SebastianBodza/Kartoffel-TinyVoca-Nano) von Sebastian Bodza, [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/). Das Modell liegt nicht in diesem Repository, sondern wird beim Bauen geladen.
- Die s6-Skripte lehnen sich an [home-assistant/app-piper](https://github.com/home-assistant/app-piper) an (Apache-2.0); `finish` ist von dort übernommen.
