
import sys, os,datetime, random, inspect, numpy, re, asyncio
from shutil import copyfile
from typing import List
import discord

moderatorRole = "Moderator"
PlayerRole    = "Player"
botRole       = "Nomitron"
InactiveRole  = "Inactive"
JudgeRole     = 'Judge'

logChan = 'nomitron-log'

file_path  = os.path.realpath(os.path.abspath(inspect.getfile(inspect.currentframe())))
path  = os.path.realpath(os.path.abspath(os.path.join(file_path, os.pardir,)))+'/'


permProfileSet = {}
"""
Get Player From Mention (Updated to Nomitron 4)
"""
def player_from_mention(bot, PID):
    if len(str(PID)) == 0: return None
    else:
        player = user_from_PID(bot, int(re.search(r'\d+', str(PID)).group()))
        if player is not None: return player
        else: 
            bot.log(f"Cannot find player with mention and id {PID}")
            return None

def user_from_PID(bot, PID):
    return bot.ObjRef('Users', PID)

def chan_from_Name(bot, Name):
    return bot.ObjRef('Text Channels', Name)

def chan_from_ID(bot, TID):
    chans = bot.where('Text Channels', lambda db: db['TID'] == TID)
    return chan_from_Name(bot, chans[0])




def splitText(text, lenBlock=1900):
    blocks = []
    msg = ""
    # while '\n\n' in text: text = text.replace('\n\n', '\n')
    for line in text.split('\n'):
        line += '\n'

        if len(msg + line) < lenBlock: 
            msg += line 
            continue
        elif len(msg) > 0: 
            blocks.append(msg)
            msg = ""
        
        if len(msg + line) < lenBlock: 
            msg += line
            continue
        else:
            while len(line) > lenBlock:
                msgend = line[lenBlock:].index(' ')
                blocks.append(line[:min(lenBlock+msgend, lenBlock+99)])
                line = line[min(lenBlock+msgend, lenBlock+99):]
            msg = str(line)
    if len(msg) > 0: 
        blocks.append(msg)
    return blocks
 
"""
DM a player (Updated to Nomitron 4)
"""
async def dm(bot, pid, msg, files=[], ephemeral = False):
    if isinstance(pid, int): player = user_from_PID(bot, pid)
    else:                    player = pid
    
    try:     
        if ephemeral: return await player.send(msg, files=files, delete_after=5*60)
        else: return await player.send(msg, files=files)
    except:  bot.log('Failed to DM', player.name)

"""
Send Long Messages to a channel. (Updated to Nomitron 5)
"""
async def send(bot, target, content, wrap=['',''], files=[], ephemeral = False, silent=False):
    if target is None: return
    isDM = isinstance(target, bot.discord.User) or isinstance(target, bot.discord.Member)
    if isinstance(target, int): target = user_from_PID(bot,target)
    if isinstance(target, str): target = chan_from_Name(bot,target)
    blocks = splitText(content)
    for block in blocks:
        files_to_send = files if block == blocks[-1] else []
        block = wrap[0] + block + wrap[-1]
        if ephemeral:
            if isDM: await dm(bot, target, block, ephemeral=True, files=files_to_send, silent=silent)
            else:    await target.send(block, delete_after=5*60,files=files_to_send, silent=silent)
        else:
            if isDM: await dm(bot, target, block, files=files_to_send, silent=silent)
            else:    await target.send(block, files=files_to_send, silent=silent)

async def return_resp(bot, interaction, text, wrap=['',''], files=[], ephemeral=False):
    if type(interaction) is dict:
        if interaction['Category'] == 'DM':            
            await send( bot, interaction['Author PID'], content=text, wrap=wrap, files=files, ephemeral=ephemeral)
        else:
            await send( bot, interaction['Channel'], content=text, wrap=wrap, files=files, ephemeral=ephemeral)
    elif type(interaction) is int:
            await send( bot, interaction, content=text, wrap=wrap, files=files, ephemeral=ephemeral)
    elif type(interaction) is str:
            await send( bot, interaction, content=text, wrap=wrap, files=files, ephemeral=ephemeral)
    else: 
        await interaction.response.send_message(wrap[0] + text + wrap[-1], files=files, ephemeral=ephemeral)



"""
Convert message data To Easier Message Payload. (Updated to Nomitron 5)
"""   
async def messageDict(bot, message):
    payload = {}
    payload['MID']    = message.id
    payload['Author'] = message.author.nick if hasattr( message.author, 'nick') and message.author.nick is not None else message.author.name
    payload['Author PID'] = message.author.id
    chanType = message.channel.type
    
    if chanType in [bot.discord.ChannelType.private, bot.discord.ChannelType.group]:
        payload['Channel'] = message.author.id
        payload['Category'] = "DM"
    else:
        payload['Channel']  = message.channel.name
        payload['Category'] = message.channel.category.name if message.channel.category else None

    payload['Content'] = message.system_content.strip().replace('  ',' ')
    if len(payload['Content'] ) == 0: payload['Content'] ='.'
    payload['Attachments'] = {}
    payload['Attachment Links'] = {}
    payload['Reactions'] = {}
    payload['Link'] = message.jump_url

    for react in message.reactions:
        emoji = react.emoji
        emoji = emoji.name if hasattr(emoji, 'name') else str(emoji)
        payload['Reactions'][str(emoji)] = react.count

    for f in message.attachments:  
        payload['Attachments'][f.filename] = await f.read()
        payload['Attachment Links'][f.filename] = f.proxy_url.replace("media.discordapp.net","cdn.discordapp.com")
    return payload

async def reactionDict(bot, reaction, mode):
    payload = {}

    user    = user_from_PID(bot, reaction.user_id)
    if reaction.guild_id is None:
        channel = reaction.user_id
    else:
        channel = chan_from_ID(bot, reaction.channel_id)
    if reaction.guild_id is None:  msg = await    user.fetch_message(reaction.message_id)
    else:                          msg = await channel.fetch_message(reaction.message_id)

    # Create Payload
    payload['MSG']     = await messageDict(bot, msg)
    payload['Mode']    = mode
    payload['Reactor PID'] = reaction.user_id
    payload['Reactor'] = user.nick if hasattr( user, 'nick') and user.nick is not None else user.name
    payload['Emoji']   = reaction.emoji.name if hasattr(reaction.emoji, 'name') else str(reaction.emoji)
    return payload


""" 
All Event Handlers (Updated to Nomitron 5)
"""

async def setup(bot):
    global permProfileSet

    bot.init_database('Rules', id_key='Number', columns=[
        'Number', 'Text', 'Is Mutable',
    ])
    bot.init_database('Servers', id_key='Name', columns=[
        'SID', bot.OIK, 'Name', 'Is Bot Active Here?', 'In Nomic', 'Is Nomic Main Server', 'Owner PID',
    ])
    bot.init_database('Text Channels', id_key='Name', columns=[
        'TID', bot.OIK, 'Name', 'Catagory CID', 'Mode', 
    ])      
    bot.init_database('Channel Catagories', id_key='Name', columns=[
        'CID', bot.OIK, 'Name', 'Mode', 
    ])    
    bot.init_database('User-Roles', id_key='PID-Role', columns=[
        'PID-Role', 'PID', 'Role'
    ])   
    bot.init_database('Roles', id_key='Name', columns=[
        'RID', 'PID', bot.OIK, 'Name', 'Color'
    ])        
    bot.init_database('Users', id_key='PID', columns=[
        'PID', bot.OIK, 'Name', 'Last Active Time', 'Points'
    ])
        
        
    await reload_references(bot)
    bot.add_Task( load_commands )


async def load_commands(bot): 

    for s in bot.client.guilds:
        if bot.ServerName != s.name: continue
        bot.commandTree.clear_commands( guild = s)

    for cmd in bot.Modules['Commands'].command_list(bot):
        await bot.Modules['Discord_Module'].registerCommand(bot, cmd)
        
    # Push Commands
    for s in bot.client.guilds:     
        if bot.ServerName != s.name: continue  
        bot.log(f"Loaded Commands:")
        bot.log([i.name for i in await bot.commandTree.fetch_commands()])
        bot.log([i.name for i in bot.commandTree.get_commands()])

        await bot.wrap( bot.commandTree.sync, kwargs=dict(guild=s) ) 
        await bot.wrap( bot.commandTree.sync ) 
        await bot.wrap( bot.commandTree.sync, kwargs=dict(guild=discord.Object(id=s.id)) ) 


async def reload_references(bot):
    
    for s in bot.client.guilds:
        # bot.log( '\t Found Server: '+s.name)
        if bot.ServerName != s.name: continue

        # print('   Joining Server', s.name)
        bot.set('Servers', s.name, values={
            'SID': s.id,
            'Owner PID': s.owner.id
        })
        bot.set_ObjRef('Servers', s.name, s)
        
        for member in s.members:
            bot.set('Users', member.id, values={
                'Name': member.nick if member.nick else member.name,
            })
            bot.set_ObjRef('Users', member.id, member)
           
        PR, BR, MR = None, None, None

        for i in bot.keys('Roles'): bot.remove('Roles',i, ignorePostSet = True)
        for i in bot.keys('User-Roles'): bot.remove('User-Roles',i, ignorePostSet = True)
        for role in await s.fetch_roles(): 
            bot.set('Roles', role.name, values={
                    'RID': role.id,
                    'Color': role.color,
            })
            bot.set_ObjRef('Roles', role.name, role)

            if role.name == PlayerRole:     PR = role
            if role.name == botRole:        BR = role

            for member in role.members:
                bot.set('User-Roles', f"{member.id}-{role.name}",
                        values={'PID':member.id, 'Role':role.name})

        categories = set()
        for i in bot.keys('Text Channels'):      bot.remove('Text Channels',i, ignorePostSet = True)
        for i in bot.keys('Channel Catagories'): bot.remove('Channel Catagories',i, ignorePostSet = True)
        for c in await s.fetch_channels():
            if type(c) == discord.TextChannel: 
                cat = c.category
                categories.add(cat)
                bot.set('Text Channels', c.name, values={
                    'TID':c.id,
                    'Catagory CID':c.category_id,
                })
                bot.set_ObjRef('Text Channels', c.name, c)
            if type(c) == discord.CategoryChannel:
                bot.set('Channel Catagories', c.name, values={
                    'CID': c.id,
                })
                bot.set_ObjRef('Channel Catagories', c.name, c)           


        # Setup Perm Profiles for server
        ER = s.default_role
        permProfileSet.update({
            'Player Only':{
                PR: discord.PermissionOverwrite(send_messages=True),
                ER: discord.PermissionOverwrite(send_messages=False),
                BR: discord.PermissionOverwrite(send_messages=True),
            },
            'Voting':{              
                BR: discord.PermissionOverwrite(read_messages=True,  send_messages=True),                    
                PR: discord.PermissionOverwrite(read_messages=True,  send_messages=True),                    
                ER: discord.PermissionOverwrite(read_messages=True,  send_messages=False),
            },
            'On Deck':{               
                BR: discord.PermissionOverwrite(read_messages=True,  send_messages=True),                    
                PR: discord.PermissionOverwrite(read_messages=True,  send_messages=False),                    
                ER: discord.PermissionOverwrite(read_messages=True,  send_messages=False),
            },
            'Locked':{
                PR: discord.PermissionOverwrite(send_messages=False),
                ER: discord.PermissionOverwrite(send_messages=False),
                BR: discord.PermissionOverwrite(send_messages=True),
            }
        })

async def registerCommand(bot, settings):
    server = bot.ObjRef('Servers',bot.ServerName)

    command = bot.discord.app_commands.Command(**{k:v for k,v in settings.items() if k != 'checks'} )
    if type(settings.get('checks')) is str:  command.add_check( bot.Modules['Commands'].checks[settings.get('checks')] )
    if type(settings.get('checks')) is list: 
        for check in settings.get('checks'):
            command.add_check( bot.Modules['Commands'].checks[check] )

    bot.commandTree.add_command( command , guild = server )
    bot.Commands[settings['name']] = settings


async def on_message_event(bot, payload):
    if type(payload) != dict:         
        if payload.author.id == bot.client.user.id: return
        payload = await messageDict(bot, payload)
        
    if payload['Author PID'] == bot.client.user.id: return
    if not isPlayer(bot, payload['Author PID']): return

    await send(bot, logChan, f"Player {payload['Author']} MSG in {payload['Channel']} {payload['Content']}",silent=True)

    bot.log('   MSG--'+ payload['Content']+ '-----')
    bot.schedule( 
        method_name = 'passToModule',
        module_name = 'Nomitron',
        DB = 'Vars', 
        DB_ID='Time', 
        DB_Col='Value', 
        Mode='greater', 
        Trigger_Value=bot.now()-bot.sec, 
        kwargs={'function_name':'on_message', 'kwargs':{'message':payload}},
        name = payload['MID'], 
        sequential_only=True,
    )

async def on_raw_reaction_event(bot, payload, mode):
    if type(payload) != dict: 
        if payload.user_id == bot.client.user.id: return
        payload = await reactionDict(bot, payload, mode)
    if payload['Reactor PID'] == bot.client.user.id: return
    if not isPlayer(bot, payload['Reactor PID']): return

    await send(bot, logChan, f"Player {payload['Reactor']} React {mode} : {payload['Emoji'] } on MSG {payload['MSG']['Content']} in {payload['MSG']['Channel']}",silent=True)
    bot.schedule( 
        method_name = 'passToModule',
        module_name = 'Nomitron',
        kwargs={'function_name':'on_reaction', 'kwargs':{'reaction':payload}},
        DB = 'Vars', 
        DB_ID='Time', 
        DB_Col='Value', 
        Mode='greater', 
        Trigger_Value=bot.now()-bot.sec, 
        name = f"{bot.now()} React-- {payload['Reactor PID']} {mode} {payload['Emoji']}", 
        sequential_only=True,
    )

    if mode == 'add' and payload['Emoji'] == str('🔄') and isModerator(bot, payload['Reactor PID']): 
        await bot.wrap( 
            remove_reaction, dict(
                bot=bot, 
                source_id = payload['MSG']['Channel'], 
                msgid = payload['MSG']['MID'], 
                emoji = payload['Emoji'], 
                PID = payload['Reactor PID'])
        )
        await on_message_event(bot, payload['MSG'])

async def on_member_update_event(bot, before, after):
    bot.log('Role Member Update')
    if before.id == bot.client.user.id: return

    for role in before.roles:
        if role in after.roles: continue
        bot.remove('User-Roles', f"{after.id}-{role.name}")
        payload = {
            'PID': after.id,
            'Nick': after.nick,
            'Role': role.name,
        }
        bot.log(f'   Role Lost {after.name} {role.name}--')
        await send(bot, logChan, f'Role lost {after.name} {role.name}',silent=True)
        bot.schedule( 
            method_name = 'passToModule',
            module_name = 'Nomitron',
            kwargs={'function_name':'on_role_lost', 'kwargs':{'role':payload}},
            DB = 'Vars', 
            DB_ID='Time', 
            DB_Col='Value', 
            Mode='greater', 
            Trigger_Value=bot.now(), 
            name = f'{bot.now()} Role Lost {after.nick} {role.name}--',
            sequential_only=True,
        )

    for role in after.roles:
        if role in before.roles: continue
        bot.set('User-Roles', f"{after.id}-{role.name}",
                values={'PID':after.id, 'Role': role.name})
        payload = {
            'PID': after.id,
            'Nick': after.nick,
            'Role': role.name,
        }
        bot.log(f'   Role Gain {after.name} {role.name}--')
        await send(bot, logChan, f'Role Gain {after.name} {role.name}',silent=True)
        bot.schedule( 
            method_name = 'passToModule',
            module_name = 'Nomitron',
            kwargs={'function_name':'on_role_gain', 'kwargs':{'role':payload}},
            DB = 'Vars', 
            DB_ID='Time', 
            DB_Col='Value', 
            Mode='greater', 
            Trigger_Value=bot.now(), 
            name = f'{bot.now()} Role Gain {after.nick} {role.name}--',
            sequential_only=True,
        )

async def on_member_join_event(bot, member):
    payload = {
        'PID':member.id,
        'Nick':member.nick,
    }
    
    bot.log(f'   Member Join {member.nick}-------')
    bot.schedule( 
        method_name = 'passToModule',
        module_name = 'Nomitron',
        kwargs={'function_name':'on_join', 'kwargs':{'member':payload}},
        DB = 'Vars', 
        DB_ID='Time', 
        DB_Col='Value', 
        Mode='greater', 
        Trigger_Value=bot.now()-bot.sec, 
        name = f'{bot.now()} Member Join {member.nick}-------',
        sequential_only=True,
    )
    
async def on_raw_typing(bot, payload):
    if payload.user_id == bot.client.user.id: return
    if bot.get('Servers',bot.ServerName,'SID') != payload.guild_id: return
    if not isPlayer(bot, payload.user_id): return

    channel = chan_from_ID(bot, payload.channel_id)
    start   = payload.timestamp
    if channel is None:  return
    
    # Create Payload
    typingPayload = {}
    typingPayload['time']    = payload.timestamp
    typingPayload['Channel'] = chan_from_Name
    typingPayload['PID']     = payload.user_id
    typingPayload['Start Time'] = start

    bot.schedule( 
        method_name = 'passToModule',
        module_name = 'Nomitron',
        kwargs={'function_name':'on_typing', 'kwargs':{'event':payload}},
        DB = 'Vars', 
        DB_ID='Time', 
        DB_Col='Value', 
        Mode='greater', 
        Trigger_Value=bot.now()-bot.sec, 
        name = f"Typing Event {bot.now()} {payload.user_id}", 
        sequential_only=True,
    )



async def move_channel_cat(bot, name, newCat, pos = 0):
    chan = bot.ObjRef('Text Channels',name)
    catagory = bot.ObjRef('Channel Catagories',newCat)
    playerRole = bot.ObjRef('Roles', PlayerRole)
    await chan.edit(category= catagory, position = pos)

async def change_channel_perms(bot, name, permSet):
    chan = bot.ObjRef('Text Channels',name)    
    await chan.edit(overwrites=permProfileSet[permSet])

async def create_channel(bot, name, catagory, permSet):
    server = bot.ObjRef('Servers',bot.ServerName)
    if bot.has('Text Channels', name): return
    bot.log(f'Creating Text Channel {name} in {catagory} with perms {permSet}')
    catagory = bot.ObjRef('Channel Catagories',catagory)
    c = await server.create_text_channel(name = name, overwrites=permProfileSet[permSet], category= catagory)
    if c is None: return
    bot.set('Text Channels', c.name, values={
                'TID':c.id,
                'Catagory CID':c.category_id,
            })
    bot.set_ObjRef('Text Channels', c.name, c)
    bot.log(' Added Channel:', name)
  
async def create_category(bot, name):
    server = bot.ObjRef('Servers',bot.ServerName)
    if bot.has('Channel Catagories', name): return
    cat = await server.create_category_channel(name)
    if cat is None: return
    bot.set('Channel Catagories', cat.name, values={
            'CID': cat.id,
        })
    bot.set_ObjRef('Channel Catagories', cat.name, cat)
    bot.log(' Added Category:', name)
  
async def create_role(bot, roleName):
    server = bot.ObjRef('Servers',bot.ServerName)
    playerRole = bot.ObjRef('Roles', PlayerRole)
    role = await server.create_role(name=roleName,
            permissions =   playerRole.permissions,
            color       =   playerRole.color,
            hoist       =   playerRole.hoist,
            mentionable =   playerRole.mentionable
        )
    if role is None: return
    bot.set('Roles', role.name, values={
                'RID': role.id,
                'Color': role.color,
        })
    bot.set_ObjRef('Roles', role.name, role)

    
async def addRole(bot, PID, RoleName):
    player = bot.ObjRef('Users', PID)
    role   = bot.ObjRef('Roles', RoleName)
    return await player.add_roles(role)

async def removeRole(bot, PID, RoleName):
    player = bot.ObjRef('Users', PID)
    role   = bot.ObjRef('Roles', RoleName)
    return await player.remove_roles(role)
 
async def remove_reaction(bot, source_id, msgid, emoji, PID):
    if type(source_id) == str: src = chan_from_Name(bot, source_id)
    else:                      src = user_from_PID(bot, source_id)
    msg = await src.fetch_message(msgid)
    await msg.remove_reaction(emoji, user_from_PID(bot, PID))

async def add_reaction(bot, source_id, msgid, emoji):
    if type(source_id) == str: src = chan_from_Name(bot, source_id)
    else:                      src = user_from_PID(bot, source_id)
    msg = await src.fetch_message(msgid)
    await msg.add_reaction(emoji)
    


def hasRole(bot, PID, RoleName):
    role = bot.has('User-Roles', f"{PID}-{RoleName}")
    return role

def isActive(bot, PID):
    return not bot.has('User-Roles', f"{PID}-{InactiveRole}")

def isPlayer(bot, PID):
    return bot.has('User-Roles', f"{PID}-{PlayerRole}")

def isJudge(bot, PID):
    return bot.has('User-Roles', f"{PID}-{JudgeRole}")

def isModerator(bot, PID):
    return bot.has('User-Roles', f"{PID}-{moderatorRole}")

def usersWithRole(bot, roleName):
    ur = bot.where('User-Roles', lambda df: df['Role'] == roleName)
    pids = [ bot.get('User-Roles', i, 'PID') for i in ur]
    return pids

async def getBotMsgs(bot, channel_name):
    chanObj = chan_from_Name(bot, channel_name)
    bot_user_id = bot.client.user.id
    bot_messages = []

    # Fetch message history in the channel
    async for message in chanObj.history(limit=150):
        if message.author.id == bot_user_id:
            bot_messages.append(message)
    return bot_messages[::-1]

async def confirmChanPerms(bot, chan, permProfile):
    chanObj = chan_from_Name(bot, chan)
    edit= False
    for r,perm in permProfileSet[permProfile].items():
        if chanObj.overwrites[r] != perm: edit=True
    if edit: await chanObj.edit(overwrites=permProfileSet[permProfile])

async def display(bot, chan, list_of_msgDict):
    if not bot.has('Text Channels', chan): 
        await create_channel(bot, chan, 'BUSINESS', 'Locked')
        bot.add_Task( display, dict(chan=chan, list_of_msgDict=list_of_msgDict))
        return
    
    msgs = await getBotMsgs(bot, chan)
    chanObj = chan_from_Name(bot, chan)
    if len(msgs) < len(list_of_msgDict): 
        await chanObj.purge(limit = 150, check = lambda m: m.author.id == bot.client.user.id)
        msgs = [await chanObj.send('.', silent=True) for i in range(len(list_of_msgDict) + 10)]
    
    list_of_msgDict_exp = list(list_of_msgDict)
    for i in range(len(msgs) - len(list_of_msgDict)):
        list_of_msgDict_exp = [{
            'Content':'.',
            'Attachments':{},
            'Reactions':[],
        },] + list_of_msgDict_exp
    
    msgids = [m.id for m in msgs]        

    for msg, msgSet in zip(msgs, list_of_msgDict_exp):
        msgSet['Content'] = msgSet['Content'].strip()
        msgDict = await messageDict(bot, msg)
        edit = False
        if msgDict['Content'] != msgSet['Content']: edit = True
        if 'Attachments' in msgSet:
            for filename in msgSet['Attachments'].keys():
                if filename not in msgDict['Attachments'].keys(): edit = True
        if edit: 
            bot.log('edit'+ msgSet['Content'])
            await msg.edit(content = msgSet['Content'], attachments = list(msgSet.get('Attachments', {}).values()))

        for emoji in msgSet.get('Reactions',[]):
            if emoji not in msgDict.get('Reactions',{}).keys():
                await msg.add_reaction(emoji)
        for emoji in msgDict.get('Reactions',{}).keys():
            if emoji not in msgSet.get('Reactions',[]):
                await msg.clear_reaction(emoji)
    if len(list_of_msgDict) == 0: return []
    return msgids[-len(list_of_msgDict):]