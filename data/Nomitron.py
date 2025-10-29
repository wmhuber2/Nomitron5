import time, traceback, multiprocessing, re, yaml, socket, pytz, inspect, discord, string, random, dill
import pandas as pd
from os.path import exists, join, basename
import sys, asyncio, os, importlib, glob, datetime, random, sys, datetime, pickle
from shutil import copyfile
from threading import Thread
import logging
from functools import reduce 
import operator
import traceback
from io import StringIO

botCommandChar = '!'
hasSchedulerWarn = 0
file_path       = os.path.realpath(os.path.abspath(inspect.getfile(inspect.currentframe())))
path            = os.path.realpath(os.path.abspath(os.path.join(file_path, os.pardir,)))+'/'
timezone        = pytz.timezone('UTC')

if exists('/home/wolfie'):
    print("Test Nomic Server")

    historyFile     = join(path, 'TestHistory.csv')
    savefile        = 'TestDiscordBot_Data.yml'
    savepath        = join(path, savefile)
    backup_folder   = join(path, 'TestBackups')
    serverName = "Nomic VIII PTR"
    speed_mult = 1 #24 * 4
    startDate =  datetime.datetime( year =2025, month = 10, day = 13, hour = 0, minute=0, tzinfo=pytz.timezone('UTC'))
    logFile = 'Test_Nomitorn_Log.txt' 

else:
    print("Real Nomic Server")

    historyFile     = join(path, 'History.csv')
    savefile        = 'DiscordBot_Data.yml'
    savepath        = join(path, savefile)
    backup_folder   = join(path, 'Backups')
    serverName = "Nomic VIII"
    speed_mult = 1
    startDate =  datetime.datetime( year =2025, month = 10, day = 20, hour = 0, minute=0, tzinfo=pytz.timezone('UTC'))
    logFile = 'Nomitorn_Log.txt' 


OIK = 'Instance Obj Key'

'''
Implement Modules By Placing Module Python File In Same Directory
Modules Must Have Different Names And Be Written With Python 3 Compatibility.
Use Blank.py as a Template for new modules.

It is recommended not to edit this file.
'''


class Object: pass
class DiscordNomicBot():

    """
    Initialize The Bot Handling Class  (Updated to Nomitron 4)
    """
    def __init__(self, ): # Done

        self.logger = logging.getLogger('Assistant logger')
        self.logger.setLevel(level=logging.DEBUG)
        fh = logging.StreamHandler()
        fh2 = logging.FileHandler(join( path, logFile), 'a', 'utf-8')
        fh_formatter = logging.Formatter('%(asctime)s %(levelname)s \t- %(message)s')
        fh.setFormatter(fh_formatter)
        fh2.setFormatter(fh_formatter)
        self.logger.addHandler(fh)
        self.logger.addHandler(fh2)

        self.sec = datetime.timedelta(seconds=1)
        self.min = datetime.timedelta(seconds=60)
        self.hr  = datetime.timedelta(seconds=3600)
        self.day = datetime.timedelta(days=1)

        global hasSchedulerWarn

        self.ServerName = serverName
        self.lock = False
        self.OIK = OIK

        self.Databases = dict()             # databases set
        self.Database_Changes = dict()      # databases set
        self.Database_Removes_IDs = dict()  # databases set
        self.Database_Writelog = list()
        self.Tasks = set()                  # Tasks to funcation Call
        self.Obj_Refs = {}                  # Object references
        self.Modules = {}                   # Imported Modules
        self.Commands = {}

        try:
            self.discord    = importlib.import_module('discord')
            self.loop       = asyncio.new_event_loop()
            self.client     = self.discord.Client(loop = self.loop, heartbeat_timeout=60*10, intents=self.discord.Intents.all())
            self.clientid   = None
            self.token      = open(path+'token.secret','r').readlines()[0].strip()
            self.commandTree = self.discord.app_commands.CommandTree(self.client )                                                                
            self.log("   Discord Version:", self.discord.__version__)
            self.log("   Using Token: ..." + self.token[-6:])

        except ImportError:
            print("Discord Library Not Found, install by \"pip install discord\"")
            sys.exit(0)

        if not exists(backup_folder): os.mkdir(backup_folder)

        # Init data structures
        self.init_database('Vars', id_key='ID', columns=[
            'Value'
        ])
        self.init_database('Schedules', id_key='Name', columns=[
            'Name', 'DB', 'DB ID','DB_Column','Trigger Value', "Module Name", "Method Name", "Kwargs", "Mode", "Sequential Only"
        ])
        self.init_database('History', id_key='ID', columns=[
            'ID', 'Time', 'DB_Name', 'ID','Column','Value', "Event", "Event Details", 'Schedule Run ID'
        ])

        self.set('Vars', 'Last Save Time', None)
        self.set('Vars', 'Time', startDate-self.min)
        self.set('Vars', 'Day', 0)
        self.set('Vars', 'Turn', 0)
        self.set('Vars', 'Week', 0)
        self.set('Vars', 'Next Proposal Number', 300)
        self.set('Vars', 'Weekday', ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'][(startDate - self.hr).weekday()])
    
        self.merge_DB_changes(Event=None, Event_det=None, SessionID=None)

        print('='*50)
        print(f"Starting Nomitron 5\n",
              f"  System Time: {self.now()}\n",
              f"  Host: {socket.gethostname()}\n")
        hasSchedulerWarn = self.now() - self.min
        self.lastSaveTime = self.now()

        self.load_databases_from_file()
        print( self.Databases['Schedules'].index)
        self.save_databases_to_file()
        self.reload_modules()

        @self.client.event
        async def on_ready(): await self.wrap( self.on_ready )

        @self.client.event
        async def on_message(message): await self.Modules['Discord_Module'].on_message_event(self, message)

        @self.client.event
        async def on_raw_reaction_add(reaction): await self.Modules['Discord_Module'].on_raw_reaction_event(self, reaction, 'add')

        @self.client.event
        async def on_raw_reaction_remove(reaction): await self.Modules['Discord_Module'].on_raw_reaction_event(self, reaction, 'remove')

        @self.client.event
        async def on_member_update(before, after): await self.Modules['Discord_Module'].on_member_update_event(self, before, after)

        @self.client.event
        async def on_member_join(event): await self.Modules['Discord_Module'].on_member_join_event(self, event)

        @self.client.event
        async def on_raw_typing(event): await self.Modules['Discord_Module'].on_raw_typing(self, event)

        self.client.run(self.token, reconnect=True, log_handler=None)

       
    """
    Get Datetime (Updated to Nomitron 5)
    """
    def time(self, *args, **kwargs):
        return datetime.datetime(*args,**kwargs,tzinfo = timezone)


    """
    Get Now (Updated to Nomitron 5)
    """
    def now(self,):
        t = datetime.datetime.now(timezone)
        t = self.time(t.year, t.month, t.day, t.hour, t.minute, t.second, t.microsecond) 
        t = startDate + (t - startDate) * speed_mult
        return t

    """
    Log to SDOUT (To Finish)
    """
    def log(self, *args, mode='debug'): 
        mode = mode.lower()
        if   mode == 'debug': self.logger.debug( ' '.join([str(s) for s in args]))
        elif mode == 'info':  self.logger.info( ' '.join([str(s) for s in args]))
        elif mode == 'error': self.logger.error( ' '.join([str(s) for s in args]))
        elif mode == 'warn':  self.logger.warning( ' '.join([str(s) for s in args]))
        elif mode == 'warning':  self.logger.warning( ' '.join([str(s) for s in args]))
        else: self.logger.info( ' '.join([str(s) for s in args]))

        if mode == 'error' and self.has('Servers',self.ServerName) and self.get('Servers',self.ServerName,'SID') is not None: 
            text = ' '.join([str(s) for s in args])
            if len(text) > 1900: text = text[:1900]
            self.add_Task(
                 self.Modules['Discord_Module'].send,
                 {'bot':self, 'target':"mod-spam", 'content': text}
            )
    
 
    """
    Load/Save Memory Data From File (Updated to Nomitron 5), need other instance save/load
    """
    def load_databases_from_file(self):
        TestDatabases = {}
            
        if exists(savepath):
            with open(savepath, 'rb') as handle:
                self.Databases = pickle.load(handle)  
        
        for db_name in self.Databases.keys():
            try:
                self.log(db_name, self.Databases[db_name].equals( TestDatabases.get(db_name) ))
            except: pass
            self.Database_Changes[db_name] = {}
            self.Database_Removes_IDs[db_name] = []

       
    def save_databases_to_file(self):
        self.Databases['History'].to_csv(historyFile, index=True, mode='a' if exists(historyFile) else 'w', header= not exists(historyFile))
        self.Databases['History'] = self.Databases['History'].iloc[:0]

        with open(savepath, 'wb') as handle:     
            pickle.dump(self.Databases, handle)        

        if self.now() - self.lastSaveTime > datetime.timedelta(minutes=10):
            if not exists(backup_folder): os.mkdir(backup_folder)
            self.lastSaveTime = self.now()
            with open(join(backup_folder, savefile + '-' + str(datetime.datetime.now())), 'wb') as handle: pickle.dump(self.Databases, handle)     
            self.set('Vars', 'Last Save Time', self.now())

    """
    Set/Get row in DBs (Updated to Nomitron 5) 
    """
    def remove(self, db_name, id, ignorePostSet=False):
        if db_name not in self.Databases.keys(): return self.log(f"Error removing from DB {db_name} value. Table Doesnt Exist", mode='Error')
        if not ignorePostSet:
            for v in self.Databases[db_name].columns:  
                writelogEntry = f"{db_name}-{id}-{v}"
                if writelogEntry in self.Database_Writelog: self.log(f"Warning: Conflict in remove DB. {writelogEntry} with value {v}", mode='Warning')
                self.Database_Writelog.append(writelogEntry)
        if id not in self.Database_Removes_IDs[db_name]:
            self.Database_Removes_IDs[db_name].append(id)
    
    def set(self, db_name, id, values={}):
        if db_name not in self.Databases.keys(): return self.log(f"Error setting DB {db_name} value. Table Doesnt Exist", mode='Error')
        if type(values) not in [dict] and db_name == 'Vars':
            values = {'Value':values}
        for k,v in values.items(): 
            writelogEntry = f"{db_name}-{id}-{k}"
            if not dill.pickles(v) and k != OIK: self.log(f"Warning: Setting value to non-picklable. {db_name} with value {v} in {k}", mode='Error')
            if writelogEntry in self.Database_Writelog: self.log(f"Warning: Conflict in set DB. {writelogEntry} with value {v}", mode='Warning')
            if k not in self.Databases[db_name].columns: self.log(f"Error setting DB {db_name} value. Column {k} Doesnt Exist in {self.Databases[db_name].columns}", mode='Error')
            else: 
                self.Database_Writelog.append(writelogEntry)
                self.Database_Changes[db_name][(id, k)] = v
    
    def inc(self, db_name, id, values={}):
        if db_name not in self.Databases.keys(): return self.log(f"Error setting DB {db_name} value. Table Doesnt Exist", mode='Error')
        if id not in self.Databases[db_name].index: self.log(f"Error setting DB {db_name} value. Index ID {id} Doesnt Exist", mode='Error')
        if type(values) not in [dict] and db_name == 'Vars':
            values = {'Value':values}
        for k,v in values.items():  
            writelogEntry = f"{db_name}-{id}-{k}"
            if writelogEntry in self.Database_Writelog: self.log(f"Warning: Conflict in inc DB. {writelogEntry} with value {v}", mode='Warning')
            elif k not in self.Databases[db_name].columns: self.log(f"Error setting DB {db_name} value. Column {k} Doesnt Exist", mode='Error')
            else:
                if pd.isnull(self.Database_Changes[db_name].get((id, k))):                    
                    self.Database_Changes[db_name][(id, k)] = self.Databases[db_name].loc[id, k] + v
                else:
                    self.Database_Changes[db_name][(id, k)] += v

    def merge_DB_changes(self, Event, Event_det, SessionID):
        for db in self.Databases.keys(): 
            for k in self.Database_Removes_IDs[db]:
                if OIK in self.Databases[db].columns: 
                    oik_key = self.Databases[db].loc[k, OIK]
                    if oik_key in self.Obj_Refs: del self.Obj_Refs[ oik_key ]
                if k in self.Databases[db].index:
                    self.Databases[db] = self.Databases[db].drop(k)
                else:
                    self.log(f"Merge Error, DB {db} row {k} went missing")

                if Event is not None and db not in ['History','Schedules']:
                    self.Databases['History'].loc[len(self.Databases['History'])] = {
                        'Time':self.now(),
                        'DB_Name':db,
                        'ID':k,
                        'Column':None,
                        'Value':'REMOVE ROW', 
                        "Event":Event, 
                        "Event Details":Event_det, 
                        'Schedule Run ID': SessionID,
                    }

            for (id, k), v in self.Database_Changes[db].items():
                if k == OIK: 
                    oik_key = f"{db}-{id}-{k}"
                    self.Obj_Refs[ oik_key ] = v
                    self.Databases[db].loc[id, k] = oik_key
                    v = oik_key
                else: self.Databases[db].loc[id, k] = v

                if Event is not None and db not in ['History','Schedules']:
                    self.Databases['History'].loc[len(self.Databases['History'])] = {
                        'Time':self.now(),
                        'DB_Name':db,
                        'ID':id,
                        'Column':k,
                        'Value':v, 
                        "Event":Event, 
                        "Event Details":Event_det, 
                        'Schedule Run ID': SessionID,
                    }

            self.Database_Removes_IDs[db] = []
            self.Database_Changes[db] = {}
        self.Database_Writelog = []

    def has(self, db_name, id):
        if db_name not in self.Databases.keys(): return self.log(f"Error getting DB {db_name} value. Table Doesnt Exist", mode='Error')
        return id in self.Databases[db_name].index
        
    def get(self, db_name, id, value=None):
        if value is None and db_name == 'Vars': value = 'Value'
        if db_name not in self.Databases.keys(): return self.log(f"Error getting DB {db_name} value. Table Doesnt Exist", mode='Error')
        if id not in self.Databases[db_name].index: return self.log(f"Error getting DB {db_name} value. ID {id} Doesnt Exist", mode='Error')
        if value not in self.Databases[db_name].columns: return self.log(f"Error getting DB {db_name} value. Column {value} Doesnt Exist", mode='Error')
        return self.Databases[db_name].loc[id, value]
    
    def where(self, db_name, conditional):
        to_ret = []
        for index, row in self.Databases[db_name].iterrows():
            if conditional(row): to_ret.append(index)
        # id_mask = self.Databases[db_name].apply( conditional, axis=1 ).index
        # return id_mask.tolist()
        return to_ret
        print(id_mask)
        return self.Databases[db_name].index[ id_mask ].tolist()
    
    def keys(self, db_name):
        return self.Databases[db_name].index.tolist()
    """
    Update/create DBs (Updated to Nomitron 5)
    """
    
    def init_database(self, db_name, id_key, columns=[]):
        if id_key not in columns: columns = [id_key, ] + columns
        if db_name not in self.Databases.keys(): 
            self.Databases[db_name] = pd.DataFrame({}, columns=columns)
            self.Databases[db_name].set_index(id_key, inplace=True)

            self.Database_Changes[db_name] = {}
            self.Database_Removes_IDs[db_name] = []
        else:
            for col in columns:
                if col in self.Databases[db_name].columns: continue
                self.Databases[db_name][col] = None


    """
    Set and Get Object instances (Updated to Nomitron 5)
    """
    def set_ObjRef(self, db_name, id, object):
        self.set( db_name, id, values={OIK:object})
  
    def ObjRef(self, db_name, id, value=OIK):
        obid = self.get(db_name, id, value)
        if obid not in self.Obj_Refs.keys(): return self.log(f"Error: {obid} for {db_name, id, value} cannot be found in Object Ref Dict",'Error')
        return self.Obj_Refs[obid]
    
    """
    wrap a function call. (Updated to Nomitron 5)
    """   
    async def wrap(self, function, kwargs={}, args = [], timeout=None): # Done
        try: 
            st = time.time()
            if inspect.iscoroutinefunction(function): await function(**kwargs)
            else: function(*args, **kwargs)
            if timeout and time.time() - st > timeout:  
                self.log(f'!!! Error In {function.__name__}(kwargs={kwargs}): {datetime.datetime.now()} Function Call took longer then timeout of {timeout}',mode='wrap')
       
        except Exception as e: 
            traceback_str = ''.join(traceback.format_tb(e.__traceback__))
            self.log(f'!!! Error In {function.__name__}(kwargs={kwargs}): {datetime.datetime.now()} {e} \n{traceback_str}',mode='error')
       
    """
    Load all modules into Nomitron (Updated to Nomitron 5)
    """   
    def reload_modules(self):
        self.log('Importing Mods')
        for mod in glob.glob(path+"/*.py"):
            modName = basename(mod)[:-3]
            if modName in ['Blank',]: continue
            self.log(f' Importing Module: {modName}', mode='Info')
            self.Modules[modName] = importlib.import_module(modName)

  
    """
    Create Trigger Watch (Updated to Nomitron 5)
    """
   
    """
    Add Task to Task List (Updated to Nomitron 5)
    """
    def add_Task(self, function, kwargs={}, timeout = 10):
        kwargs['bot'] = self
        self.Tasks.add( self.wrap(function, kwargs=kwargs, timeout = timeout))
    
    async def runTasks(self, Event, Event_det, SessionID):
        while(self.lock): await asyncio.sleep(0.5)
        self.lock = True
        while len(self.Tasks) != 0:
            # self.log(f"----------------------------------\nRun Tasks: {self.now()} - {self.get('Vars','Time')}")
            toDo = list(self.Tasks)
            self.Tasks = set()
            await asyncio.gather(*toDo )
            self.merge_DB_changes(Event, Event_det, SessionID)
            # self.log( 'Tasks Done\n----------------------------------')  
        self.lock = False
  
    """
    Scheduler Check Process (Updated to Nomitron 5)
    """
    # High Level Loop Functions. Only ones allowed to call RunTask 
    async def CHECK_SCHEDULE(self):
        global hasSchedulerWarn

        st = time.time()
        Event = f"Uncaught Changes Scheduler Start - {self.now()}"
        Event_det = ""
        SessionID = f"S-{self.now()}"
        await self.runTasks(Event, Event_det, SessionID)

        toDo = {}
        seq_toDo ={}
        for name, sched in self.Databases['Schedules'].iterrows():
            # If Schedule To Be Executed
            if (sched['Mode'] == 'equal'   and self.get(db_name=sched['DB'], id=sched['DB ID'], value=sched['DB_Column']) == sched['Trigger Value']) \
            or (sched['Mode'] == 'greater' and self.get(db_name=sched['DB'], id=sched['DB ID'], value=sched['DB_Column']) >  sched['Trigger Value']) \
            or (sched['Mode'] == 'less'    and self.get(db_name=sched['DB'], id=sched['DB ID'], value=sched['DB_Column']) <  sched['Trigger Value']) \
            :
                # Run Event if sequantial only
                if sched["Sequential Only"]: seq_toDo[name] = dict(sched)
                else: toDo[name] = dict(sched)
        for name in seq_toDo.keys(): self.Databases['Schedules'] = self.Databases['Schedules'].drop(name)
        for name in toDo.keys():     self.Databases['Schedules'] = self.Databases['Schedules'].drop(name)
        
        
        if len(seq_toDo) > 0 or len(toDo) > 0: self.log('Scheduler:')
        for i,(k, sched) in enumerate(seq_toDo.items()): 
            if not hasattr(self.Modules.get(sched['Module Name']), sched['Method Name']):
                self.log(f"Scheduler Error:  - Seque. Sched: {k} - {sched['Module Name']}.{sched['Method Name']} not found.")
                continue
            func = getattr(self.Modules[sched['Module Name']], sched['Method Name'])
            kwargs = yaml.safe_load(sched['Kwargs'])
            kwargs.update(dict(bot = self))
            self.log(f"  - Seque. Sched: {k} - {sched['Module Name']}.{sched['Method Name']}")
            await self.wrap(func, kwargs=kwargs)

            Event = f"{k}"
            Event_det = f"{sched['Module Name']}.{sched['Method Name']} kwargs({sched['Kwargs']})"
            SessionID_seq = SessionID + f"-Seq-{i}"
            await self.runTasks(Event, Event_det, SessionID_seq)

        Event = f"{', '.join(list(toDo.keys()))}"
        Event_det = '\n'.join([f"{sched['Module Name']}.{sched['Method Name']} kwargs({sched['Kwargs']})" for sched in toDo.values()])
        SessionID_asy = SessionID + f"-Async"
        for i, (k, sched) in enumerate(toDo.items()): 
            if not hasattr(self.Modules.get(sched['Module Name']), sched['Method Name']):
                self.log(f"Scheduler Error:  - Seque. Sched: {k} - {sched['Module Name']}.{sched['Method Name']} not found.")
                continue
            func = getattr(self.Modules[sched['Module Name']], sched['Method Name'])
            kwargs = yaml.safe_load(sched['Kwargs'])
            kwargs.update(dict(bot = self))         
            self.log(f"  - Async. Sched: {k} - {sched['Module Name']}.{sched['Method Name']}")
            self.add_Task(func, kwargs)
        await self.runTasks(Event, Event_det, SessionID_asy)

        time_behind = self.now() -  self.get('Vars', 'Time')
        if time_behind.total_seconds() > 0 and len(seq_toDo) == 0 or len(toDo) == 0: 
            self.inc('Vars', 'Time', 0.5*self.sec)

        if time.time() -st > 1 and len(toDo) == 0 and len(seq_toDo) == 0 and hasSchedulerWarn + self.sec < self.now(): 
            hasSchedulerWarn = self.now()
            self.log('Error: SCHELURE IS RUNNING TO SLOW FOR LOOP', mode='Warning')

        if time_behind > 15*self.sec * speed_mult and hasSchedulerWarn + self.sec < self.now(): 
            hasSchedulerWarn = self.now()
            minTime = self.now() + self.min
            self.log(f"Warning: SCHELURE IS RUNNING { int(time_behind.total_seconds()) } sec behind!!", mode='Warning')
            for name, sched in self.Databases['Schedules'].iterrows():
                if sched['DB'] == 'Vars' and sched['DB ID']=='Time' and sched['Trigger Value'] < self.now() and minTime > sched['Trigger Value']:
                    minTime = sched['Trigger Value'] 
            if minTime < self.now(): self.set('Vars', 'Time', minTime - 2*self.sec)

        self.merge_DB_changes( None, None, None )
        if len(seq_toDo) > 0 or len(toDo) > 0: self.log('Scheduler Done')
        elif hasSchedulerWarn + 5 * self.sec * speed_mult < self.now(): 
            await asyncio.sleep(0.5)
    
    def schedule(self, module_name, method_name, DB, DB_ID, DB_Col, Mode, Trigger_Value, kwargs={}, name = None, sequential_only=False):
        if name is None: name = ''.join(random.choices(string.ascii_letters + string.digits, k=12))
        self.set('Schedules', id=name, values={
            'DB':DB,
            'DB ID':DB_ID,
            'DB_Column': DB_Col,
            'Trigger Value':Trigger_Value,
            'Module Name': module_name, 
            'Method Name': method_name,
            'Kwargs': yaml.dump(kwargs),
            "Mode": Mode,
            "Sequential Only": sequential_only,
        })
    
   
    """
    Settup Bot on Target Server (Updated to Nomitron 4)
    """
    async def on_ready(self): # Done        
        self.log(' Logged in as ' + self.client.user.name)
        self.clientid   = self.client.user.id
 
        if startDate > self.now(): 
            while startDate > self.now(): 
                print("...Waiting For Nomic to start")
                time.sleep(30)

        self.log(" Setup...")
        await self.wrap( passToModule, kwargs={'bot':self, 'function_name':'setup','timeout':30})
        await self.runTasks(Event=f"Setup On Ready", Event_det="On Ready Init Setup", SessionID = f"{self.now()}-Setup")

        await RELOAD_REFS(self)
        await UPDATE(self)
        await UPDTAE_DISPLAY(self)
       
        self.log(' Mainloop Start!')
        while 1:
            await self.wrap( self.CHECK_SCHEDULE )
            
        self.log('Exit of Loop')

"""
Pass a command to its respective module. (Updated to Nomitron 5)
"""   
def passToModule(bot, function_name, kwargs={}, timeout = 10): # Done
    # Search For Duplicates Modules
    for name, mod in bot.Modules.items():
        if hasattr(mod, function_name):
            bot.add_Task( getattr(mod, function_name), kwargs=kwargs, timeout = timeout )


"""
Call all update functions in modules (Updated to Nomitron 5)
"""
async def UPDATE(bot):
    await bot.wrap( passToModule, kwargs={'bot':bot, 'function_name':'update',})
    await bot.wrap( bot.save_databases_to_file)

    bot.schedule(
        name = 'Update and Save Loop',
        method_name = 'UPDATE',
        module_name = 'Nomitron',
        DB = 'Vars', DB_ID='Time',DB_Col='Value',Mode='greater', Trigger_Value= bot.now() + 10*bot.sec*speed_mult, sequential_only=True
    )

async def RELOAD_REFS(bot):
    await bot.wrap( passToModule, kwargs={'bot':bot, 'function_name':'reload_references',})
    await bot.wrap( bot.save_databases_to_file)
    bot.schedule(
        name = 'Reload References Loop',
        method_name = 'RELOAD_REFS',
        module_name = 'Nomitron',
        DB = 'Vars', DB_ID='Time',DB_Col='Value',Mode='greater', Trigger_Value= bot.now() + 10*bot.min*speed_mult, sequential_only=True
    )
  
async def UPDTAE_DISPLAY(bot):
    await bot.wrap( passToModule, kwargs={'bot':bot, 'function_name':'update_display',})
    bot.schedule(
        name = 'Update Display Loop',
        method_name = 'UPDTAE_DISPLAY',
        module_name = 'Nomitron',
        DB = 'Vars', DB_ID='Time',DB_Col='Value',Mode='greater', Trigger_Value= bot.now() + 10*bot.sec*speed_mult, sequential_only=True
    )


if __name__ == '__main__':    
    print('\n\n Main Launching Nomitron')
    bot = DiscordNomicBot()
