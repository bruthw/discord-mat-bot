import discord
from discord.ext import commands
import re
import json
import os
from threading import Thread
from flask import Flask

# Мини-веб-сервер, чтобы бесплатный хостинг не усыплял бота
app = Flask('')

@app.route('/')
def home():
    return "Бот работает!"

def run_web():
    app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 8080)))

Thread(target=run_web).start()

# Настройка бота
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

STATS_FILE = "swear_stats.json"

SWEAR_PATTERN = re.compile(
    r'\b[а-яё]*(?:ху[йяеёию]|пизд|еб[ауиоё]|ёб|бля[тд]?|сук[аиуе]|муд[аояие])[а-яё]*\b',
    re.IGNORECASE
)

def load_stats():
    if os.path.exists(STATS_FILE):
        with open(STATS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_stats(stats):
    with open(STATS_FILE, "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=4)

@bot.event
async def on_ready():
    print(f"Бот {bot.user} успешно запущен!")

@bot.event
async def on_message(message):
    if message.author.bot or not message.guild:
        return

    matches = SWEAR_PATTERN.findall(message.content)
    if matches:
        stats = load_stats()
        guild_id = str(message.guild.id)
        user_id = str(message.author.id)

        if guild_id not in stats:
            stats[guild_id] = {}
        
        stats[guild_id][user_id] = stats[guild_id].get(user_id, 0) + len(matches)
        save_stats(stats)

    await bot.process_commands(message)

@bot.command(name="маты")
async def my_swears(ctx, member: discord.Member = None):
    member = member or ctx.author
    stats = load_stats()
    count = stats.get(str(ctx.guild.id), {}).get(str(member.id), 0)
    await ctx.send(f"🤬 **{member.display_name}** использовал(а) мат **{count}** раз(а).")

@bot.command(name="топмат")
async def top_swears(ctx):
    stats = load_stats()
    guild_stats = stats.get(str(ctx.guild.id), {})

    if not guild_stats:
        await ctx.send("На этом сервере еще никто не матерился! 😇")
        return

    sorted_users = sorted(guild_stats.items(), key=lambda x: x[1], reverse=True)[:10]
    lines = ["🏆 **Топ сапожников сервера:**\n"]
    
    for idx, (user_id, count) in enumerate(sorted_users, 1):
        user = ctx.guild.get_member(int(user_id))
        name = user.display_name if user else f"Пользователь ({user_id})"
        lines.append(f"**{idx}.** {name} — **{count}**")

    await ctx.send("\n".join(lines))

bot.run(os.environ.get("TOKEN"))
