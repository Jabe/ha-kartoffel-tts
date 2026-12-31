# Kartoffel TTS

Lokale deutsche Sprachausgabe mit [Kartoffel-TinyVoca-Nano](https://huggingface.co/SebastianBodza/Kartoffel-TinyVoca-Nano) (v0.3.4) über das Wyoming-Protokoll. Läuft nur auf der CPU, auf `amd64` und `aarch64`, und braucht nach der Installation kein Internet.

## Einrichten

1. Add-on starten.
2. Unter **Einstellungen → Geräte & Dienste** den gefundenen Eintrag **Wyoming Protocol** hinzufügen.
3. Unter **Einstellungen → Sprachassistenten** beim Assistenten **Kartoffel TTS** als Sprachausgabe und eine der 74 Stimmen wählen.

Wird nichts gefunden: In den Netzwerkeinstellungen des Add-ons Port 10200 freigeben und die Integration „Wyoming Protocol“ mit der IP-Adresse von Home Assistant und diesem Port von Hand anlegen.

## Empfohlene Stimmen

Diese Stimmen stellt der Modellautor auf seiner Seite vor. In Home Assistant stehen sie oben in der Auswahl:

| Stimme | Charakter |
|---|---|
| `m10` | männlich, tief (Standard) |
| `f01` | weiblich, klar |
| `m22` | männlich, locker |
| `f29` | weiblich, warm, für Geschichten |
| `m07` | männlich, Erzähler |
| `s01` | Nachrichten |

## Stimme und Emotion je Ansage

Die Emotion wird über die Option `speaker` gewählt. Sie wirkt nur zusammen mit `voice`:

```yaml
action: tts.speak
target:
  entity_id: tts.kartoffel_tts
data:
  media_player_entity_id: media_player.wohnzimmer
  message: "Die Waschmaschine ist fertig!"
  options:
    voice: f01
    speaker: happy   # neutral, angry, happy oder sad
```

Ohne diese Angaben gelten die Werte aus der Add-on-Konfiguration.

## Geschwindigkeit

Gemessen auf einem Raspberry Pi 5 (8 GB, offizielles Gehäuse, einige leichte Add-ons nebenher) mit Version 1.0.6 (Modell v0.3.3), Stimme `m10` und zehn Ansagen aus dem Alltag:

| | Rechenzeit | Tempo gegenüber Echtzeit |
|---|---|---|
| Typischer Satz (Median) | 0,44 s | 8,8-fach |
| Schnellster Satz | 0,23 s für 2,1 s Sprache | 9,0-fach |
| Langsamster Satz | 1,19 s für 5,4 s Sprache | 4,5-fach |

Jeder Satz wird abgespielt, sobald er fertig ist. Bei längeren Texten zählt für die Wartezeit deshalb nur der erste Satz. Eigene Werte zeigt das Protokoll, wenn **Ausführliches Protokoll** eingeschaltet ist.

## Lizenz

Modell und Stimmen: Sebastian Bodza, [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/). Die mitgelieferte Aussprache-Komponente `dizione` steht laut Modellseite unter Apache-2.0. Beides wird beim Bauen des Images in einer festgelegten Version geladen und per Prüfsumme kontrolliert.
