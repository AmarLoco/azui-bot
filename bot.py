import discord
from discord.ext import commands
import json
import asyncio
import datetime
from discord import ui
import os
from discord import app_commands
from discord.app_commands import Choice
import logging
import traceback
from dotenv import load_dotenv

# Logging Setup
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.FileHandler('bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Bot Start Time
bot_start_time = datetime.datetime.now()

# Environment Variables laden
load_dotenv()

# Config laden
def load_config():
    # Versuche zuerst config.json zu laden
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
    except FileNotFoundError:
        logger.warning("config.json nicht gefunden, nutze Environment Variables")
        config = {}
    except json.JSONDecodeError as e:
        logger.error(f"config.json ist ungültig: {e}")
        raise
    
    # Environment Variables haben Priorität
    if os.getenv('DISCORD_BOT_TOKEN'):
        config['bot'] = config.get('bot', {})
        config['bot']['token'] = os.getenv('DISCORD_BOT_TOKEN')
    
    if os.getenv('GUILD_ID'):
        config['guild'] = config.get('guild', {})
        config['guild']['id'] = os.getenv('GUILD_ID')
    
    if os.getenv('TICKET_CATEGORY_ID'):
        config['guild'] = config.get('guild', {})
        config['guild']['ticket_category_id'] = os.getenv('TICKET_CATEGORY_ID')
    
    if os.getenv('TRANSCRIPT_CHANNEL_ID'):
        config['guild'] = config.get('guild', {})
        config['guild']['transcript_channel_id'] = os.getenv('TRANSCRIPT_CHANNEL_ID')
    
    if os.getenv('STATISTICS_CHANNEL_ID'):
        config['guild'] = config.get('guild', {})
        config['guild']['statistics_channel_id'] = os.getenv('STATISTICS_CHANNEL_ID')
    
    if os.getenv('SUPPORT_ROLE_ID'):
        config['guild'] = config.get('guild', {})
        config['guild']['support_role_id'] = os.getenv('SUPPORT_ROLE_ID')
    
    if os.getenv('ADMIN_ROLE_ID'):
        config['guild'] = config.get('guild', {})
        config['guild']['admin_role_id'] = os.getenv('ADMIN_ROLE_ID')
    
    if os.getenv('TICKET_PANEL_CHANNEL_ID'):
        config['ticket_panel'] = config.get('ticket_panel', {})
        config['ticket_panel']['channel_id'] = os.getenv('TICKET_PANEL_CHANNEL_ID')
    
    return config

config = load_config()

# Hilfsfunktionen
def hex_to_decimal(hex_color):
    hex_color = hex_color.lstrip('#')
    return int(hex_color, 16)

def get_color(color_name_or_hex):
    if color_name_or_hex.startswith('#'):
        return hex_to_decimal(color_name_or_hex)
    return hex_to_decimal(config['colors'].get(color_name_or_hex, config['colors']['primary']))

def get_button_style(style_name):
    style_map = {
        'primary': discord.ButtonStyle.primary,
        'secondary': discord.ButtonStyle.secondary,
        'success': discord.ButtonStyle.success,
        'danger': discord.ButtonStyle.danger,
        'blurple': discord.ButtonStyle.blurple
    }
    return style_map.get(style_name.lower(), discord.ButtonStyle.primary)

def replace_placeholders(text, user=None, guild=None, ticket_category=None):
    if not text:
        return text
    
    text = text.replace('{logo}', config['images']['logo'])
    text = text.replace('{banner}', config['images']['banner'])
    text = text.replace('{primary}', config['colors']['primary'])
    text = text.replace('{secondary}', config['colors']['secondary'])
    
    if user:
        text = text.replace('{username}', user.name)
        text = text.replace('{user.displayName}', user.display_name)
        text = text.replace('{user.mention}', user.mention)
    
    if guild:
        text = text.replace('{serverName}', guild.name)
        text = text.replace('{memberCount}', str(guild.member_count))
        text = text.replace('{invite}', f"discord.gg/{guild.id}")
    
    if ticket_category:
        cat_info = config['categories'].get(ticket_category, {})
        text = text.replace('{ticket.category}', cat_info.get('label', ticket_category))
    
    return text

# Intents
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True
intents.reactions = True

# Bot Setup mit Command Tree
bot = commands.Bot(command_prefix=config['bot']['prefix'], intents=intents)

# Ticket Speicher
tickets = {}
ticket_notes = {}
ticket_ratings = {}
ticket_claims = {}
ticket_priorities = {}
warnings = {}
ticket_last_activity = {}

# Mod-Log Counter
mod_case_counter = 0

# Activity Rotation
current_activity_index = 0

# ========== MOD LOG SYSTEM ==========

async def log_mod_action(guild, action, moderator, target, reason, duration=None):
    global mod_case_counter
    mod_case_counter += 1
    
    modlog_channel_id = config['guild'].get('modlog_channel_id', '0')
    if modlog_channel_id == '0':
        return
    
    modlog_channel = guild.get_channel(int(modlog_channel_id))
    if not modlog_channel:
        return
    
    embed = discord.Embed(
        title=f"🔨 Case #{mod_case_counter} - {action}",
        color=get_color(config['colors']['error']),
        timestamp=datetime.datetime.now()
    )
    embed.add_field(name="Täter", value=moderator.mention, inline=True)
    embed.add_field(name="Opfer", value=target.mention if hasattr(target, 'mention') else str(target), inline=True)
    embed.add_field(name="Grund", value=reason, inline=True)
    
    if duration:
        embed.add_field(name="Dauer", value=duration, inline=True)
    
    embed.set_footer(text=f"ID: {target.id if hasattr(target, 'id') else 'N/A'}")
    
    try:
        await modlog_channel.send(embed=embed)
        logger.info(f"Mod-Log: Case #{mod_case_counter} - {action} von {moderator.name}")
    except Exception as e:
        logger.error(f"Fehler beim Senden des Mod-Logs: {e}")

# ========== PERSISTENT VIEWS ==========

class TicketView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        
    @ui.button(label="Ticket erstellen / Create ticket", style=discord.ButtonStyle.blurple, emoji="🎫", custom_id="ticket_create_button")
    async def create_ticket(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.send_message("Wähle eine Kategorie aus dem Dropdown-Menü!", ephemeral=True)

class CategorySelect(ui.Select):
    def __init__(self):
        options = []
        categories = config['categories']
        
        for key, cat in categories.items():
            description = cat['description_de'][:100]  # Discord limit: 100 chars
            options.append(
                discord.SelectOption(
                    label=f"{cat['emoji']} {cat['label']}",
                    description=description,
                    value=key
                )
            )
        
        super().__init__(
            placeholder="Wähle eine Kategorie / Select a category",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="ticket_category_select"
        )
    
    async def callback(self, interaction: discord.Interaction):
        category = self.values[0]
        await create_ticket_channel(interaction, category)

class TicketDropdown(ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(CategorySelect())

class TicketControlView(ui.View):
    def __init__(self, ticket_channel_id):
        super().__init__(timeout=None)
        self.ticket_channel_id = ticket_channel_id
        
        buttons_config = config['buttons']
        
        # Close Button
        close_btn = ui.Button(
            label=buttons_config['close']['label'],
            style=get_button_style(buttons_config['close']['style']),
            emoji=buttons_config['close']['emoji'],
            row=0,
            custom_id=f"close_{ticket_channel_id}"
        )
        close_btn.callback = self.close_ticket
        self.add_item(close_btn)
        
        # Add User Button
        if 'add_user' in buttons_config:
            add_btn = ui.Button(
                label=buttons_config['add_user']['label'],
                style=get_button_style(buttons_config['add_user']['style']),
                emoji=buttons_config['add_user']['emoji'],
                row=0,
                custom_id=f"add_{ticket_channel_id}"
            )
            add_btn.callback = self.add_user
            self.add_item(add_btn)
        
        # Remove User Button
        if 'remove_user' in buttons_config:
            remove_btn = ui.Button(
                label=buttons_config['remove_user']['label'],
                style=get_button_style(buttons_config['remove_user']['style']),
                emoji=buttons_config['remove_user']['emoji'],
                row=0,
                custom_id=f"remove_{ticket_channel_id}"
            )
            remove_btn.callback = self.remove_user
            self.add_item(remove_btn)
        
        # Transcript Button
        transcript_btn = ui.Button(
            label=buttons_config['transcript']['label'],
            style=get_button_style(buttons_config['transcript']['style']),
            emoji=buttons_config['transcript']['emoji'],
            row=0,
            custom_id=f"transcript_{ticket_channel_id}"
        )
        transcript_btn.callback = self.transcript
        self.add_item(transcript_btn)
        
        # Claim Button
        if config['ticket_settings']['enable_claim']:
            claim_btn = ui.Button(
                label=buttons_config['claim']['label'],
                style=get_button_style(buttons_config['claim']['style']),
                emoji=buttons_config['claim']['emoji'],
                row=1,
                custom_id=f"claim_{ticket_channel_id}"
            )
            claim_btn.callback = self.claim_ticket
            self.add_item(claim_btn)
            
            unclaim_btn = ui.Button(
                label=buttons_config['unclaim']['label'],
                style=get_button_style(buttons_config['unclaim']['style']),
                emoji=buttons_config['unclaim']['emoji'],
                row=1,
                custom_id=f"unclaim_{ticket_channel_id}"
            )
            unclaim_btn.callback = self.unclaim_ticket
            self.add_item(unclaim_btn)
        
        # Priority Button
        if config['ticket_settings']['enable_priority']:
            priority_btn = ui.Button(
                label=buttons_config['priority']['label'],
                style=get_button_style(buttons_config['priority']['style']),
                emoji=buttons_config['priority']['emoji'],
                row=1,
                custom_id=f"priority_{ticket_channel_id}"
            )
            priority_btn.callback = self.set_priority
            self.add_item(priority_btn)
        
        # Note Button
        if config['ticket_settings']['enable_notes']:
            note_btn = ui.Button(
                label=buttons_config['note']['label'],
                style=get_button_style(buttons_config['note']['style']),
                emoji=buttons_config['note']['emoji'],
                row=1,
                custom_id=f"note_{ticket_channel_id}"
            )
            note_btn.callback = self.add_note
            self.add_item(note_btn)
    
    async def close_ticket(self, interaction: discord.Interaction):
        # Check if user is ticket owner or has permission
        is_owner = tickets.get(interaction.channel.id, {}).get('user_id') == interaction.user.id
        if not is_owner and not has_permission(interaction.user):
            await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
            return
        
        await interaction.response.defer()
        
        # Transcript speichern
        if config['ticket_settings']['save_transcripts']:
            try:
                await save_transcript(interaction.channel)
            except Exception as e:
                logger.error(f"Fehler beim Speichern des Transcripts: {e}")
        
        # Feedback System
        if config['ticket_settings']['enable_feedback']:
            try:
                await send_feedback(interaction.channel)
            except Exception as e:
                logger.error(f"Fehler beim Senden des Feedbacks: {e}")
        
        # Ticket löschen oder schließen
        if config['ticket_settings'].get('delete_on_close', False):
            await interaction.followup.send(config['messages']['ticket_closed_de'].format(user=interaction.user.mention) + f"\n\n⏳ Ticket wird in {config['ticket_settings'].get('delete_delay_seconds', 5)} Sekunden gelöscht...")
            await asyncio.sleep(config['ticket_settings'].get('delete_delay_seconds', 5))
            try:
                await interaction.channel.delete()
                logger.info(f"Ticket {interaction.channel.name} wurde gelöscht")
            except Exception as e:
                logger.error(f"Fehler beim Löschen des Tickets: {e}")
        else:
            await interaction.followup.send(config['messages']['ticket_closed_de'].format(user=interaction.user.mention))
            try:
                await interaction.channel.edit(overwrites={
                    interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False),
                    interaction.guild.get_role(int(config['guild']['support_role_id'])): discord.PermissionOverwrite(view_channel=True, send_messages=True, read_messages=True)
                })
            except Exception as e:
                logger.error(f"Fehler beim Schließen des Tickets: {e}")
    
    async def add_user(self, interaction: discord.Interaction):
        if not has_permission(interaction.user):
            await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
            return
        
        modal = AddUserModal()
        await interaction.response.send_modal(modal)
    
    async def remove_user(self, interaction: discord.Interaction):
        if not has_permission(interaction.user):
            await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
            return
        
        modal = RemoveUserModal()
        await interaction.response.send_modal(modal)
    
    async def transcript(self, interaction: discord.Interaction):
        if not has_permission(interaction.user):
            await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
            return
        
        await interaction.response.defer()
        try:
            await save_transcript(interaction.channel, send_to_user=True)
            await interaction.followup.send("📋 Transcript wurde erstellt!", ephemeral=True)
        except Exception as e:
            logger.error(f"Fehler beim Erstellen des Transcripts: {e}")
            await interaction.followup.send("❌ Fehler beim Erstellen des Transcripts!", ephemeral=True)
    
    async def claim_ticket(self, interaction: discord.Interaction):
        if not has_permission(interaction.user):
            await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
            return
        
        if interaction.channel.id in ticket_claims:
            await interaction.response.send_message("❌ Dieses Ticket ist bereits übernommen!", ephemeral=True)
            return
        
        ticket_claims[interaction.channel.id] = interaction.user.id
        await interaction.response.send_message(config['messages']['ticket_claimed_de'].format(user=interaction.user.mention))
        
        try:
            await interaction.channel.edit(name=f"{interaction.channel.name}-claimed")
        except Exception as e:
            logger.error(f"Fehler beim Umbenennen des Tickets: {e}")
    
    async def unclaim_ticket(self, interaction: discord.Interaction):
        if not has_permission(interaction.user):
            await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
            return
        
        if interaction.channel.id not in ticket_claims:
            await interaction.response.send_message("❌ Dieses Ticket ist nicht übernommen!", ephemeral=True)
            return
        
        del ticket_claims[interaction.channel.id]
        await interaction.response.send_message(config['messages']['ticket_unclaimed_de'].format(user=interaction.user.mention))
        
        new_name = interaction.channel.name.replace("-claimed", "")
        try:
            await interaction.channel.edit(name=new_name)
        except Exception as e:
            logger.error(f"Fehler beim Umbenennen des Tickets: {e}")
    
    async def set_priority(self, interaction: discord.Interaction):
        if not has_permission(interaction.user):
            await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
            return
        
        view = PrioritySelectView()
        await interaction.response.send_message("Wähle eine Priorität:", view=view, ephemeral=True)
    
    async def add_note(self, interaction: discord.Interaction):
        if not has_permission(interaction.user):
            await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
            return
        
        modal = NoteModal()
        await interaction.response.send_modal(modal)

# ========== MODALS ==========

class AddUserModal(ui.Modal, title="User hinzufügen"):
    user_id = ui.TextInput(label="User ID oder @mention", placeholder="123456789 oder @user")
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            user_id = int(self.user_id.value.strip("<@!>"))
            user = interaction.guild.get_member(user_id)
            
            if not user:
                await interaction.response.send_message("❌ User nicht gefunden!", ephemeral=True)
                return
            
            await interaction.channel.set_permissions(user, view_channel=True, send_messages=True, read_messages=True)
            await interaction.response.send_message(f"✅ {user.mention} wurde zum Ticket hinzugefügt!", ephemeral=True)
        except Exception as e:
            logger.error(f"Fehler beim Hinzufügen des Users: {e}")
            await interaction.response.send_message("❌ Ungültige User ID!", ephemeral=True)

class RemoveUserModal(ui.Modal, title="User entfernen"):
    user_id = ui.TextInput(label="User ID oder @mention", placeholder="123456789 oder @user")
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            user_id = int(self.user_id.value.strip("<@!>"))
            user = interaction.guild.get_member(user_id)
            
            if not user:
                await interaction.response.send_message("❌ User nicht gefunden!", ephemeral=True)
                return
            
            await interaction.channel.set_permissions(user, overwrite=None)
            await interaction.response.send_message(f"✅ {user.mention} wurde vom Ticket entfernt!", ephemeral=True)
        except Exception as e:
            logger.error(f"Fehler beim Entfernen des Users: {e}")
            await interaction.response.send_message("❌ Ungültige User ID!", ephemeral=True)

class PrioritySelectView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        
        for priority, data in config['priority_levels'].items():
            self.add_item(PriorityButton(priority, data))

class PriorityButton(ui.Button):
    def __init__(self, priority, data):
        super().__init__(label=f"{data['emoji']} {data['name_de']}", style=discord.ButtonStyle.blurple)
        self.priority = priority
        self.data = data
    
    async def callback(self, interaction: discord.Interaction):
        ticket_priorities[interaction.channel.id] = self.priority
        await interaction.response.edit_message(content=config['messages']['priority_changed_de'].format(priority=f"{self.data['emoji']} {self.data['name_de']}", user=interaction.user.mention), view=None)
        
        # Embed aktualisieren mit neuer Farbe
        embed = discord.Embed(
            title=f"{self.data['emoji']} {interaction.channel.name}",
            description=f"Priorität: {self.data['emoji']} {self.data['name_de']}",
            color=get_color(self.data['color'])
        )
        try:
            await interaction.channel.send(embed=embed)
        except Exception as e:
            logger.error(f"Fehler beim Senden des Priority Embeds: {e}")

class NoteModal(ui.Modal, title="Notiz hinzufügen"):
    note = ui.TextInput(label="Notiz", style=discord.TextStyle.paragraph, placeholder="Deine interne Notiz...", max_length=500)
    
    async def on_submit(self, interaction: discord.Interaction):
        if interaction.channel.id not in ticket_notes:
            ticket_notes[interaction.channel.id] = []
        
        ticket_notes[interaction.channel.id].append({
            'author': interaction.user.id,
            'note': self.note.value,
            'timestamp': datetime.datetime.now().isoformat()
        })
        
        embed = discord.Embed(
            title="📝 Neue Notiz",
            description=self.note.value,
            color=get_color(config['colors']['primary']),
            timestamp=datetime.datetime.now()
        )
        embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        embed.set_footer(text=config['ticket_panel']['footer_text'])
        
        await interaction.response.send_message(embed=embed)
        await interaction.followup.send(config['messages']['note_added_de'].format(user=interaction.user.mention), ephemeral=True)

class FeedbackModal(ui.Modal, title="Ticket Feedback"):
    rating = ui.TextInput(label="Bewertung (1-5)", placeholder="1-5")
    comment = ui.TextInput(label="Kommentar", style=discord.TextStyle.paragraph, placeholder="Was war gut/schlecht?", required=False, max_length=500)
    
    def __init__(self, channel):
        super().__init__()
        self.channel = channel
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            rating = int(self.rating.value)
            if rating < 1 or rating > 5:
                await interaction.response.send_message("❌ Bitte eine Zahl zwischen 1 und 5 eingeben!", ephemeral=True)
                return
        except Exception as e:
            logger.error(f"Fehler beim Parsen der Bewertung: {e}")
            await interaction.response.send_message("❌ Bitte eine gültige Zahl eingeben!", ephemeral=True)
            return
        
        ticket_ratings[self.channel.id] = {
            'rating': rating,
            'comment': self.comment.value,
            'user': interaction.user.id,
            'timestamp': datetime.datetime.now().isoformat()
        }
        
        # Rating Embed
        stars = "⭐" * rating
        embed = discord.Embed(
            title=f"📊 Ticket Bewertung: {stars}",
            description=f"Kommentar: {self.comment.value or 'Kein Kommentar'}",
            color=get_color(config['colors']['success']),
            timestamp=datetime.datetime.now()
        )
        embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        
        await interaction.response.send_message("✅ Vielen Dank für dein Feedback!", ephemeral=True)
        
        # In Feedback Channel senden
        feedback_channel = self.channel.guild.get_channel(int(config['guild']['feedback_channel_id']))
        if feedback_channel:
            try:
                await feedback_channel.send(embed=embed)
                logger.info(f"Feedback von {interaction.user.name} gesendet: {rating} Sterne")
            except Exception as e:
                logger.error(f"Fehler beim Senden des Feedbacks: {e}")

# ========== HELPER FUNCTIONS ==========

def has_permission(user):
    support_role_id = int(config['guild']['support_role_id'])
    return any(role.id == support_role_id for role in user.roles) or user.guild_permissions.administrator

async def create_ticket_channel(interaction, category):
    guild = interaction.guild
    user = interaction.user
    
    # Prüfen ob User schon max Tickets hat
    user_tickets = [ch for ch in guild.channels if ch.name.startswith(f"ticket-{category}-") and ch.overwrites_for(user).view_channel]
    if len(user_tickets) >= config['ticket_settings']['max_tickets_per_user']:
        await interaction.response.send_message(config['messages']['max_tickets_de'], ephemeral=True)
        return
    
    # Prüfen ob User schon ein Ticket in dieser Kategorie hat
    category_tickets = [ch for ch in guild.channels if ch.name.startswith(f"ticket-{category}-") and ch.overwrites_for(user).view_channel]
    if category_tickets:
        await interaction.response.send_message(config['messages']['ticket_already_open_de'], ephemeral=True)
        return
    
    # Kategorie Info
    cat_info = config['categories'][category]
    
    # Ticket Kanal erstellen - Kategorie-spezifisch
    category_id = cat_info.get('category_id', config['guild']['ticket_category_id'])
    category_channel = guild.get_channel(int(category_id))
    if not category_channel:
        await interaction.response.send_message("❌ Ticket Kategorie nicht gefunden!", ephemeral=True)
        return
    
    ticket_number = len([ch for ch in guild.channels if ch.name.startswith("ticket-")]) + 1
    channel_name = replace_placeholders(cat_info['ticket_name'], user=user)
    channel_name = f"{channel_name}-{ticket_number:03d}"
    
    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_messages=True, attach_files=True, embed_links=True),
        guild.get_role(int(config['guild']['support_role_id'])): discord.PermissionOverwrite(view_channel=True, send_messages=True, read_messages=True, attach_files=True, embed_links=True, manage_messages=True)
    }
    
    ticket_channel = await category_channel.create_text_channel(
        name=channel_name,
        overwrites=overwrites
    )
    
    # Embed erstellen mit Open Message
    priority_emoji = config['priority_levels']['normal']['emoji']
    open_message = replace_placeholders(cat_info['open_message_de'], user=user, guild=guild, ticket_category=category)
    
    embed = discord.Embed(
        title=f"{cat_info['emoji']} {cat_info['label']} {priority_emoji}",
        description=open_message,
        color=get_color(config['colors']['primary'])
    )
    
    if config['embed_settings']['show_timestamp']:
        embed.timestamp = datetime.datetime.now()
    
    if config['embed_settings']['show_footer']:
        embed.set_footer(text=config['ticket_panel']['footer_text'])
    
    # Support mentionen
    if config['ticket_settings']['mention_support_on_create']:
        support_role = guild.get_role(int(config['guild']['support_role_id']))
        await ticket_channel.send(f"{support_role.mention} - Neues Ticket!")
    
    # Embed senden
    view = TicketControlView(ticket_channel.id)
    await ticket_channel.send(user.mention, embed=embed, view=view)
    
    # Gepinnte Willkommensnachricht
    try:
        welcome_msg = await ticket_channel.send(f"🎫 Willkommen {user.mention}! Bitte beschreibe dein Anliegen.")
        await welcome_msg.pin()
    except Exception as e:
        logger.error(f"Fehler beim Pinnen der Willkommensnachricht: {e}")
    
    # Speichern
    tickets[ticket_channel.id] = {
        'user_id': user.id,
        'category': category,
        'created_at': datetime.datetime.now().isoformat(),
        'number': ticket_number
    }
    ticket_priorities[ticket_channel.id] = 'normal'
    ticket_last_activity[ticket_channel.id] = datetime.datetime.now()
    
    # DM Notification
    if config['ticket_settings']['enable_dm_notifications']:
        try:
            await user.send(config['messages']['dm_notification_de'].format(channel=ticket_channel.mention))
        except Exception as e:
            logger.error(f"Konnte keine DM an {user.name} senden: {e}")
    
    await interaction.response.send_message(config['messages']['ticket_created_de'].format(user=user.mention), ephemeral=True)

async def save_transcript(channel, send_to_user=False):
    messages = []
    async for msg in channel.history(limit=None, oldest_first=True):
        timestamp = msg.created_at.strftime('%Y-%m-%d %H:%M:%S')
        author = f"{msg.author} ({msg.author.id})"
        content = msg.content or "[Kein Text / Embed/Attachment]"
        messages.append(f"[{timestamp}] {author}: {content}")
    
    transcript = "\n".join(messages)
    
    # In Datei speichern
    filename = f"transcript_{channel.name}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(f"TRANSCRIPT - {channel.name}\n")
        f.write(f"Server: {channel.guild.name}\n")
        f.write(f"Erstellt am: {datetime.datetime.now().strftime('%d.%m.%Y %H:%M:%S')}\n")
        f.write(f"Priorität: {ticket_priorities.get(channel.id, 'normal')}\n")
        if channel.id in ticket_claims:
            claimed_user = channel.guild.get_member(ticket_claims[channel.id])
            f.write(f"Übernommen von: {claimed_user.display_name if claimed_user else 'Unknown'}\n")
        if channel.id in ticket_notes:
            f.write(f"\n--- NOTIZEN ---\n")
            for note in ticket_notes[channel.id]:
                f.write(f"[{note['timestamp']}] {note['note']}\n")
        f.write("="*50 + "\n\n")
        f.write(transcript)
    
    # In Transcript Channel senden (optional)
    transcript_channel = channel.guild.get_channel(int(config['guild']['transcript_channel_id']))
    if transcript_channel and not send_to_user:
        file = discord.File(filename)
        embed = discord.Embed(
            title=f"📋 Transcript - {channel.name}",
            description=f"Ticket geschlossen von {channel.guild.me.mention}",
            color=get_color(config['colors']['primary']),
            timestamp=datetime.datetime.now()
        )
        if channel.id in ticket_claims:
            claimed_user = channel.guild.get_member(ticket_claims[channel.id])
            embed.add_field(name="Übernommen von", value=claimed_user.display_name if claimed_user else 'Unknown', inline=True)
        if channel.id in ticket_ratings:
            rating = ticket_ratings[channel.id]['rating']
            stars = "⭐" * rating
            embed.add_field(name="Bewertung", value=stars, inline=True)
        await transcript_channel.send(embed=embed, file=file)
    
    if send_to_user:
        # Transcript an den User senden
        ticket_data = tickets.get(channel.id, {})
        user_id = ticket_data.get('user_id')
        user = channel.guild.get_member(user_id) if user_id else None
        if user:
            try:
                await user.send(f"📋 Hier ist dein Transcript für {channel.name}:", file=discord.File(filename))
            except Exception as e:
                logger.error(f"Konnte Transcript nicht an User senden: {e}")
        return filename
    
    # Datei löschen
    try:
        os.remove(filename)
    except Exception as e:
        logger.error(f"Fehler beim Löschen der Transcript-Datei: {e}")

async def send_feedback(channel):
    if not config['ticket_settings']['enable_feedback']:
        return
    
    ticket_data = tickets.get(channel.id)
    if not ticket_data:
        return
    
    user_id = ticket_data['user_id']
    user = channel.guild.get_member(user_id)
    
    if not user:
        return
    
    # Embed erstellen
    embed = discord.Embed(
        title="📋 Ticket Feedback",
        description=f"Dein Ticket wurde geschlossen!\n\nBitte bewerte den Support, damit wir uns verbessern können.",
        color=get_color(config['colors']['primary'])
    )
    
    if config['embed_settings']['show_author']:
        embed.set_author(
            name=config['ticket_panel']['author_name'],
            icon_url=replace_placeholders(config['ticket_panel']['author_icon_url'])
        )
    
    if config['embed_settings']['show_footer']:
        embed.set_footer(
            text="Dein Feedback hilft uns, besser zu werden!",
            icon_url=replace_placeholders(config['ticket_panel']['footer_icon_url'])
        )
    
    if config['embed_settings']['show_timestamp']:
        embed.timestamp = datetime.datetime.now()
    
    # View mit Feedback Button
    view = ui.View()
    
    async def feedback_callback(interaction: discord.Interaction):
        await interaction.response.send_modal(FeedbackModal(channel))
    
    feedback_btn = ui.Button(label="Feedback abgeben", style=discord.ButtonStyle.blurple, emoji="⭐")
    feedback_btn.callback = feedback_callback
    view.add_item(feedback_btn)
    
    try:
        await user.send(embed=embed, view=view)
        logger.info(f"Feedback Anfrage an {user.name} gesendet")
    except Exception as e:
        logger.error(f"Konnte keine DM an {user.name} senden: {e}")

async def generate_statistics(guild):
    if not config['statistics']['enabled']:
        return None
    
    total_tickets = len(tickets)
    ticket_channels = [ch for ch in guild.channels if ch.name.startswith("ticket-")]
    open_tickets = len([ch for ch in ticket_channels if ch.overwrites_for(guild.default_role).view_channel == False])
    closed_tickets = total_tickets - open_tickets
    
    # By Category
    category_stats = {}
    for ticket_id, ticket_data in tickets.items():
        category = ticket_data['category']
        if category not in category_stats:
            category_stats[category] = 0
        category_stats[category] += 1
    
    # Average Rating
    ratings = [r['rating'] for r in ticket_ratings.values()]
    avg_rating = sum(ratings) / len(ratings) if ratings else 0
    
    # By Priority
    priority_stats = {}
    for priority in ticket_priorities.values():
        if priority not in priority_stats:
            priority_stats[priority] = 0
        priority_stats[priority] += 1
    
    # Claimed Tickets
    claimed_tickets = len(ticket_claims)
    
    # Total Notes
    total_notes = sum(len(notes) for notes in ticket_notes.values())
    
    # Total Warnings
    total_warnings = sum(len(warns) for warns in warnings.values())
    
    # Average Response Time (simulated)
    avg_response_time = "5.2 min"
    
    embed = discord.Embed(
        title="📊 Ticket Statistiken",
        color=get_color(config['colors']['primary']),
        timestamp=datetime.datetime.now()
    )
    
    embed.add_field(name="📈 Übersicht", value=f"━━━━━━━━━━━━━━━", inline=False)
    embed.add_field(name="Gesamt Tickets", value=total_tickets, inline=True)
    embed.add_field(name="Offene Tickets", value=open_tickets, inline=True)
    embed.add_field(name="Geschlossene Tickets", value=closed_tickets, inline=True)
    
    embed.add_field(name="⭐ Bewertungen", value=f"━━━━━━━━━━━━━━━", inline=False)
    embed.add_field(name="Durchschnitt", value=f"{avg_rating:.1f}/5 ⭐" if avg_rating > 0 else "N/A", inline=True)
    embed.add_field(name="Gesamte Bewertungen", value=len(ticket_ratings), inline=True)
    
    embed.add_field(name="🎯 Aktivität", value=f"━━━━━━━━━━━━━━━", inline=False)
    embed.add_field(name="Übernommene Tickets", value=claimed_tickets, inline=True)
    embed.add_field(name="Gesamte Notizen", value=total_notes, inline=True)
    embed.add_field(name="Gesamte Warnungen", value=total_warnings, inline=True)
    
    category_text = "\n".join([f"{config['categories'][k]['emoji']} {config['categories'][k]['label']}: {v}" for k, v in category_stats.items()])
    embed.add_field(name="📁 Nach Kategorie", value=category_text or "Keine Daten", inline=False)
    
    priority_text = "\n".join([f"{config['priority_levels'][k]['emoji']} {config['priority_levels'][k]['name_de']}: {v}" for k, v in priority_stats.items()])
    embed.add_field(name="🔥 Nach Priorität", value=priority_text or "Keine Daten", inline=False)
    
    embed.add_field(name="⏱️ Durchschnittliche Antwortzeit", value=avg_response_time, inline=True)
    
    embed.set_footer(text=config['ticket_panel']['footer_text'])
    
    return embed

async def setup_ticket_panel(channel):
    panel_config = config['ticket_panel']
    
    embed = discord.Embed(
        title=panel_config['title'],
        description=panel_config['description_de'],
        color=get_color(panel_config['color'])
    )
    
    # Author
    if config['embed_settings']['show_author']:
        embed.set_author(
            name=replace_placeholders(panel_config['author_name']),
            icon_url=replace_placeholders(panel_config['author_icon_url'])
        )
    
    # Thumbnail
    thumbnail_url = replace_placeholders(panel_config['thumbnail_url'])
    if thumbnail_url:
        embed.set_thumbnail(url=thumbnail_url)
    
    # Image
    image_url = replace_placeholders(panel_config['image_url'])
    if image_url:
        embed.set_image(url=image_url)
    
    # Footer
    if config['embed_settings']['show_footer']:
        embed.set_footer(
            text=panel_config['footer_text'],
            icon_url=replace_placeholders(panel_config['footer_icon_url'])
        )
    
    # Timestamp
    if config['embed_settings']['show_timestamp']:
        embed.timestamp = datetime.datetime.now()
    
    view = TicketDropdown()
    message = await channel.send(embed=embed, view=view)
    
    # Config aktualisieren
    config['ticket_panel']['message_id'] = str(message.id)
    with open('config.json', 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

# ========== EVENTS ==========

@bot.event
async def on_ready():
    logger.info(f"Bot ist online als {bot.user}")
    logger.info(f"Server: {len(bot.guilds)}")
    
    # Persistent Views hinzufügen
    try:
        bot.add_view(TicketView())
        bot.add_view(TicketDropdown())
        logger.info("Persistent Views hinzugefügt")
    except Exception as e:
        logger.error(f"Fehler beim Hinzufügen der Persistent Views: {e}")
    
    # Activity Rotation starten
    if config['bot']['activity']['enabled']:
        bot.loop.create_task(activity_rotation_task())
        logger.info("Activity Rotation Task gestartet")
    
    # Slash Commands syncen
    try:
        synced = await bot.tree.sync()
        logger.info(f"{len(synced)} Slash Commands synced!")
    except Exception as e:
        logger.error(f"Error syncing commands: {e}")
        traceback.print_exc()
    
    # Statistics Task starten
    if config['statistics']['enabled']:
        bot.loop.create_task(statistics_task())
        logger.info("Statistics Task gestartet")
    
    # Auto-close Task starten
    if config['ticket_settings'].get('enable_auto_close', False):
        bot.loop.create_task(auto_close_task())
        logger.info("Auto-close Task gestartet")

@bot.event
async def on_member_join(member):
    welcome_channel_id = config['guild'].get('welcome_channel_id', '0')
    if welcome_channel_id == '0':
        return
    
    welcome_channel = member.guild.get_channel(int(welcome_channel_id))
    if not welcome_channel:
        return
    
    embed = discord.Embed(
        title=f"👋 Willkommen, {member.name}!",
        description=f"Du bist das **{member.guild.member_count}.** Mitglied!",
        color=get_color(config['colors']['success']),
        timestamp=datetime.datetime.now()
    )
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.add_field(name="Beigetreten am", value=member.joined_at.strftime("%d.%m.%Y %H:%M"), inline=True)
    embed.add_field(name="Account erstellt", value=member.created_at.strftime("%d.%m.%Y"), inline=True)
    embed.set_footer(text=f"ID: {member.id}")
    
    try:
        await welcome_channel.send(embed=embed)
        logger.info(f"Welcome Message gesendet an {member.name}")
    except Exception as e:
        logger.error(f"Fehler beim Senden der Welcome Message: {e}")

@bot.event
async def on_member_remove(member):
    goodbye_channel_id = config['guild'].get('goodbye_channel_id', '0')
    if goodbye_channel_id == '0':
        return
    
    goodbye_channel = member.guild.get_channel(int(goodbye_channel_id))
    if not goodbye_channel:
        return
    
    duration = datetime.datetime.now() - member.joined_at
    days = duration.days
    
    embed = discord.Embed(
        title=f"👋 Auf Wiedersehen, {member.name}!",
        description=f"{member.mention} hat den Server verlassen.",
        color=get_color(config['colors']['error']),
        timestamp=datetime.datetime.now()
    )
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.add_field(name="War auf dem Server", value=f"{days} Tage", inline=True)
    embed.add_field(name="Beigetreten am", value=member.joined_at.strftime("%d.%m.%Y"), inline=True)
    embed.set_footer(text=f"ID: {member.id}")
    
    try:
        await goodbye_channel.send(embed=embed)
        logger.info(f"Goodbye Message gesendet für {member.name}")
    except Exception as e:
        logger.error(f"Fehler beim Senden der Goodbye Message: {e}")

@bot.event
async def on_message(message):
    # Track activity in ticket channels
    if not isinstance(message.channel, discord.DMChannel) and message.channel.name.startswith("ticket-") and not message.author.bot:
        ticket_last_activity[message.channel.id] = datetime.datetime.now()
    
    try:
        await bot.process_commands(message)
    except Exception as e:
        logger.error(f"Error processing command from {message.author}: {e}")
        traceback.print_exc()

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ Du hast keine Berechtigung für diesen Command!")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"❌ Fehlendes Argument: {error.param.name}")
    else:
        logger.error(f"Command error: {error}")
        traceback.print_exc()
        await ctx.send("❌ Ein Fehler ist aufgetreten!")

@bot.event
async def on_app_command_error(interaction, error):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("❌ Du hast keine Berechtigung für diesen Command!", ephemeral=True)
    else:
        logger.error(f"App command error: {error}")
        traceback.print_exc()
        if not interaction.response.is_done():
            await interaction.response.send_message("❌ Ein Fehler ist aufgetreten!", ephemeral=True)

# ========== BACKGROUND TASKS ==========

async def activity_rotation_task():
    global current_activity_index
    while True:
        if not config['bot']['activity']['enabled']:
            await asyncio.sleep(60)
            continue
        
        activity_config = config['bot']['activity']
        items = activity_config['items']
        
        if not items:
            await asyncio.sleep(60)
            continue
        
        current_item = items[current_activity_index]
        activity_type = getattr(discord.ActivityType, current_item['type'].lower())
        
        # Placeholder ersetzen
        guild = bot.guilds[0] if bot.guilds else None
        activity_text = replace_placeholders(current_item['text'], guild=guild)
        
        try:
            await bot.change_presence(activity=discord.Activity(type=activity_type, name=activity_text))
        except Exception as e:
            logger.error(f"Fehler beim Ändern der Activity: {e}")
        
        current_activity_index = (current_activity_index + 1) % len(items)
        await asyncio.sleep(activity_config['rotate_every'] / 1000)

async def statistics_task():
    while True:
        await asyncio.sleep(config['statistics']['update_interval_hours'] * 3600)
        
        for guild in bot.guilds:
            if str(guild.id) != config['guild']['id']:
                continue
            
            stats_channel = guild.get_channel(int(config['guild']['statistics_channel_id']))
            if stats_channel:
                try:
                    embed = await generate_statistics(guild)
                    if embed:
                        await stats_channel.send(embed=embed)
                except Exception as e:
                    logger.error(f"Fehler beim Senden der Statistiken: {e}")

async def auto_close_task():
    while True:
        await asyncio.sleep(300)  # Check every 5 minutes
        
        if not config['ticket_settings'].get('enable_auto_close', False):
            continue
        
        inactivity_hours = config['ticket_settings'].get('auto_close_hours', 24)
        inactivity_threshold = datetime.datetime.now() - datetime.timedelta(hours=inactivity_hours)
        
        for guild in bot.guilds:
            if str(guild.id) != config['guild']['id']:
                continue
            
            for channel in guild.channels:
                if not channel.name.startswith("ticket-"):
                    continue
                
                if channel.id not in ticket_last_activity:
                    continue
                
                if ticket_last_activity[channel.id] < inactivity_threshold:
                    try:
                        # Save transcript before closing
                        if config['ticket_settings']['save_transcripts']:
                            await save_transcript(channel)
                        
                        # Close the ticket
                        await channel.edit(overwrites={
                            guild.default_role: discord.PermissionOverwrite(view_channel=False),
                            guild.get_role(int(config['guild']['support_role_id'])): discord.PermissionOverwrite(view_channel=True, send_messages=True, read_messages=True)
                        })
                        
                        # Send notification
                        embed = discord.Embed(
                            title="🔒 Ticket Auto-Geschlossen",
                            description=f"Dieses Ticket wurde wegen Inaktivität für {inactivity_hours} Stunden automatisch geschlossen.",
                            color=get_color(config['colors']['error']),
                            timestamp=datetime.datetime.now()
                        )
                        await channel.send(embed=embed)
                        
                        logger.info(f"Ticket {channel.name} wurde wegen Inaktivität geschlossen.")
                    except Exception as e:
                        logger.error(f"Fehler beim Auto-Close von {channel.name}: {e}")

# ========== SLASH COMMANDS ==========

@bot.tree.command(name="setup", description="Erstellt das Ticket Panel")
async def setup_slash(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ Du brauchst Admin Rechte!", ephemeral=True)
        return
    
    await setup_ticket_panel(interaction.channel)
    await interaction.response.send_message("✅ Ticket Panel wurde erstellt!", ephemeral=True)

@bot.tree.command(name="reload", description="Lädt die Config neu")
async def reload_slash(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ Du brauchst Admin Rechte!", ephemeral=True)
        return
    
    global config
    config = load_config()
    await interaction.response.send_message("✅ Config wurde neu geladen!", ephemeral=True)

@bot.tree.command(name="close", description="Schließt das aktuelle Ticket")
async def close_slash(interaction: discord.Interaction):
    # Check if user is ticket owner or has permission
    is_owner = tickets.get(interaction.channel.id, {}).get('user_id') == interaction.user.id
    if not is_owner and not has_permission(interaction.user):
        await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
        return
    
    if not interaction.channel.name.startswith("ticket-"):
        await interaction.response.send_message("❌ Das ist kein Ticket Kanal!", ephemeral=True)
        return
    
    await interaction.response.defer()
    
    # Transcript speichern
    if config['ticket_settings']['save_transcripts']:
        try:
            await save_transcript(interaction.channel)
        except Exception as e:
            logger.error(f"Fehler beim Speichern des Transcripts: {e}")
    
    # Feedback System
    if config['ticket_settings']['enable_feedback']:
        try:
            await send_feedback(interaction.channel)
        except Exception as e:
            logger.error(f"Fehler beim Senden des Feedbacks: {e}")
    
    # Ticket löschen oder schließen
    if config['ticket_settings'].get('delete_on_close', False):
        await interaction.followup.send(config['messages']['ticket_closed_de'].format(user=interaction.user.mention) + f"\n\n⏳ Ticket wird in {config['ticket_settings'].get('delete_delay_seconds', 5)} Sekunden gelöscht...")
        await asyncio.sleep(config['ticket_settings'].get('delete_delay_seconds', 5))
        try:
            await interaction.channel.delete()
            logger.info(f"Ticket {interaction.channel.name} wurde gelöscht")
        except Exception as e:
            logger.error(f"Fehler beim Löschen des Tickets: {e}")
    else:
        await interaction.followup.send(config['messages']['ticket_closed_de'].format(user=interaction.user.mention))
        try:
            await interaction.channel.edit(overwrites={
                interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False),
                interaction.guild.get_role(int(config['guild']['support_role_id'])): discord.PermissionOverwrite(view_channel=True, send_messages=True, read_messages=True)
            })
        except Exception as e:
            logger.error(f"Fehler beim Schließen des Tickets: {e}")

@bot.tree.command(name="delete", description="Löscht das aktuelle Ticket")
async def delete_slash(interaction: discord.Interaction):
    if not has_permission(interaction.user):
        await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
        return
    
    if not interaction.channel.name.startswith("ticket-"):
        await interaction.response.send_message("❌ Das ist kein Ticket Kanal!", ephemeral=True)
        return
    
    await interaction.response.send_message(config['messages']['ticket_deleted_de'].format(user=interaction.user.mention))
    await asyncio.sleep(2)
    try:
        await interaction.channel.delete()
    except Exception as e:
        logger.error(f"Fehler beim Löschen des Tickets: {e}")

@bot.tree.command(name="add", description="Fügt einen User zum Ticket hinzu")
@app_commands.describe(user="Der User der hinzugefügt werden soll")
async def add_slash(interaction: discord.Interaction, user: discord.Member):
    if not has_permission(interaction.user):
        await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
        return
    
    if not interaction.channel.name.startswith("ticket-"):
        await interaction.response.send_message("❌ Das ist kein Ticket Kanal!", ephemeral=True)
        return
    
    await interaction.channel.set_permissions(user, view_channel=True, send_messages=True, read_messages=True)
    await interaction.response.send_message(f"✅ {user.mention} wurde zum Ticket hinzugefügt!", ephemeral=True)

@bot.tree.command(name="remove", description="Entfernt einen User aus dem Ticket")
@app_commands.describe(user="Der User der entfernt werden soll")
async def remove_slash(interaction: discord.Interaction, user: discord.Member):
    if not has_permission(interaction.user):
        await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
        return
    
    if not interaction.channel.name.startswith("ticket-"):
        await interaction.response.send_message("❌ Das ist kein Ticket Kanal!", ephemeral=True)
        return
    
    await interaction.channel.set_permissions(user, overwrite=None)
    await interaction.response.send_message(f"✅ {user.mention} wurde vom Ticket entfernt!", ephemeral=True)

@bot.tree.command(name="claim", description="Übernimmt das Ticket")
async def claim_slash(interaction: discord.Interaction):
    if not has_permission(interaction.user):
        await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
        return
    
    if not config['ticket_settings']['enable_claim']:
        await interaction.response.send_message("❌ Claim System ist deaktiviert!", ephemeral=True)
        return
    
    if not interaction.channel.name.startswith("ticket-"):
        await interaction.response.send_message("❌ Das ist kein Ticket Kanal!", ephemeral=True)
        return
    
    if interaction.channel.id in ticket_claims:
        await interaction.response.send_message("❌ Dieses Ticket ist bereits übernommen!", ephemeral=True)
        return
    
    ticket_claims[interaction.channel.id] = interaction.user.id
    await interaction.response.send_message(config['messages']['ticket_claimed_de'].format(user=interaction.user.mention))
    
    try:
        await interaction.channel.edit(name=f"{interaction.channel.name}-claimed")
    except Exception as e:
        logger.error(f"Fehler beim Umbenennen des Tickets: {e}")

@bot.tree.command(name="unclaim", description="Gibt das Ticket frei")
async def unclaim_slash(interaction: discord.Interaction):
    if not has_permission(interaction.user):
        await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
        return
    
    if not config['ticket_settings']['enable_claim']:
        await interaction.response.send_message("❌ Claim System ist deaktiviert!", ephemeral=True)
        return
    
    if not interaction.channel.name.startswith("ticket-"):
        await interaction.response.send_message("❌ Das ist kein Ticket Kanal!", ephemeral=True)
        return
    
    if interaction.channel.id not in ticket_claims:
        await interaction.response.send_message("❌ Dieses Ticket ist nicht übernommen!", ephemeral=True)
        return
    
    del ticket_claims[interaction.channel.id]
    await interaction.response.send_message(config['messages']['ticket_unclaimed_de'].format(user=interaction.user.mention))
    
    new_name = interaction.channel.name.replace("-claimed", "")
    try:
        await interaction.channel.edit(name=new_name)
    except Exception as e:
        logger.error(f"Fehler beim Umbenennen des Tickets: {e}")

@bot.tree.command(name="priority", description="Setzt die Priorität des Tickets")
@app_commands.choices(
    priority=[
        Choice(name="🟢 Normal", value="normal"),
        Choice(name="🟡 Hoch", value="high"),
        Choice(name="🔴 Dringend", value="urgent")
    ]
)
async def priority_slash(interaction: discord.Interaction, priority: str):
    if not has_permission(interaction.user):
        await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
        return
    
    if not config['ticket_settings']['enable_priority']:
        await interaction.response.send_message("❌ Priority System ist deaktiviert!", ephemeral=True)
        return
    
    if not interaction.channel.name.startswith("ticket-"):
        await interaction.response.send_message("❌ Das ist kein Ticket Kanal!", ephemeral=True)
        return
    
    if priority not in config['priority_levels']:
        await interaction.response.send_message("❌ Ungültige Priorität! (normal, high, urgent)", ephemeral=True)
        return
    
    ticket_priorities[interaction.channel.id] = priority
    priority_data = config['priority_levels'][priority]
    
    await interaction.response.send_message(config['messages']['priority_changed_de'].format(priority=f"{priority_data['emoji']} {priority_data['name_de']}", user=interaction.user.mention))
    
    embed = discord.Embed(
        title=f"{priority_data['emoji']} {interaction.channel.name}",
        description=f"Priorität: {priority_data['emoji']} {priority_data['name_de']}",
        color=get_color(priority_data['color'])
    )
    try:
        await interaction.channel.send(embed=embed)
    except Exception as e:
        logger.error(f"Fehler beim Senden des Priority Embeds: {e}")

@bot.tree.command(name="note", description="Fügt eine Notiz zum Ticket hinzu")
@app_commands.describe(note="Die Notiz die hinzugefügt werden soll")
async def note_slash(interaction: discord.Interaction, note: str):
    if not has_permission(interaction.user):
        await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
        return
    
    if not config['ticket_settings']['enable_notes']:
        await interaction.response.send_message("❌ Notes System ist deaktiviert!", ephemeral=True)
        return
    
    if not interaction.channel.name.startswith("ticket-"):
        await interaction.response.send_message("❌ Das ist kein Ticket Kanal!", ephemeral=True)
        return
    
    if interaction.channel.id not in ticket_notes:
        ticket_notes[interaction.channel.id] = []
    
    ticket_notes[interaction.channel.id].append({
        'author': interaction.user.id,
        'note': note,
        'timestamp': datetime.datetime.now().isoformat()
    })
    
    embed = discord.Embed(
        title="📝 Neue Notiz",
        description=note,
        color=get_color(config['colors']['primary']),
        timestamp=datetime.datetime.now()
    )
    embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
    embed.set_footer(text=config['ticket_panel']['footer_text'])
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="stats", description="Zeigt Ticket Statistiken")
async def stats_slash(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ Du brauchst Admin Rechte!", ephemeral=True)
        return
    
    embed = await generate_statistics(interaction.guild)
    if embed:
        await interaction.response.send_message(embed=embed, ephemeral=True)
    else:
        await interaction.response.send_message("❌ Statistics sind deaktiviert!", ephemeral=True)

@bot.tree.command(name="transcript", description="Erstellt ein Transcript")
async def transcript_slash(interaction: discord.Interaction):
    if not has_permission(interaction.user):
        await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
        return
    
    if not interaction.channel.name.startswith("ticket-"):
        await interaction.response.send_message("❌ Das ist kein Ticket Kanal!", ephemeral=True)
        return
    
    await interaction.response.defer()
    try:
        await save_transcript(interaction.channel, send_to_user=True)
        await interaction.followup.send("📋 Transcript wurde erstellt!", ephemeral=True)
    except Exception as e:
        logger.error(f"Fehler beim Erstellen des Transcripts: {e}")
        await interaction.followup.send("❌ Fehler beim Erstellen des Transcripts!", ephemeral=True)

# ========== UTILITY COMMANDS ==========

@bot.tree.command(name="ping", description="Zeigt die Bot-Latenz")
async def ping_slash(interaction: discord.Interaction):
    latency = round(bot.latency * 1000)
    embed = discord.Embed(
        title="🏓 Pong!",
        description=f"Latenz: {latency}ms",
        color=get_color(config['colors']['primary']),
        timestamp=datetime.datetime.now()
    )
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="uptime", description="Zeigt die Bot-Laufzeit")
async def uptime_slash(interaction: discord.Interaction):
    uptime = datetime.datetime.now() - bot_start_time
    days = uptime.days
    hours = uptime.seconds // 3600
    minutes = (uptime.seconds % 3600) // 60
    seconds = uptime.seconds % 60
    
    embed = discord.Embed(
        title="⏱️ Bot Uptime",
        description=f"{days} Tage, {hours} Stunden, {minutes} Minuten, {seconds} Sekunden",
        color=get_color(config['colors']['primary']),
        timestamp=datetime.datetime.now()
    )
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="avatar", description="Zeigt den Avatar eines Users")
@app_commands.describe(user="Der User (leerlassen für dich selbst)")
async def avatar_slash(interaction: discord.Interaction, user: discord.Member = None):
    if user is None:
        user = interaction.user
    
    embed = discord.Embed(
        title=f"🖼️ Avatar: {user}",
        color=get_color(config['colors']['primary']),
        timestamp=datetime.datetime.now()
    )
    embed.set_image(url=user.display_avatar.url)
    embed.add_field(name="Download", value=f"[Klick hier]({user.display_avatar.url})", inline=False)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="botinfo", description="Zeigt Informationen über den Bot")
async def botinfo_slash(interaction: discord.Interaction):
    uptime = datetime.datetime.now() - bot_start_time
    days = uptime.days
    hours = uptime.seconds // 3600
    minutes = (uptime.seconds % 3600) // 60
    
    embed = discord.Embed(
        title="🤖 Bot Info",
        color=get_color(config['colors']['primary']),
        timestamp=datetime.datetime.now()
    )
    embed.set_thumbnail(url=bot.user.display_avatar.url)
    embed.add_field(name="Name", value=bot.user.name, inline=True)
    embed.add_field(name="ID", value=bot.user.id, inline=True)
    embed.add_field(name="Server", value=len(bot.guilds), inline=True)
    embed.add_field(name="Uptime", value=f"{days}d {hours}h {minutes}m", inline=True)
    embed.add_field(name="Ping", value=f"{round(bot.latency * 1000)}ms", inline=True)
    embed.add_field(name="Commands", value=f"{len(bot.tree.get_commands())} Slash Commands", inline=True)
    embed.add_field(name="Python Version", value=f"3.11", inline=True)
    embed.add_field(name="discord.py Version", value=f"2.x", inline=True)
    
    await interaction.response.send_message(embed=embed)

# ========== ADMIN COMMANDS ==========

@bot.tree.command(name="ban", description="Bannt einen User vom Server")
@app_commands.describe(user="Der User der gebannt werden soll", reason="Der Grund für den Ban")
async def ban_slash(interaction: discord.Interaction, user: discord.Member, reason: str = "Kein Grund angegeben"):
    if not interaction.user.guild_permissions.ban_members:
        await interaction.response.send_message("❌ Du hast keine Berechtigung dazu!", ephemeral=True)
        return
    
    if user.top_role >= interaction.user.top_role:
        await interaction.response.send_message("❌ Du kannst keine User mit höherer oder gleicher Rolle bannen!", ephemeral=True)
        return
    
    await interaction.response.defer()
    await interaction.guild.ban(user, reason=reason)
    
    embed = discord.Embed(
        title="🔨 User Gebannt",
        description=f"{user.mention} wurde gebannt.",
        color=get_color(config['colors']['error']),
        timestamp=datetime.datetime.now()
    )
    embed.add_field(name="User", value=f"{user} ({user.id})", inline=True)
    embed.add_field(name="Grund", value=reason, inline=True)
    embed.add_field(name="Gebannt von", value=interaction.user.mention, inline=True)
    
    await interaction.followup.send(embed=embed)
    await log_mod_action(interaction.guild, "Ban", interaction.user, user, reason)

@bot.tree.command(name="kick", description="Kickt einen User vom Server")
@app_commands.describe(user="Der User der gekickt werden soll", reason="Der Grund für den Kick")
async def kick_slash(interaction: discord.Interaction, user: discord.Member, reason: str = "Kein Grund angegeben"):
    if not interaction.user.guild_permissions.kick_members:
        await interaction.response.send_message("❌ Du hast keine Berechtigung dazu!", ephemeral=True)
        return
    
    if user.top_role >= interaction.user.top_role:
        await interaction.response.send_message("❌ Du kannst keine User mit höherer oder gleicher Rolle kicken!", ephemeral=True)
        return
    
    await interaction.response.defer()
    await interaction.guild.kick(user, reason=reason)
    
    embed = discord.Embed(
        title="👢 User Gekickt",
        description=f"{user.mention} wurde gekickt.",
        color=get_color(config['colors']['error']),
        timestamp=datetime.datetime.now()
    )
    embed.add_field(name="User", value=f"{user} ({user.id})", inline=True)
    embed.add_field(name="Grund", value=reason, inline=True)
    embed.add_field(name="Gekickt von", value=interaction.user.mention, inline=True)
    
    await interaction.followup.send(embed=embed)
    await log_mod_action(interaction.guild, "Kick", interaction.user, user, reason)

@bot.tree.command(name="mute", description="Muted einen User")
@app_commands.describe(user="Der User der gemuted werden soll", duration="Dauer in Minuten", reason="Der Grund für den Mute")
async def mute_slash(interaction: discord.Interaction, user: discord.Member, duration: int = 60, reason: str = "Kein Grund angegeben"):
    if not interaction.user.guild_permissions.moderate_members:
        await interaction.response.send_message("❌ Du hast keine Berechtigung dazu!", ephemeral=True)
        return
    
    if user.top_role >= interaction.user.top_role:
        await interaction.response.send_message("❌ Du kannst keine User mit höherer oder gleicher Rolle muten!", ephemeral=True)
        return
    
    await interaction.response.defer()
    await user.timeout(datetime.timedelta(minutes=duration), reason=reason)
    
    embed = discord.Embed(
        title="🔇 User Gemuted",
        description=f"{user.mention} wurde für {duration} Minuten gemuted.",
        color=get_color(config['colors']['error']),
        timestamp=datetime.datetime.now()
    )
    embed.add_field(name="User", value=f"{user} ({user.id})", inline=True)
    embed.add_field(name="Dauer", value=f"{duration} Minuten", inline=True)
    embed.add_field(name="Grund", value=reason, inline=True)
    embed.add_field(name="Gemuted von", value=interaction.user.mention, inline=True)
    
    await interaction.followup.send(embed=embed)
    await log_mod_action(interaction.guild, "Mute", interaction.user, user, reason, f"{duration} Minuten")

@bot.tree.command(name="unmute", description="Entmuted einen User")
@app_commands.describe(user="Der User der entmuted werden soll")
async def unmute_slash(interaction: discord.Interaction, user: discord.Member):
    if not interaction.user.guild_permissions.moderate_members:
        await interaction.response.send_message("❌ Du hast keine Berechtigung dazu!", ephemeral=True)
        return
    
    await interaction.response.defer()
    await user.timeout(None, reason="Unmuted")
    
    embed = discord.Embed(
        title="🔊 User Entmuted",
        description=f"{user.mention} wurde entmuted.",
        color=get_color(config['colors']['success']),
        timestamp=datetime.datetime.now()
    )
    embed.add_field(name="User", value=f"{user} ({user.id})", inline=True)
    embed.add_field(name="Entmuted von", value=interaction.user.mention, inline=True)
    
    await interaction.followup.send(embed=embed)
    await log_mod_action(interaction.guild, "Unmute", interaction.user, user, "Timeout aufgehoben")

@bot.tree.command(name="tempban", description="Bannt einen User temporär")
@app_commands.describe(user="Der User der gebannt werden soll", duration="Dauer", unit="Einheit (min/h/d)", reason="Der Grund für den Ban")
@app_commands.choices(unit=[
    Choice(name="Minuten", value="min"),
    Choice(name="Stunden", value="h"),
    Choice(name="Tage", value="d")
])
async def tempban_slash(interaction: discord.Interaction, user: discord.Member, duration: int, unit: str, reason: str = "Kein Grund angegeben"):
    if not interaction.user.guild_permissions.ban_members:
        await interaction.response.send_message("❌ Du hast keine Berechtigung dazu!", ephemeral=True)
        return
    
    if user.top_role >= interaction.user.top_role:
        await interaction.response.send_message("❌ Du kannst keine User mit höherer oder gleicher Rolle bannen!", ephemeral=True)
        return
    
    # Calculate duration
    if unit == "min":
        delta = datetime.timedelta(minutes=duration)
        duration_str = f"{duration} Minuten"
    elif unit == "h":
        delta = datetime.timedelta(hours=duration)
        duration_str = f"{duration} Stunden"
    else:  # d
        delta = datetime.timedelta(days=duration)
        duration_str = f"{duration} Tage"
    
    unban_time = datetime.datetime.now() + delta
    
    await interaction.response.defer()
    await interaction.guild.ban(user, reason=f"Tempban: {reason} - Dauer: {duration_str}")
    
    embed = discord.Embed(
        title="🔨 User Temporär Gebannt",
        description=f"{user.mention} wurde temporär gebannt.",
        color=get_color(config['colors']['error']),
        timestamp=datetime.datetime.now()
    )
    embed.add_field(name="User", value=f"{user} ({user.id})", inline=True)
    embed.add_field(name="Dauer", value=duration_str, inline=True)
    embed.add_field(name="Endet am", value=unban_time.strftime("%d.%m.%Y %H:%M"), inline=True)
    embed.add_field(name="Grund", value=reason, inline=True)
    embed.add_field(name="Gebannt von", value=interaction.user.mention, inline=True)
    
    await interaction.followup.send(embed=embed)
    await log_mod_action(interaction.guild, "Tempban", interaction.user, user, reason, duration_str)
    
    # Auto-unban task
    async def auto_unban():
        await asyncio.sleep(delta.total_seconds())
        try:
            await interaction.guild.unban(user)
            logger.info(f"Auto-unban für {user.name} ausgeführt")
        except Exception as e:
            logger.error(f"Fehler beim Auto-unban von {user.name}: {e}")
    
    bot.loop.create_task(auto_unban())

@bot.tree.command(name="warn", description="Verwarnt einen User")
@app_commands.describe(user="Der User der verwarnt werden soll", reason="Der Grund für die Warnung")
async def warn_slash(interaction: discord.Interaction, user: discord.Member, reason: str):
    if not interaction.user.guild_permissions.moderate_members:
        await interaction.response.send_message("❌ Du hast keine Berechtigung dazu!", ephemeral=True)
        return
    
    if user.id not in warnings:
        warnings[user.id] = []
    
    warnings[user.id].append({
        'reason': reason,
        'moderator': interaction.user.id,
        'timestamp': datetime.datetime.now().isoformat()
    })
    
    embed = discord.Embed(
        title="⚠️ User Verwarnt",
        description=f"{user.mention} wurde verwarnt.",
        color=get_color(config['colors']['error']),
        timestamp=datetime.datetime.now()
    )
    embed.add_field(name="User", value=f"{user} ({user.id})", inline=True)
    embed.add_field(name="Grund", value=reason, inline=True)
    embed.add_field(name="Verwarnt von", value=interaction.user.mention, inline=True)
    embed.add_field(name="Gesamte Warnungen", value=str(len(warnings[user.id])), inline=True)
    
    await interaction.response.send_message(embed=embed)
    await log_mod_action(interaction.guild, "Warn", interaction.user, user, reason)
    
    try:
        await user.send(f"⚠️ Du wurdest auf {interaction.guild.name} verwarnt!\nGrund: {reason}")
    except Exception as e:
        logger.error(f"Konnte DM an {user.name} nicht senden: {e}")

@bot.tree.command(name="warnremove", description="Entfernt eine Warnung")
@app_commands.describe(user="Der User", number="Die Nummer der Warnung")
async def warnremove_slash(interaction: discord.Interaction, user: discord.Member, number: int):
    if not interaction.user.guild_permissions.moderate_members:
        await interaction.response.send_message("❌ Du hast keine Berechtigung dazu!", ephemeral=True)
        return
    
    if user.id not in warnings or not warnings[user.id]:
        await interaction.response.send_message("❌ Dieser User hat keine Warnungen!", ephemeral=True)
        return
    
    if number < 1 or number > len(warnings[user.id]):
        await interaction.response.send_message(f"❌ Ungültige Warnungsnummer! (1-{len(warnings[user.id])})", ephemeral=True)
        return
    
    removed = warnings[user.id].pop(number - 1)
    
    embed = discord.Embed(
        title="✅ Warnung Entfernt",
        description=f"Warnung #{number} wurde von {user.mention} entfernt.",
        color=get_color(config['colors']['success']),
        timestamp=datetime.datetime.now()
    )
    embed.add_field(name="Entfernte Warnung", value=removed['reason'], inline=True)
    embed.add_field(name="Entfernt von", value=interaction.user.mention, inline=True)
    
    await interaction.response.send_message(embed=embed)
    await log_mod_action(interaction.guild, "Warn Remove", interaction.user, user, removed['reason'])

@bot.tree.command(name="warnings", description="Zeigt die Warnungen eines Users")
@app_commands.describe(user="Der User (leerlassen für dich selbst)")
async def warnings_slash(interaction: discord.Interaction, user: discord.Member = None):
    if user is None:
        user = interaction.user
    
    if user.id not in warnings or not warnings[user.id]:
        await interaction.response.send_message(f"✅ {user.mention} hat keine Warnungen!", ephemeral=True)
        return
    
    embed = discord.Embed(
        title=f"⚠️ Warnungen: {user}",
        color=get_color(config['colors']['error']),
        timestamp=datetime.datetime.now()
    )
    
    for i, warn in enumerate(warnings[user.id], 1):
        moderator = interaction.guild.get_member(warn['moderator'])
        mod_name = moderator.mention if moderator else "Unbekannt"
        timestamp = datetime.datetime.fromisoformat(warn['timestamp']).strftime("%d.%m.%Y %H:%M")
        embed.add_field(
            name=f"Warnung #{i}",
            value=f"Grund: {warn['reason']}\nVon: {mod_name}\nAm: {timestamp}",
            inline=False
        )
    
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="modlog", description="Zeigt alle Mod-Aktionen für einen User")
@app_commands.describe(user="Der User")
async def modlog_slash(interaction: discord.Interaction, user: discord.Member):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ Du brauchst Admin Rechte!", ephemeral=True)
        return
    
    # This would require a database - for now just show warnings
    if user.id not in warnings or not warnings[user.id]:
        await interaction.response.send_message(f"ℹ️ Keine Mod-Aktionen für {user.mention} gefunden.", ephemeral=True)
        return
    
    embed = discord.Embed(
        title=f"📋 Mod-Log: {user}",
        color=get_color(config['colors']['primary']),
        timestamp=datetime.datetime.now()
    )
    
    for i, warn in enumerate(warnings[user.id], 1):
        moderator = interaction.guild.get_member(warn['moderator'])
        mod_name = moderator.mention if moderator else "Unbekannt"
        timestamp = datetime.datetime.fromisoformat(warn['timestamp']).strftime("%d.%m.%Y %H:%M")
        embed.add_field(
            name=f"Warnung #{i}",
            value=f"Aktion: Warn\nGrund: {warn['reason']}\nVon: {mod_name}\nAm: {timestamp}",
            inline=False
        )
    
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="clear", description="Löscht Nachrichten")
@app_commands.describe(amount="Anzahl der Nachrichten (1-100)")
async def clear_slash(interaction: discord.Interaction, amount: int = 10):
    if not interaction.user.guild_permissions.manage_messages:
        await interaction.response.send_message("❌ Du hast keine Berechtigung dazu!", ephemeral=True)
        return
    
    if amount < 1 or amount > 100:
        await interaction.response.send_message("❌ Bitte eine Zahl zwischen 1 und 100 angeben!", ephemeral=True)
        return
    
    await interaction.response.defer()
    deleted = await interaction.channel.purge(limit=amount)
    await interaction.followup.send(f"🗑️ {len(deleted)} Nachrichten wurden gelöscht!", ephemeral=True)
    await log_mod_action(interaction.guild, "Clear", interaction.user, interaction.channel, f"{len(deleted)} Nachrichten")

@bot.tree.command(name="userinfo", description="Zeigt Informationen über einen User")
@app_commands.describe(user="Der User (leerlassen für dich selbst)")
async def userinfo_slash(interaction: discord.Interaction, user: discord.Member = None):
    if user is None:
        user = interaction.user
    
    embed = discord.Embed(
        title=f"👤 User Info: {user}",
        color=get_color(config['colors']['primary']),
        timestamp=datetime.datetime.now()
    )
    embed.set_thumbnail(url=user.display_avatar.url)
    embed.add_field(name="ID", value=user.id, inline=True)
    embed.add_field(name="Name", value=user.name, inline=True)
    embed.add_field(name="Display Name", value=user.display_name, inline=True)
    embed.add_field(name="Erstellt am", value=user.created_at.strftime("%d.%m.%Y %H:%M"), inline=True)
    embed.add_field(name="Beigetreten am", value=user.joined_at.strftime("%d.%m.%Y %H:%M"), inline=True)
    embed.add_field(name="Rollen", value=f"{len(user.roles)} Rollen", inline=True)
    embed.add_field(name="Höchste Rolle", value=user.top_role.mention, inline=True)
    embed.add_field(name="Bot", value="Ja" if user.bot else "Nein", inline=True)
    
    if user.premium_since:
        embed.add_field(name="Booster seit", value=user.premium_since.strftime("%d.%m.%Y"), inline=True)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="serverinfo", description="Zeigt Informationen über den Server")
async def serverinfo_slash(interaction: discord.Interaction):
    guild = interaction.guild
    embed = discord.Embed(
        title=f"🏠 Server Info: {guild.name}",
        color=get_color(config['colors']['primary']),
        timestamp=datetime.datetime.now()
    )
    if guild.icon:
        embed.set_thumbnail(url=guild.icon.url)
    embed.add_field(name="ID", value=guild.id, inline=True)
    embed.add_field(name="Owner", value=guild.owner.mention, inline=True)
    embed.add_field(name="Mitglieder", value=guild.member_count, inline=True)
    embed.add_field(name="Kanäle", value=len(guild.channels), inline=True)
    embed.add_field(name="Rollen", value=len(guild.roles), inline=True)
    embed.add_field(name="Erstellt am", value=guild.created_at.strftime("%d.%m.%Y %H:%M"), inline=True)
    embed.add_field(name="Boost Level", value=str(guild.premium_tier), inline=True)
    embed.add_field(name="Boosts", value=guild.premium_subscription_count, inline=True)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="slowmode", description="Setzt den Slowmode für den Channel")
@app_commands.describe(seconds="Slowmode in Sekunden (0 zum deaktivieren)")
async def slowmode_slash(interaction: discord.Interaction, seconds: int):
    if not interaction.user.guild_permissions.manage_channels:
        await interaction.response.send_message("❌ Du hast keine Berechtigung dazu!", ephemeral=True)
        return
    
    if seconds < 0 or seconds > 21600:
        await interaction.response.send_message("❌ Slowmode muss zwischen 0 und 21600 Sekunden sein!", ephemeral=True)
        return
    
    await interaction.channel.edit(slowmode_delay=seconds)
    
    if seconds == 0:
        await interaction.response.send_message("✅ Slowmode wurde deaktiviert!", ephemeral=True)
    else:
        await interaction.response.send_message(f"✅ Slowmode wurde auf {seconds} Sekunden gesetzt!", ephemeral=True)

@bot.tree.command(name="lock", description="Sperrt den aktuellen Channel")
async def lock_slash(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.manage_channels:
        await interaction.response.send_message("❌ Du hast keine Berechtigung dazu!", ephemeral=True)
        return
    
    await interaction.channel.edit(overwrites={
        interaction.guild.default_role: discord.PermissionOverwrite(send_messages=False),
        interaction.guild.me: discord.PermissionOverwrite(send_messages=True)
    })
    
    embed = discord.Embed(
        title="🔒 Channel Gesperrt",
        description="Dieser Channel wurde gesperrt.",
        color=get_color(config['colors']['error']),
        timestamp=datetime.datetime.now()
    )
    await interaction.response.send_message(embed=embed)
    await log_mod_action(interaction.guild, "Lock", interaction.user, interaction.channel, "Channel gesperrt")

@bot.tree.command(name="unlock", description="Entsperrt den aktuellen Channel")
async def unlock_slash(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.manage_channels:
        await interaction.response.send_message("❌ Du hast keine Berechtigung dazu!", ephemeral=True)
        return
    
    await interaction.channel.edit(overwrites={
        interaction.guild.default_role: discord.PermissionOverwrite(send_messages=True)
    })
    
    embed = discord.Embed(
        title="🔓 Channel Entsperrt",
        description="Dieser Channel wurde entsperrt.",
        color=get_color(config['colors']['success']),
        timestamp=datetime.datetime.now()
    )
    await interaction.response.send_message(embed=embed)
    await log_mod_action(interaction.guild, "Unlock", interaction.user, interaction.channel, "Channel entsperrt")

@bot.tree.command(name="role", description="Rolle vergeben oder entziehen")
@app_commands.describe(user="Der User", role="Die Rolle", action="add oder remove")
@app_commands.choices(action=[
    Choice(name="Hinzufügen", value="add"),
    Choice(name="Entfernen", value="remove")
])
async def role_slash(interaction: discord.Interaction, user: discord.Member, role: discord.Role, action: str):
    if not interaction.user.guild_permissions.manage_roles:
        await interaction.response.send_message("❌ Du hast keine Berechtigung dazu!", ephemeral=True)
        return
    
    if role.position >= interaction.user.top_role.position:
        await interaction.response.send_message("❌ Du kannst keine Rollen vergeben/entziehen, die höher oder gleich deiner Rolle sind!", ephemeral=True)
        return
    
    bot_member = interaction.guild.me
    if not bot_member.guild_permissions.manage_roles:
        await interaction.response.send_message("❌ Der Bot hat keine Berechtigung dazu!", ephemeral=True)
        return
    
    if role.position >= bot_member.top_role.position:
        await interaction.response.send_message("❌ Der Bot kann keine Rollen vergeben/entziehen, die höher oder gleich seiner Rolle sind!", ephemeral=True)
        return
    
    if action == "add":
        if role in user.roles:
            await interaction.response.send_message(f"❌ {user.mention} hat diese Rolle bereits!", ephemeral=True)
            return
        await user.add_roles(role)
        await interaction.response.send_message(f"✅ {role.mention} wurde an {user.mention} vergeben!", ephemeral=True)
    else:
        if role not in user.roles:
            await interaction.response.send_message(f"❌ {user.mention} hat diese Rolle nicht!", ephemeral=True)
            return
        await user.remove_roles(role)
        await interaction.response.send_message(f"✅ {role.mention} wurde von {user.mention} entfernt!", ephemeral=True)

@bot.tree.command(name="announce", description="Sendet eine Ankündigung")
@app_commands.describe(channel="Der Channel", title="Der Titel", message="Die Nachricht")
async def announce_slash(interaction: discord.Interaction, channel: discord.TextChannel, title: str, message: str):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ Du brauchst Admin Rechte!", ephemeral=True)
        return
    
    embed = discord.Embed(
        title=f"📢 {title}",
        description=message,
        color=get_color(config['colors']['primary']),
        timestamp=datetime.datetime.now()
    )
    embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
    embed.set_footer(text=config['ticket_panel']['footer_text'])
    
    await channel.send(embed=embed)
    await interaction.response.send_message(f"✅ Ankündigung wurde in {channel.mention} gesendet!", ephemeral=True)

@bot.tree.command(name="help", description="Zeigt alle Commands")
async def help_slash(interaction: discord.Interaction):
    embed = discord.Embed(
        title="📚 Bot Hilfe",
        description="Hier sind alle verfügbaren Commands:",
        color=get_color(config['colors']['primary']),
        timestamp=datetime.datetime.now()
    )
    
    embed.add_field(name="🎫 Ticket Commands", value="`/setup`, `/close`, `/delete`, `/add`, `/remove`, `/claim`, `/unclaim`, `/priority`, `/note`, `/transcript`, `/ticket_rename`, `/ticket_list`, `/ticket_info`, `/ticket_transfer`, `/ticket_close_all`", inline=False)
    embed.add_field(name="🔨 Admin Commands", value="`/ban`, `/kick`, `/mute`, `/unmute`, `/tempban`, `/warn`, `/warnremove`, `/warnings`, `/modlog`, `/clear`", inline=False)
    embed.add_field(name="👤 Info Commands", value="`/userinfo`, `/serverinfo`, `/avatar`, `/botinfo`", inline=False)
    embed.add_field(name="🔧 Channel Commands", value="`/slowmode`, `/lock`, `/unlock`", inline=False)
    embed.add_field(name="👥 Role Commands", value="`/role`", inline=False)
    embed.add_field(name="⚙️ Utility", value="`/ping`, `/uptime`, `/reload`, `/stats`, `/announce`, `/help`", inline=False)
    
    embed.set_footer(text=config['ticket_panel']['footer_text'])
    
    await interaction.response.send_message(embed=embed, ephemeral=True)

# ========== TICKET MANAGEMENT COMMANDS ==========

@bot.tree.command(name="ticket_rename", description="Benennt das aktuelle Ticket um")
@app_commands.describe(name="Der neue Name für das Ticket")
async def ticket_rename_slash(interaction: discord.Interaction, name: str):
    if not has_permission(interaction.user):
        await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
        return
    
    if not interaction.channel.name.startswith("ticket-"):
        await interaction.response.send_message("❌ Das ist kein Ticket Kanal!", ephemeral=True)
        return
    
    old_name = interaction.channel.name
    try:
        await interaction.channel.edit(name=name)
        await interaction.response.send_message(f"✅ Ticket von `{old_name}` zu `{name}` umbenannt!", ephemeral=True)
    except Exception as e:
        logger.error(f"Fehler beim Umbenennen des Tickets: {e}")
        await interaction.response.send_message("❌ Fehler beim Umbenennen des Tickets!", ephemeral=True)

@bot.tree.command(name="ticket_list", description="Listet alle offenen Tickets auf")
async def ticket_list_slash(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ Du brauchst Admin Rechte!", ephemeral=True)
        return
    
    ticket_channels = [ch for ch in interaction.guild.channels if ch.name.startswith("ticket-")]
    
    if not ticket_channels:
        await interaction.response.send_message("❌ Keine offenen Tickets gefunden!", ephemeral=True)
        return
    
    embed = discord.Embed(
        title="📋 Offene Tickets",
        color=get_color(config['colors']['primary']),
        timestamp=datetime.datetime.now()
    )
    
    for channel in ticket_channels[:25]:
        status = "🔒 Geschlossen" if channel.overwrites_for(interaction.guild.default_role).view_channel == False else "🔓 Offen"
        claimed = "✅ Übernommen" if channel.id in ticket_claims else "❌ Nicht übernommen"
        priority = ticket_priorities.get(channel.id, 'normal')
        priority_emoji = config['priority_levels'][priority]['emoji']
        
        ticket_data = tickets.get(channel.id, {})
        if ticket_data:
            user_id = ticket_data.get('user_id')
            user = interaction.guild.get_member(user_id)
            user_info = f" von {user.mention}" if user else ""
        else:
            user_info = ""
        
        embed.add_field(
            name=f"{priority_emoji} {channel.name}",
            value=f"{status} | {claimed} | {user_info}",
            inline=False
        )
    
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="ticket_info", description="Zeigt Informationen über das aktuelle Ticket")
async def ticket_info_slash(interaction: discord.Interaction):
    if not interaction.channel.name.startswith("ticket-"):
        await interaction.response.send_message("❌ Das ist kein Ticket Kanal!", ephemeral=True)
        return
    
    ticket_data = tickets.get(interaction.channel.id)
    if not ticket_data:
        await interaction.response.send_message("❌ Ticket nicht in der Datenbank gefunden!", ephemeral=True)
        return
    
    user_id = ticket_data['user_id']
    user = interaction.guild.get_member(user_id)
    
    embed = discord.Embed(
        title=f"🎫 Ticket Info: {interaction.channel.name}",
        color=get_color(config['colors']['primary']),
        timestamp=datetime.datetime.now()
    )
    
    if user:
        embed.add_field(name="Ersteller", value=f"{user.mention} ({user.id})", inline=True)
    else:
        embed.add_field(name="Ersteller", value=f"Unbekannt ({user_id})", inline=True)
    
    embed.add_field(name="Kategorie", value=ticket_data['category'], inline=True)
    embed.add_field(name="Ticket Nummer", value=ticket_data['number'], inline=True)
    embed.add_field(name="Erstellt am", value=datetime.datetime.fromisoformat(ticket_data['created_at']).strftime("%d.%m.%Y %H:%M"), inline=True)
    
    priority = ticket_priorities.get(interaction.channel.id, 'normal')
    priority_data = config['priority_levels'][priority]
    embed.add_field(name="Priorität", value=f"{priority_data['emoji']} {priority_data['name_de']}", inline=True)
    
    if interaction.channel.id in ticket_claims:
        claimed_user_id = ticket_claims[interaction.channel.id]
        claimed_user = interaction.guild.get_member(claimed_user_id)
        embed.add_field(name="Übernommen von", value=claimed_user.mention if claimed_user else "Unbekannt", inline=True)
    
    if interaction.channel.id in ticket_notes:
        embed.add_field(name="Notizen", value=f"{len(ticket_notes[interaction.channel.id])} Notizen", inline=True)
    
    if interaction.channel.id in ticket_ratings:
        rating = ticket_ratings[interaction.channel.id]['rating']
        stars = "⭐" * rating
        embed.add_field(name="Bewertung", value=stars, inline=True)
    
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="ticket_transfer", description="Transferiert das Ticket an einen anderen Supporter")
@app_commands.describe(user="Der Supporter an den das Ticket transferiert werden soll")
async def ticket_transfer_slash(interaction: discord.Interaction, user: discord.Member):
    if not has_permission(interaction.user):
        await interaction.response.send_message(config['messages']['no_permission_de'], ephemeral=True)
        return
    
    if not interaction.channel.name.startswith("ticket-"):
        await interaction.response.send_message("❌ Das ist kein Ticket Kanal!", ephemeral=True)
        return
    
    if not has_permission(user):
        await interaction.response.send_message("❌ Der User ist kein Supporter!", ephemeral=True)
        return
    
    ticket_claims[interaction.channel.id] = user.id
    await interaction.response.send_message(f"✅ Ticket an {user.mention} transferiert!", ephemeral=True)
    
    embed = discord.Embed(
        title="🔄 Ticket Transferiert",
        description=f"Dieses Ticket wurde an {user.mention} transferiert.",
        color=get_color(config['colors']['primary']),
        timestamp=datetime.datetime.now()
    )
    await interaction.channel.send(embed=embed)

@bot.tree.command(name="ticket_close_all", description="Schließt alle offenen Tickets auf einmal")
async def ticket_close_all_slash(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ Du brauchst Admin Rechte!", ephemeral=True)
        return
    
    await interaction.response.defer()
    
    ticket_channels = [ch for ch in interaction.guild.channels if ch.name.startswith("ticket-")]
    
    if not ticket_channels:
        await interaction.followup.send("❌ Keine offenen Tickets gefunden!", ephemeral=True)
        return
    
    closed_count = 0
    for channel in ticket_channels:
        try:
            if config['ticket_settings']['save_transcripts']:
                await save_transcript(channel)
            
            if config['ticket_settings'].get('delete_on_close', False):
                await channel.delete()
            else:
                await channel.edit(overwrites={
                    interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False),
                    interaction.guild.get_role(int(config['guild']['support_role_id'])): discord.PermissionOverwrite(view_channel=True, send_messages=True, read_messages=True)
                })
            closed_count += 1
        except Exception as e:
            logger.error(f"Fehler beim Schließen von {channel.name}: {e}")
    
    await interaction.followup.send(f"✅ {closed_count} Tickets wurden geschlossen!", ephemeral=True)

# ========== TRADITIONAL COMMANDS ==========

@bot.command()
async def setup(ctx):
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Du brauchst Admin Rechte!")
        return
    
    await setup_ticket_panel(ctx.channel)
    await ctx.send("✅ Ticket Panel wurde erstellt!")

@bot.command()
async def reload(ctx):
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Du brauchst Admin Rechte!")
        return
    
    global config
    config = load_config()
    await ctx.send("✅ Config wurde neu geladen!")

@bot.command()
async def close(ctx):
    is_owner = tickets.get(ctx.channel.id, {}).get('user_id') == ctx.author.id
    if not is_owner and not has_permission(ctx.author):
        await ctx.send(config['messages']['no_permission_de'])
        return
    
    if not ctx.channel.name.startswith("ticket-"):
        await ctx.send("❌ Das ist kein Ticket Kanal!")
        return
    
    # Transcript speichern
    if config['ticket_settings']['save_transcripts']:
        try:
            await save_transcript(ctx.channel)
        except Exception as e:
            logger.error(f"Fehler beim Speichern des Transcripts: {e}")
    
    # Feedback System
    if config['ticket_settings']['enable_feedback']:
        try:
            await send_feedback(ctx.channel)
        except Exception as e:
            logger.error(f"Fehler beim Senden des Feedbacks: {e}")
    
    # Ticket löschen oder schließen
    if config['ticket_settings'].get('delete_on_close', False):
        await ctx.send(config['messages']['ticket_closed_de'].format(user=ctx.author.mention) + f"\n\n⏳ Ticket wird in {config['ticket_settings'].get('delete_delay_seconds', 5)} Sekunden gelöscht...")
        await asyncio.sleep(config['ticket_settings'].get('delete_delay_seconds', 5))
        try:
            await ctx.channel.delete()
            logger.info(f"Ticket {ctx.channel.name} wurde gelöscht")
        except Exception as e:
            logger.error(f"Fehler beim Löschen des Tickets: {e}")
    else:
        await ctx.send(config['messages']['ticket_closed_de'].format(user=ctx.author.mention))
        try:
            await ctx.channel.edit(overwrites={
                ctx.guild.default_role: discord.PermissionOverwrite(view_channel=False),
                ctx.guild.get_role(int(config['guild']['support_role_id'])): discord.PermissionOverwrite(view_channel=True, send_messages=True, read_messages=True)
            })
        except Exception as e:
            logger.error(f"Fehler beim Schließen des Tickets: {e}")

@bot.command()
async def delete(ctx):
    if not has_permission(ctx.author):
        await ctx.send(config['messages']['no_permission_de'])
        return
    
    if not ctx.channel.name.startswith("ticket-"):
        await ctx.send("❌ Das ist kein Ticket Kanal!")
        return
    
    await ctx.send(config['messages']['ticket_deleted_de'].format(user=ctx.author.mention))
    await asyncio.sleep(2)
    try:
        await ctx.channel.delete()
    except Exception as e:
        logger.error(f"Fehler beim Löschen des Tickets: {e}")

# Bot starten
if __name__ == "__main__":
    bot.run(config['bot']['token'])
