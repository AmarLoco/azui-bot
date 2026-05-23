# 🎫 AZUI Ticket Bot - ULTIMATE EDITION

Ein krasser Discord Ticket Bot mit Config-System und massig Features!

## ✨ Features

### � **Ticket System**
- 🎨 Schönes Embed Design - Anpassbares Embed mit Bildern und Farben
- 🎫 Multi-Kategorien - Support, Buy, Team, Media, Partner
- 🔘 Button & Dropdown - Moderne UI mit Discord UI Components
- 📋 Transcript System - Automatische Speicherung von Ticket-Verläufen
- 👥 User Management - User hinzufügen/entfernen aus Tickets
- 🔒 Ticket Control - Schließen, Öffnen, Löschen von Tickets
- ⚙️ Config-basiert - Alles über config.json einstellbar
- 🌐 Multi-Sprache - Deutsch und Englisch

### 🚀 **NEUE FEATURES**
- 🏷️ **Claim System** - Support kann Tickets übernehmen
- 📊 **Priority System** - Normal, Hoch, Dringend mit Farben
- ⭐ **Rating System** - 1-5 Sterne Bewertung nach Ticket-Schließung
- 📝 **Notes System** - Interne Notizen für Support
- 💬 **Feedback System** - Automatische Feedback-Anfrage per DM
- 📈 **Statistics** - Automatische Ticket-Statistiken
- 🔔 **DM Notifications** - User bekommen DM bei Ticket-Erstellung
- ⚡ **Slash Commands** - Moderne Slash Commands (/setup, /close, etc.)

## 📋 Installation

### Lokale Installation

### 1. Python installieren
Stelle sicher, dass Python 3.8+ installiert ist.

### 2. Dependencies installieren
```bash
pip install -r requirements.txt
```

### 3. Config einstellen
Öffne `config.json` und trage deine Daten ein:

```json
{
  "colors": {
    "primary": "#8800ff",
    "secondary": "#5865F2",
    "success": "#00ff88",
    "error": "#ff4444",
    "warning": "#ffaa00",
    "info": "#00BFFF"
  },
  "images": {
    "logo": "DEIN_LOGO_URL",
    "banner": "DEIN_BANNER_URL"
  },
  "bot": {
    "token": "DEIN_BOT_TOKEN_HIER",
    "prefix": "!",
    "activity": {
      "enabled": true,
      "rotate_every": 15000,
      "items": [
        { "type": "watching", "text": "{serverName}" },
        { "type": "watching", "text": "{memberCount} Mitglieder" }
      ]
    }
  },
  "guild": {
    "id": "DEINE_SERVER_ID",
    "ticket_category_id": "DEINE_TICKET_CATEGORY_ID",
    "transcript_channel_id": "DEIN_TRANSCRIPT_CHANNEL_ID",
    "statistics_channel_id": "DEINE_STATISTICS_CHANNEL_ID",
    "support_role_id": "DEINE_SUPPORT_ROLE_ID",
    "admin_role_id": "DEINE_ADMIN_ROLE_ID"
  },
  ...
}
```

**WICHTIG:** Neue Config-Optionen:
- `colors` - Hex-Farben für das Design
- `images` - Logo und Banner URLs
- `embed_settings` - Embed Einstellungen (Timestamp, Footer, Author)
- `bot.activity` - Activity Rotation mit Platzhaltern
- `buttons` - Button Labels, Emojis und Styles konfigurierbar
- `ticket_panel` - Author, Thumbnail, Image, etc.
- `categories.*.ticket_name` - Ticket-Kanal-Namen mit Platzhaltern
- `categories.*.open_message_de` - Willkommensnachricht mit Platzhaltern

### 4. Bot Token holen
1. Gehe zu https://discord.com/developers/applications
2. Erstelle eine neue Application
3. Gehe zu "Bot" und klicke "Add Bot"
4. Kopiere den Token und füge ihn in config.json ein

### 5. Bot Inviten
1. Gehe zu "OAuth2" -> "URL Generator"
2. Scrolle zu "Bot Permissions" und wähle:
   - Administrator (oder folgende Permissions):
     - Manage Channels
     - Manage Messages
     - Manage Roles
     - Read Messages/View Channels
     - Send Messages
     - Embed Links
     - Attach Files
     - Read Message History
     - Add Reactions
     - Use Application Commands
3. Kopiere die generierte URL und invte den Bot

### 6. Server Setup
Erstelle folgende Dinge in deinem Server:
- **Ticket Category**: Eine Kategorie für alle Ticket-Kanäle
- **Transcript Channel**: Ein Kanal für Transcripts
- **Support Role**: Eine Rolle für Support-Mitarbeiter
- **Ticket Panel Channel**: Ein Kanal für das Ticket Panel

### 7. IDs in Config eintragen
- Rechtsklick auf Server -> "Copy ID" -> guild.id
- Rechtsklick auf Kategorie -> "Copy ID" -> ticket_category_id
- Rechtsklick auf Transcript Channel -> "Copy ID" -> transcript_channel_id
- Rechtsklick auf Support Role -> "Copy ID" -> support_role_id
- Rechtsklick auf Ticket Panel Channel -> "Copy ID" -> ticket_panel.channel_id

### 8. Bot starten
```bash
python bot.py
```

### 9. Ticket Panel erstellen
Gehe in den Ticket Panel Channel und schreibe:
```
!setup
```

Das erstellt das Ticket Panel mit Embed, Button und Dropdown.

## 🎮 Slash Commands

| Command | Beschreibung | Permission |
|---------|-------------|------------|
| `/setup` | Erstellt das Ticket Panel | Admin |
| `/reload` | Lädt die Config neu | Admin |
| `/close` | Schließt das aktuelle Ticket | Support |
| `/delete` | Löscht das aktuelle Ticket | Support |
| `/add @user` | Fügt einen User zum Ticket hinzu | Support |
| `/remove @user` | Entfernt einen User aus dem Ticket | Support |
| `/claim` | Übernimmt das Ticket | Support |
| `/unclaim` | Gibt das Ticket frei | Support |
| `/priority` | Setzt die Priorität (Normal/Hoch/Dringend) | Support |
| `/note text` | Fügt eine Notiz hinzu | Support |
| `/stats` | Zeigt Ticket Statistiken | Admin |
| `/transcript` | Erstellt ein Transcript | Support |

**Alte Commands (noch verfügbar):**
- `!setup` - Erstellt das Ticket Panel
- `!reload` - Lädt die Config neu
- `!close` - Schließt das Ticket
- `!delete` - Löscht das Ticket

## 🔧 Config Optionen

### Bot Settings
- `token`: Dein Bot Token
- `prefix`: Bot Prefix für Commands
- `status`: Bot Status Text
- `activity_type`: watching, playing, listening, competing

### Guild Settings
- `id`: Server ID
- `ticket_category_id`: Kategorie ID für Tickets
- `transcript_channel_id`: Kanal ID für Transcripts
- `support_role_id`: Rolle ID für Support

### Embed Settings
- `title`: Titel des Embeds
- `description_de/en`: Beschreibung (DE/EN)
- `color`: Embed Farbe (Decimal)
- `thumbnail_url`: Thumbnail Bild URL
- `image_url`: Großes Bild URL
- `footer_text`: Footer Text
- `footer_icon_url`: Footer Icon URL

### Categories
Du kannst Kategorien hinzufügen oder bearbeiten:
```json
"support": {
  "emoji": "🛠️",
  "name_de": "Support",
  "name_en": "Support",
  "description_de": "Erstelle ein Support-Ticket",
  "description_en": "Create a Support ticket"
}
```

### Ticket Settings
- `max_tickets_per_user`: Max Tickets pro User
- `auto_close_inactive_hours`: Auto-Close nach X Stunden
- `delete_closed_tickets_hours`: Auto-Delete nach X Stunden
- `mention_support_on_create`: Support beim Erstellen mentionen
- `save_transcripts`: Transcripts speichern
- `enable_feedback`: Feedback System aktivieren
- `enable_rating`: Rating System aktivieren
- `enable_claim`: Claim System aktivieren
- `enable_priority`: Priority System aktivieren
- `enable_dm_notifications`: DM Notifications aktivieren
- `enable_notes`: Notes System aktivieren
- `enable_statistics`: Statistics aktivieren

### Colors
- `primary`: Hauptfarbe (Hex)
- `secondary`: Sekundärfarbe (Hex)
- `success`: Erfolgsfarbe (Hex)
- `error`: Fehlerfarbe (Hex)
- `warning`: Warnfarbe (Hex)
- `info`: Infofarbe (Hex)

### Images
- `logo`: Logo URL für Embeds
- `banner`: Banner URL für Embeds

### Embed Settings
- `show_timestamp`: Timestamp anzeigen
- `show_footer`: Footer anzeigen
- `show_author`: Author anzeigen

### Activity Rotation
- `enabled`: Activity Rotation aktivieren
- `rotate_every`: Rotation in Millisekunden
- `items`: Liste von Activities mit Platzhaltern

### Buttons
- `claim`: Claim Button Konfiguration
- `unclaim`: Unclaim Button Konfiguration
- `transcript`: Transcript Button Konfiguration
- `close`: Close Button Konfiguration
- `reopen`: Reopen Button Konfiguration
- `delete`: Delete Button Konfiguration
- `add_user`: Add User Button Konfiguration
- `remove_user`: Remove User Button Konfiguration
- `priority`: Priority Button Konfiguration
- `note`: Note Button Konfiguration

### Ticket Panel
- `author_name`: Author Name
- `author_icon_url`: Author Icon URL
- `title`: Panel Titel
- `description_de`: Beschreibung Deutsch
- `description_en`: Beschreibung Englisch
- `thumbnail_url`: Thumbnail URL
- `image_url`: Image URL
- `color`: Farbe (Hex oder Color Name)
- `footer_text`: Footer Text
- `footer_icon_url`: Footer Icon URL

### Categories
- `emoji`: Emoji für die Kategorie
- `label`: Label für das Dropdown
- `description_de`: Beschreibung Deutsch
- `description_en`: Beschreibung Englisch
- `category_id`: Discord Channel ID für diese Kategorie (optional, fallback auf globale ticket_category_id)
- `ticket_name`: Ticket-Kanal-Name mit Platzhaltern ({username})
- `open_message_de`: Willkommensnachricht mit Platzhaltern ({user.displayName}, {user.mention}, {ticket.category})
- `open_message_en`: Welcome message with placeholders

### Priority Levels
- `normal`: 🟢 Normal (Grün)
- `high`: 🟡 Hoch (Gelb)
- `urgent`: 🔴 Dringend (Rot)

### Statistics Settings
- `enabled`: Statistics aktivieren
- `channel_id`: Channel für automatische Statistiken
- `update_interval_hours`: Update-Intervall in Stunden

### Messages
Alle Nachrichten können in Deutsch und Englisch angepasst werden.

## 🚀 Neue Features im Detail

### 🏷️ Claim System
Support-Mitglieder können Tickets übernehmen:
- Klicke auf "🏷️ Claim" Button oder nutze `/claim`
- Der Kanal-Name wird mit "-claimed" markiert
- Andere Supporter sehen, dass das Ticket bereits übernommen ist
- Mit `/unclaim` kann das Ticket wieder freigegeben werden

### 📊 Priority System
Tickets können priorisiert werden:
- 🟢 Normal (Standard)
- 🟡 Hoch (Wichtig)
- 🔴 Dringend (Sehr wichtig)
- Nutze `/priority` oder den "📊 Priority" Button
- Die Farbe des Embeds ändert sich je nach Priorität
- Transcripts zeigen die Priorität an

### ⭐ Rating System
Nach Ticket-Schließung:
- User erhalten automatisch eine DM mit Bewertungsanfrage
- 1-5 Sterne Bewertung möglich
- Bewertungen werden im Transcript Channel gespeichert
- Statistiken zeigen die Durchschnittsbewertung

### 📝 Notes System
Interne Notizen für Support:
- Nutze `/note <text>` oder den "📝 Note" Button
- Notizen werden im Ticket-Kanal angezeigt
- Werden im Transcript gespeichert
- Nur Support kann Notizen sehen

### 💬 Feedback System
Automatische Feedback-Anfrage:
- Aktiviert nach Ticket-Schließung
- User erhalten DM mit Bewertungs-Buttons
- Optionaler Kommentar möglich
- Ergebnisse werden gespeichert

### 📈 Statistics
Automatische Ticket-Statistiken:
- Zeigt Gesamt-Tickets, Offene, Geschlossene
- Durchschnittliche Bewertung
- Tickets nach Kategorie
- Tickets nach Priorität
- Automatisches Update alle X Stunden

### 🔔 DM Notifications
User erhalten DM bei:
- Ticket-Erstellung
- Feedback-Anfrage

## 🎨 Customization

### Farben
Farben können als Hex (#8800ff) oder als Color Name (primary, secondary, etc.) angegeben werden:
- Hex: #8800ff, #5865F2, #00ff88, etc.
- Color Names: primary, secondary, success, error, warning, info

Online Color Converter: https://www.spycolor.com/

### Platzhalter
Verfügbare Platzhalter für Texte:
- `{logo}` - Logo URL
- `{banner}` - Banner URL
- `{primary}` - Primary Farbe
- `{secondary}` - Secondary Farbe
- `{username}` - Username
- `{user.displayName}` - Display Name
- `{user.mention}` - User Mention
- `{serverName}` - Server Name
- `{memberCount}` - Mitglieder Anzahl
- `{invite}` - Invite Link
- `{ticket.category}` - Ticket Kategorie

### Bilder
Du kannst Bild-URLs für Thumbnail und Image verwenden. Unterstützt werden:
- Direct Image URLs (png, jpg, gif, webp)
- Discord CDN URLs

## 📝 Ticket Features

### Ticket erstellen
1. Klicke auf "Ticket erstellen" Button
2. Wähle eine Kategorie aus dem Dropdown
3. Ein privater Ticket-Kanal wird erstellt

### Ticket steuern
Im Ticket-Kanal gibt es Buttons:
- 🔒 **Schließen** - Ticket schließen
- 👥 **Hinzufügen** - User zum Ticket hinzufügen
- 👤 **Entfernen** - User aus Ticket entfernen
- 📋 **Transcript** - Transcript erstellen

### Transcripts
Transcripts werden automatisch:
- Als Textdatei gespeichert
- In den Transcript Channel gesendet
- Gelöscht nach dem Senden

## 🐛 Troubleshooting

### Bot startet nicht
- Prüfe ob der Token korrekt ist
- Prüfe ob Python 3.8+ installiert ist
- Prüfe ob discord.py installiert ist

### Slash Commands erscheinen nicht
- Warte nach dem Bot-Start einige Sekunden (Sync dauert)
- Prüfe ob der Bot "applications.commands" Permission hat
- Nutze `/reload` um Config neu zu laden

### /setup funktioniert nicht
- Prüfe ob du Admin Rechte hast
- Prüfe ob die Bot Permissions korrekt sind
- Prüfe ob die Channel IDs in der Config korrekt sind

### Tickets werden nicht erstellt
- Prüfe ob die Ticket Category ID korrekt ist
- Prüfe ob der Bot Manage Channels Permission hat
- Prüfe ob die Support Role ID korrekt ist

### Transcripts werden nicht gesendet
- Prüfe ob der Transcript Channel ID korrekt ist
- Prüfe ob `save_transcripts` auf `true` steht

### Statistics werden nicht angezeigt
- Prüfe ob `statistics.enabled` auf `true` steht
- Prüfe ob die Statistics Channel ID korrekt ist
- Warte auf das nächste Update-Intervall

## 📄 License

MIT License - Frei verwendbar

## 🤝 Support

Bei Problemen oder Fragen:
- Check die Config
- Check die Permissions
- Check die IDs

---

## 🚀 24/7 Hosting auf Render.com

Möchtest du, dass dein Bot 24/7 online bleibt? Folge der Anleitung in `RENDER_SETUP.md` für kostenloses Hosting auf Render.com.

**Vorteile:**
- ✅ Kostenlos für kleine Bots
- ✅ Automatische Restarts bei Abstürzen
- ✅ 24/7 Online, auch wenn dein PC aus ist
- ✅ Einfache Updates via GitHub

Siehe `RENDER_SETUP.md` für detaillierte Anleitung.

---

**Viel Spaß mit deinem Ticket Bot! 🎉**
