# 🚀 24/7 Hosting auf Render.com

Diese Anleitung hilft dir, deinen Bot 24/7 auf Render.com kostenlos zu hosten.

## 📋 Voraussetzungen

- GitHub Account
- Render.com Account (kostenlos)
- Discord Bot Token

## 🛠️ Schritte

### 1. GitHub Repository erstellen

1. Gehe zu https://github.com und erstelle ein neues Repository
2. Nenne es z.B. `azui-bot`
3. Lade alle Dateien hoch (außer `config.json` und `bot.log`)

### 2. Render.com Setup

1. Gehe zu https://render.com und erstelle einen Account
2. Klicke auf "New +" -> "Web Service"
3. Wähle "Build and deploy from a Git repository"
4. Verbinde dein GitHub Repository
5. Konfiguriere die Einstellungen:

**Name:** azui-bot
**Region:** Frankfurt (oder Europa)
**Branch:** main
**Runtime:** Python 3
**Build Command:** `pip install -r requirements.txt`
**Start Command:** `python bot.py`

### 3. Environment Variables hinzufügen

Füge folgende Environment Variables unter "Environment" hinzu:

```
DISCORD_BOT_TOKEN=dein_bot_token_hier
GUILD_ID=deine_server_id
TICKET_CATEGORY_ID=deine_ticket_category_id
TRANSCRIPT_CHANNEL_ID=dein_transcript_channel_id
STATISTICS_CHANNEL_ID=deine_statistics_channel_id
SUPPORT_ROLE_ID=deine_support_role_id
ADMIN_ROLE_ID=deine_admin_role_id
TICKET_PANEL_CHANNEL_ID=deine_ticket_panel_channel_id
```

### 4. Deploy starten

Klicke auf "Create Web Service" und warte bis das Deploy fertig ist.

### 5. Bot testen

Dein Bot ist jetzt 24/7 online! Du kannst die Logs in Render.com unter "Logs" sehen.

## 🔧 Wichtige Hinweise

- **Kostenlos:** Render.com ist kostenlos für kleine Bots (bis 512MB RAM, 750 Stunden/Monat)
- **Auto-Restart:** Der Bot startet automatisch neu bei Abstürzen
- **Logs:** Alle Logs sind in Render.com unter "Logs" sichtbar
- **Updates:** Push einfach neuen Code zu GitHub, Render deployed automatisch

## 📝 IDs finden

- **Server ID:** Rechtsklick auf Server -> "Copy ID" (Entwicklermodus aktivieren)
- **Channel ID:** Rechtsklick auf Channel -> "Copy ID"
- **Role ID:** Rechtsklick auf Rolle -> "Copy ID"

## 🐛 Troubleshooting

### Bot startet nicht
- Prüfe die Environment Variables in Render
- Prüfe die Logs unter "Logs"
- Stelle sicher, dass der Bot Token korrekt ist

### Bot geht offline
- Render hat ein Limit von 750 Stunden/Monat für kostenlose Pläne
- Bei Problemen kann du auf einen paid Plan upgraden (~$7/Monat)

### Config Änderungen
- Änderungen an Environment Variables erfordern einen Re-Deploy
- Klicke auf "Manual Deploy" -> "Clear build cache & deploy"

## 🎉 Fertig!

Dein Bot läuft jetzt 24/7 auf Render.com!
