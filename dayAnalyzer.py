import sys, sqlite3, re
# import datetime as dt
from datetime import date, datetime, timedelta
import functools
from statistics import mean, stdev
from tabulate import tabulate
import readline

import pandas as pd
import numpy as np

# import TestDatetime
# import PandaSQL as ps
import TestStr 

if 'libedit' in readline.__doc__:
    readline.parse_and_bind("bind ^I rl_complete")
else:
    readline.parse_and_bind("tab: complete")

############# GLOBAL VARIABLES #####################################################

DB_to_use = "dayPlanner.db"
T1 = 'dayrecord'
ATT1 = 'what' 
T2 = 'tasks'
ATT2 = ATT1
SEN_ATT2 = 'project'
T3 = 'activities'
ATT3 = SEN_ATT2
SEN_ATT3 = 'activity'
T4 = 'actcats'
ATT4 = SEN_ATT3
SEN_ATT4 = 'acttype'
tables = (T1,T2,T3,T4)
rel_atts = (ATT1, SEN_ATT2, SEN_ATT3, SEN_ATT4) #gives the common keys ("relationship attributes") for each table (T1, T2, ...)


# c.execute('INSERT INTO 'tasks' ('what','project') VALUES item;')
# c.execute('INSERT INTO 'activities' ('project','activity') VALUES insert2;')

############## UTIL FUNCTIONS #####################################################

def dtobj(d, t):
    #input: day in YYYY-MM-DD format, time string in hour:minute format
    #Returns: datetime.datetime instance 
    FMT = '%Y-%m-%d-%H:%M'
    dtstr =  d+"-"+t
    return datetime.strptime(dtstr,FMT)


def td(day,*ts):
    #Returns: timedelta object
    #example : string inputs : 19-02-18 start = 11:30, end = 01:00 -> should return: timedelta of 1.5 hours
    tobjs = []
    for t in ts:
        try:
            tobjs.append(dtobj(day,t))
        except:
            print("Check the following entry: ",t)
    tdelta = tobjs[1]-tobjs[0]
    if tdelta.days < 0:
        tdelta = timedelta(days=0, seconds=tdelta.seconds, microseconds=tdelta.microseconds)
    return tdelta

def maxdepth(l):
    if isinstance(l, list):
        return 1 + max(maxdepth(item) for item in l)
    else:
        return 0

def print_listoflist(lol):
    #print a list of list in the form of 
    #MODIFICATION TODO : use depth to extend for any type of table (currently only handles 2)
    for item in lol :
        tex = "%s : " %item[0] #first item
        for j in item[1]:
            tex = tex+" %s, " %j #sub-items
        print("\t",tex)

class MyCompleter(object):  # Custom completer
    def __init__(self, options):
        self.options = sorted(options)
    def complete(self, text, state):    
        if state == 0:  # on first trigger, build possible matches
            if text:  # cache matches (entries that start with entered text)
                # self.mymatches = [s for s in self.options if s and s.lower().startswith(text.lower())]
                self.mymatches = [s for s in self.options if s and text.lower() in s.lower()]#.lower()]#or alternatively, match based on the match containing the input string : doesn't work well
            else:  # no text entered, all matches possible
                self.mymatches = self.options[:]
        # return match indexed by state
        try: 
            return self.mymatches[state]
        except IndexError:
            return None

def printdf(df):
    #prints dataframe, with left-justified left-most & right-most column
    w1 = df.iloc[:,-1].str.len().max()
    w2 = df.iloc[:,1].str.len().max()
    df.iloc[:,-1] = df.iloc[:,-1].str.ljust(w1)#last column
    df.iloc[:,1] = df.iloc[:,1].str.ljust(w2)#first column
    print(df)


############## DB CONNECTIVITY #####################################################
def connect():
    """Connect to the sqlite3 database.  Returns a database connection."""
    return sqlite3.connect(DB_to_use)

def pull_todf(tn):
    #pulls table into pandas dataframe
    # ARGUMENT: tn : table name 
    DB = connect()
    query='''SELECT * FROM {t};'''.format(t=tn)    
    #can do it using read_sql....
    df = pd.read_sql(query, DB)
    DB.close()
    return df

def pull_sratt(tn,sratt):
    #returns set of senior attributes from a table
    DB = connect()
    query='''SELECT {a} FROM {t};'''.format(a=sratt,t=tn)
    c = DB.cursor() 
    c.execute(query)
    results = list(set([str(row[0]) for row in c.fetchall()]))
    DB.close()
    return results 

def pullq_todf(item,att,tn):
    #returns df for select * from db query
    DB = connect()
    query='''SELECT * FROM {t} WHERE {a} LIKE '%{i}%';'''.format(t=tn,a=att,i=item)
    df = pd.read_sql(query, DB)
    DB.close()
    return df

############# PULL SUMMARY STATISTICS #####################################################

def sumt_bytask(tn,field, d1,d2):
    #uses pandas framework to calc amount of time spent on each entry:
    pass

def sumt_bytask_sql(tn,field, d1,d2):
    # Method that is HARD-CODED with fields of table containing days and times
    # calc amount of time spent on each entry by:
    # select from db all the entries that have a task like '%searchTask%' within dates start and end
    # sum up all these times 
    # return: th = total hours summed up, each individual recorded task event 
    DB = connect()
    choose = 'usual' #choose from ['usual','pandas'], to determine which method to use:
    
    if choose == 'usual':
        #1. using usual sqlite3 python query
        c = DB.cursor() 
        c.execute('''SELECT what, day, startTime, endTime FROM dayrecord
            WHERE what LIKE ? COLLATE NOCASE
            AND date(day) BETWEEN date(?) AND date(?)
            ORDER BY day DESC;''', (('%'+field+'%'),d1,d2,) )
        #  doesn not work : format error : :(
        # c.execute("SELECT task, day, startTime, endTime FROM {t}\
        #     WHERE task LIKE {f}\
        #     COLLATE NOCASE\
        #     AND date(day) BETWEEN date({st}) AND date({et})\
        #     ORDER BY day DESC;".format(t=tn, f='%'+field+'%',st=d1, et=d2 ))# (('%'+field+'%'),d1,d2,) )
        results = [tuple([str(i) for i in row ]) for row in c.fetchall()]
        # manipulate data:
        sumt = timedelta(hours=0)
        for ev in results:
            sumt += td(ev[1],ev[2],ev[3])
        th = (sumt.total_seconds()/3600 ) //1
        DB.close()
        return th, results

    elif choose == 'pandas':
        #2. OR, using sqlite3-pandas: pro: column labels come automatically, con: coding is a pain
        query='''SELECT task, day, startTime, endTime FROM completed
            WHERE task LIKE ? COLLATE NOCASE
            AND date(day) BETWEEN date(?) AND date(?)
            ORDER BY day DESC;'''
        df = pd.read_sql(query, DB, params=(('%'+field+'%'),d1,d2,))
        # manipulate data:
        df['hours'] = df[['day','startTime','endTime']].apply(lambda x: td(*x).total_seconds()/3600, axis=1)
        # show descriptive stats, whilst removing NaN
        print(df.agg({'day': 'count', 'hours': ['sum','mean','std']}))

        th = (df['hours'].sum()) //1
        print(str(th)+" hours")
        
        DB.close()
        return th, df
        
    else:
        print("Choose a valid method for function sumt_bytask_sql")

############# CLEAN UP DATABASES #####################################################

#fill in missing fields of associated tables
def find_dangles(t1=T1, t2=T2, max=30, datel=None):
    # finds missing relationships between two tables t1 and t2
    
    # INPUT : names of schemas' tuple fields :
        #optional dates *ds : str
    # OUTPUT : dangles (a list of items) as well as existing senior attributes (list) of the 2nd table

    # perform the queries:
    DB = connect()
    c = DB.cursor()   
    c.execute("PRAGMA foreign_keys = ON;")
    #list of missing relationships, in descending order of *frequency* (note: not cumulative time):
    _k1 = rel_atts[tables.index(t1)]
    _k2 = rel_atts[tables.index(t2)]
    if datel == None: #if no dates supplied , just grab everything ..
        c.execute('SELECT a.{kt} FROM {t1n} a \
                LEFT JOIN {t2n} b USING({kt}) \
                    WHERE b.{kt} IS NULL \
                 GROUP BY a.{kt} ORDER BY COUNT(a.{kt}) DESC \
                    LIMIT {m};'\
                        .format(kt=_k1,t1n=t1, t2n=t2,m=max))
    else : #... otherwise limit your selection to the dates supplied 
        query= 'SELECT a.{kt} FROM {t1n} a \
            LEFT JOIN {t2n} b USING({kt}) \
                WHERE b.{kt} IS NULL \
                AND date(a.day) BETWEEN date({d1}) AND date({d2}) \
             GROUP BY a.{kt} ORDER BY COUNT(a.{kt}) DESC \
                LIMIT {m};'\
                .format(kt=_k1,t1n=t1, t2n=t2,m=max,d1=repr(datel[0]),d2=repr(datel[1]))
        c.execute(query)
    dangles = [str((row[0])) for row in c.fetchall()]
    c.execute('SELECT {kt} FROM {t2n} \
                GROUP BY {kt} \
                ORDER BY COUNT({kt}) DESC;'\
                .format(kt=_k2,t2n=t2)) #super category 
    exsatts = [str((row[0])) for row in c.fetchall()] #existing attributes 
    DB.close()
    print("{} recorded {}'s in the {} table are not found in the {} table.".format(len(dangles),repr(_k1),t1,t2))
    return dangles, exsatts

def print_relshps(t=T3,att1=ATT3,sratt=SEN_ATT3):
    #print a set of relationships in the form of t3 att1 : att2, att2, att2, ...
    
    #alternative 1 : use pandas
    df = pull_todf(t)
    cnames = df.columns.values.tolist()
    grouped = df[att1].groupby(df[sratt])
    out = [(name,list(group)) for name, group in grouped]
    print("\n\t",functools.reduce(lambda x,y : y+":\t"+x, cnames))
    print("\t",'-'*50)
    print_listoflist(out)
    print("\n")
    
def prompt_fillatt(_d,t, att, sen_attr=SEN_ATT3, verbose=True):
    # prompts user to fill in the attribute of a given tuple _d
    # returns (breakbool, insertion) 
        # : breakbool boolean indicating if the code should be continued
        # : insertion which if None indicates abort
    if verbose :
        print ("... (Q to quit & rollback, S to stop, /R to remind of existing attributes' relationships, '' to skip) : \n")

    # implement auto-completion
    attscomplete = MyCompleter(pull_sratt(t,sen_attr)) #create a MyCompleter instance 
    readline.set_completer(attscomplete.complete) #set MyCompleter's complete function as the new readline completer function

    while True :
        ui1=input("... Please specify {} for {}:".format(sen_attr,_d)) # prompt to enter category
        if ui1 == '/R': #remind
            print_relshps(t, att, sen_attr)
        elif ui1 == 'Q': #abort
            print("Filling of dangles aborted. No insertions executed.")
            return False, None
        elif ui1 == 'S': #stop
            print("Filling of dangles stopped. Current list of insertions will be executed. \n")
            return False, []
        elif ui1 == '?': #remind of transactions containing that dangled attribute
            print(pullq_todf(_d,att,tn=T1))
        else:
            return True,ui1

def fill_dangles(dangles, exatts, t2=T2,att = ATT2 , sen_attr = SEN_ATT2,t3=T3, sen_attr3=SEN_ATT3):
    # finds missing relationships between two tables t1 and t2
    # example : fill in 2nd table "tasks" to match the table dayrecord 'what' field
    # when an entry in dayrecord does not have a matching 'task' field in table tasks, prompt user to fill that in
    
    # TODOs 
    # modification : include readline module to use predictive keying in
    
    #prompt user to either add one of the dangles to one of the existing attributes, or else create a new attribute
    # which is then added to the senior table :    
    print("Please add a {} for each {}, either from following list or creating a new one:".format(sen_attr,att))
    l = len(dangles)
    i = 0 #current position in dangles array
    insertions = []
    while i < l:
        _d = dangles[i]
        contbool, insert = prompt_fillatt(_d,t2, att, sen_attr)
        if contbool == False: #either stop or abort
            if insert is None: #if prompt has gotten an abort, then delete insertions list an abort
                insertions = []
            break #exit loop
        elif insert == '': #skip this item
            print("...skipped...")
            i += 1 
            continue 
        else: #add this item
            insertions.append((_d,insert))
            i += 1
            # <> : now fill in for higher-category if it s a new item
    if insertions:
        #exited loop, now write to DB:
        DB = connect()
        c = DB.cursor()   
        c.execute("PRAGMA foreign_keys = ON;")
        num_ins = 0 #keeps track of number of executed INSERT INTO
        for item in insertions:
            try:
                # attempt tuple insertion into t2:
                # c.execute('INSERT INTO {tn} ({att1},{att2}) VALUES {tuple};'.\
                #     format(tn = t2, att1 = att, att2 = sen_attr,tuple=item))
                #note format of query to avoid sql injection vulnerability:
                c.execute('INSERT INTO {tn} ({att1},{att2}) VALUES (?,?);'.\
                    format(tn = t2, att1 = att, att2 = sen_attr),item)
            except (sqlite3.IntegrityError, sqlite3.OperationalError) as err:  
                if 'foreign key' in str(err).lower() :                
                    print("...** {} ** isn't in the category table:".format(item[1]))
                    _, insert2 = prompt_fillatt(item[1],t3,sen_attr, sen_attr3, verbose=False)
                    # insert t2's foreign key tuple into t3 : 
                    c.execute('INSERT INTO {tn} ({att1},{att2}) VALUES (?,?);'.\
                        format(tn = t3, att1 = sen_attr, att2 = sen_attr3),(item[1],insert2,))
                    # re-attempt tuple insertion into t2:
                    c.execute('INSERT INTO {tn} ({att1},{att2}) VALUES (?,?);'.\
                        format(tn = t2, att1 = att, att2 = sen_attr),item)
                    num_ins += 1
                else :
                    print(".. !! Non-foreign key integrity/operational error encountered : ",err)
            except: #general error
                print("Insertion into table not completed -reason unknown.")
                raise
                break
            else:
                num_ins += 1 
        ans = input("Number of insertions executed = {}. Proceed to commit to database ? (Y/N)".format(num_ins))
        if ans.lower() == 'y':
            DB.commit()
        else :
            DB.rollback()
            print("Completion of insertions aborted and not executed.")
        DB.close()

############# ANALYZE ##########################################################

# calculate stats re how much time spent on given type of task 
# looks up appropriate attribute for given supplied table

def activitysnap(tn,d1,d2,item=None):
    #snapshot between 2 dates showing avg starting time, avg spent time (total time / # of times), total time per category
    # where category depends on the table queried
    #OPTIONS : item = specifies if the query is only for focusing on a certain item (eg Yoga or PhysicalExercise)
    # should return df so that the user can then operate on the data
    
    explstr = "\nThis activitysnap returns (df, reddf, df2, df2_reset) where \n \
                    - df is the raw day, start, end, att, duration dataframe \n \
                    - reddf is the start, duration, att, weekno. dataframe \n \
                    - df2 is the duration grouped by week & att \n \
                    - df2_reset is df2 reset grouped by week . \n \n \
                Probably better to call activitysnap from python cmd line , import pandas & do own analysis."
    print(explstr)
    att = rel_atts[tables.index(tn)]#lookup in table
    if not item : #perform queries, using left join to include all the dangling attributes (ie those missing in more senior tables)
        if tn == T1:
            query =  'SELECT day, startTime, endTime, {a} FROM {t} \
                       WHERE date(day) BETWEEN date(?) AND date(?) \
                    ORDER BY day DESC;'.\
                    format(a=att,t=tn)
        elif tn == T2 : 
            query = 'SELECT day, startTime, endTime, {a} \
                       FROM {t1} LEFT JOIN {t2} USING({catt1}) \
                      WHERE date(day) BETWEEN date(?) AND date(?) \
                      ORDER BY day DESC;'.\
                        format(a=att,t1=T1,t2=T2,catt1=ATT1)
        elif tn == T3:
            query = 'SELECT day, startTime, endTime, {a} \
                       FROM ({t1} LEFT JOIN {t2} USING({catt1})) \
                       LEFT JOIN {t3} USING({catt2}) \#(SELECT * FROM {t3}) \
                      WHERE date(day) BETWEEN date(?) AND date(?) \
                      ORDER BY day DESC;'.\
                        format(a=att,t1=T1,t2=T2,t3=T3, catt1=ATT1,catt2=rel_atts[1])
        elif tn == T4:
            query = 'SELECT day, startTime, endTime, {a} \
                       FROM (({t1} LEFT JOIN {t2} USING({catt1})) \
                       LEFT JOIN {t3} USING({catt2})) \
                       LEFT JOIN {t4} USING({catt3}) \
                      WHERE date(day) BETWEEN date(?) AND date(?) \
                      ORDER BY day DESC;'.\
                        format(a=att,t1=T1,t2=T2,t3=T3, catt1=ATT1,catt2=rel_atts[1],catt3=rel_atts[2])
            
    # query and load into df :
    DB = connect()
    c = DB.cursor()
    df = pd.read_sql(query, DB,params=(d1,d2,))
    # print("Query returns :\n",df.head(10))
    
    #convert strings into appropriate time objects
    df['start'] = df[['day','startTime']].apply(lambda x : dtobj(x[0],x[1]),axis=1) #datetime
    df['duration'] = df[['day','startTime','endTime']].apply(lambda x : td(x[0],x[1],x[2]),axis=1) #timedelta object
    
    dindex = pd.DatetimeIndex(df['day']) #creates datetime index
    reddf = df[['start','duration',att]].set_index(dindex) #reduced dataframe
    # print(reddf.head())
    # df['day'] = df['start'].apply(lambda x : x.date()) #replace string with date object, but this doesn't allow grouping?
    
    # trying to group by week ...
    print("Performing group operations on df....")
    methodc = input("Choose method (m = mean,default s = sum, c = count )")
    meantime = lambda tdarr : sum(tdarr,timedelta())/len(tdarr)
    methodd = {'m': meantime,'s':'sum','c':'count'}
    if methodc not in methodd:
        methodc = 's'
    reddf['week']=reddf['start'].dt.week
    df2=reddf.groupby(['week',att]).agg({'duration':methodd[methodc]}) #groups by week first, summing across duration; start & day which can't be added disappear
    df2_reset=df2.reset_index().sort_values(by=['week','duration'], ascending=[False,False]) #restores index, restores columns week, what
    print("..... the top durations grouped by week : ")
    print(df2_reset.groupby('week').head(10)) #only shows the top 5 results in each week
    return (df, reddf, df2, df2_reset)

    # produce 2 groupby objects : to answer, how much time have I spent on this, and what does my day (then week/month/etc) look like :
    
def activityroll():
    # OUTPUT : rolling query showing by intvl  :
    pass

############# CODE TESTING #####################################################
def main():
    # #tests to run:

    print("Welcome to dayAnalyzer. Choose what date range interested in:")
    datel=[]
    datel.append(input("Choose: Start date (FMT yyyy-mm-dd) for analysis  (Enter to skip): "))
    datel.append(input("Choose: End date : "))
    if ('' in datel) or (datel[0]>datel[1]):
        print("Date constriction skipped...")
        datel=None

    print("Now choose what to do :")
    while True:
        choice = input("Choose: F for Fill dangles; S for Summary  :")
        if choice not in {'F','S'}:
            print("Please rechoose a valid choice.") 
        break
    

    #overwride for Testing purposes:
    s = '2018-05-01'
    e = '2018-05-09'
    datel = (s,e)

    # #sumt_bytask_sql:
    # tn = 'dayrecord'
    # task = 'yoga'

    # tt,_ = sumt_bytask_sql(tn,task,s,e)
    # print(tt)
    # print(tobj(startt))
    # print(dtobj(day,startt))
    
    if choice == 'F':
        # # Finds missing relationships between two tables t1 and t2
        # #example : fill in 2nd table "tasks" to match the table dayrecord 'what' field
        # perform dangle search & filling in :
        dangles, exsatts = find_dangles(datel=datel) 
        fill_dangles(dangles, exsatts)

    elif choice == 'S':
        # Summarizing data :
        # ... between 2 dates:
        print("...Testing summarizing data : ")
        t = T1
        df,_,_,_ = activitysnap(t,s,e)
        # df.head()

    # #Test Print similar phrases:
    # print("...Testing calculate similar phrases : ")
    # att = rel_atts[tables.index(t)]
    # l = pd.unique(df[att]).tolist()
    # print("....number of phrases = ",len(l),"....")
    # phpairs = TestStr.mostsimilar(l)
    # for p in phpairs:
    #         print(repr(p[0]),"~",repr(p[1]),":",p[2] )

    #pulling tables :
    # print("...Testing pulling and printing tables : ")
    # (df_dr, _ , _ ) = pulltables()
    # print(df_dr.head()) 

if __name__ == '__main__':
    main()



