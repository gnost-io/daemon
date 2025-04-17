from typing import Optional
import io

import discord
import aiohttp


headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:106.0) Gecko/20100101 Firefox/106.0'}


def get_parts(params):
    params=params.replace('{embed}', '')
    return [p[1:][:-1] for p in params.split('$v')]


async def to_object(params):
    x = {}
    fields = []
    content = None
    view = discord.ui.View()
    file = None
    react = None
    xd = None
    http = None
    reactions = None

    for part in get_parts(params):
        if part.startswith('content:'):
            content=part[len('content:'):]

        if part.startswith('title:'):
            x['title']=part[len('title:'):]

        if part.startswith('description:'):
            x['description']=part[len('description:'):]

        if part.startswith('footer:'):
            x['footer']=part[len('footer:'):]

        if part.startswith('color:'):
            try:
                x['color']=int(part[len('color:'):].strip('#').strip(), 16)
            except:
                x['color']=0x2f3136

        if part.startswith('image:'):
            x['image']={'url': part[len('image:'):]}

        if part.startswith('thumbnail:'):
            x['thumbnail']={'url': part[len('thumbnail:'):]}

        if part.startswith('author:'):
            z=part[len('author:'):].split(' && ')
            try:
                name=z[0] if z[0] else None
            except:
                name=None
            try:
                icon_url=z[1] if z[1] else None
            except:
                icon_url=None
            try:
                url=z[2] if z[2] else None
            except:
                url=None

            x['author']={'name': name}
            if icon_url:
                x['author']['icon_url']=icon_url
            if url:
                x['author']['url']=url

        if part.startswith('field:'):
            z=part[len('field:'):].split(' && ')
            try:
                name=z[0] if z[0] else None
            except:
                name=None
            try:
                value=z[1] if z[1] else None
            except:
                value=None
            try:
                inline=z[2] if z[2] else True
            except:
                inline=True

            if isinstance(inline, str):
                if inline == 'true':
                    inline=True

                elif inline == 'false':
                    inline=False

            fields.append({'name': name, 'value': value, 'inline': inline})

        if part.startswith('footer:'):
            z=part[len('footer:'):].split(' && ')
            try:
                text=z[0] if z[0] else None
            except:
                text=None
            try:
                icon_url=z[1] if z[1] else None
            except:
                icon_url=None
            x['footer']={'text': text}
            if icon_url:
                x['footer']['icon_url']=icon_url

        if part.startswith('button:'):
            z = part[len('button:'):].split(' && ')
            try:
                label = z[0] if z[0] else None
            except:
                label = 'no label'
            try:
                url = z[1] if z[1] else None
            except:
                url='https://idk.com'
            try:
                emoji = z[2] if z[2] else None
            except:
                emoji = None

            view.add_item(discord.ui.Button(
                style=discord.ButtonStyle.link,
                label=label,
                url=url,
                emoji=emoji)
                )

        if part.startswith('react:'):
            reactions = part[len('react:'):]

        if part.startswith('attach: '):
            file=part[len('attach: '):]
            async with aiohttp.ClientSession() as session:
                async with session.get(file, headers=headers) as resp:
                    obj = io.BytesIO(await resp.read())
            xd = discord.File(obj, filename=f"lix{'.mp4' if '.mp4' in file else '.png'}")

    if not x: embed=None
    else:
        x['fields']=fields
        embed=discord.Embed.from_dict(x)
    return content, embed, view, reactions, xd, http


async def embed_replacement(
    user: discord.Member,
    raw_code: str,
    channel: Optional[discord.TextChannel] = None,
    ) -> str:

    variables: dict = {
        "{user.mention}": user.mention,
        "{user.name}": user.name,
        "{user.display_name}": user.display_name,
        "{user.avatar}": user.display_avatar,
        "{user.joined_at}": discord.utils.format_dt(user.joined_at, style="R"),
        "{ts(user.joined_at)}": user.joined_at.timestamp(),
        "{user.created_at}": discord.utils.format_dt(user.created_at, style="R"),
        "{ts(user.created_at)}": user.created_at.timestamp(),
        "{user.boosting}": "yes" if user.premium_since else "no",
        "{user.boosting_since}": discord.utils.format_dt(user.premium_since, style="R") if user.premium_since else "N/A",
        "{ts(user.boosting_since)}": user.premium_since.timestamp() if user.premium_since else "N/A",
        "{user.color}": user.colour,
        "{user.colour}": user.colour,
        "{user.top_role}": user.top_role if user.top_role else "N/A",
        "{user.role_list}": user.roles if user.roles else "N/A",
        "{user.bot}": "yes" if user.bot else "no",
        "{user.badges}": [flag[0] for flag in user.public_flags if flag[1]],
        "{user.join_position}": user.guild.members.index(user),

        "{channel.name}": channel.name if channel else "N/A",
        "{channel.id}": channel.id if channel else "N/A",
        "{channel.topic}": channel.topic if channel and channel.topic else "N/A",
        "{channel.mention}": channel.mention if channel else "N/A",
        "{channel.created_at}": discord.utils.format_dt(channel.created_at, style="R") if channel else "N/A",
        "{ts(channel.created_at)}": channel.created_at.timestamp() if channel else "N/A",
        "{channel.nsfw}": "yes" if channel and channel.is_nsfw() else "no",
        "{channel.jump_url}": channel.jump_url if channel else "N/A",
        "{channel.members}": channel.members if channel and channel.members else "N/A",
        "{channel.member_count}": len(channel.members) if channel else "N/A",
        "{channel.type}": channel.type if channel else "N/A",
        "{channel.category}": channel.category if channel and channel.category else "N/A",
        "{channel.category_id}": channel.category.id if channel and channel.category else "N/A",
        "{channel.position}": channel.position if channel else "N/A",

        "{guild.name}": user.guild.name,
        "{guild.mc}": user.guild.member_count,
        "{guild.count}": user.guild.member_count,
        "{guild.id}": user.guild.id,
        "{guild.owner}": user.guild.owner,
        "{guild.created_at}": discord.utils.format_dt(user.guild.created_at, style="R"),
        "{ts(guild.created_at)}": user.guild.created_at.timestamp(),
        "{guild.rules_channel}": user.guild.rules_channel if user.guild.rules_channel else "N/A",
        "{guild.emoji_limit}": user.guild.emoji_limit,
        "{guild.nsfw_level}": user.guild.nsfw_level,
        "{guild.emojis}": user.guild.emojis if user.guild.emojis else "N/A",
        "{guild.roles}": user.guild.roles if user.guild.roles else "N/A",
        "{guild.members}": user.guild.members,
        "{guild.channels}": user.guild.channels if user.guild.channels else "N/A",
        "{guild.text_channels}": user.guild.text_channels if user.guild.text_channels else "N/A",
        "{guild.voice_channels}": user.guild.voice_channels if user.guild.voice_channels else "N/A",
        "{guild.category_channels}": user.guild.categories if user.guild.categories else "N/A",
        "{guild.emoji_count}": len(user.guild.emojis),
        "{guild.role_count}": len(user.guild.roles),
        "{guild.channel_count}": len(user.guild.channels),
        "{guild.text_channel_count}": len(user.guild.text_channels),
        "{guild.voice_channel_count}": len(user.guild.voice_channels),
        "{guild.category_channel_count}": len(user.guild.categories),
        "{guild.boost_count}": user.guild.premium_subscription_count,
        "{guild.boost_tier}": user.guild.premium_tier if user.guild.premium_tier else "no level",
        "{guild.icon}": user.guild.icon.url if user.guild.icon else "N/A",
        "{guild.banner}": user.guild.banner.url if user.guild.banner else "N/A",
        "{guild.splash}": user.guild.splash.url if user.guild.splash else "N/A",
        "{guild.discovery}": user.guild.discovery_splash.url if user.guild.discovery_splash else "N/A"
        }

    for var in variables.keys():
        if var in raw_code:
            raw_code = raw_code.replace(var, str(variables.get(var)))
    return raw_code
