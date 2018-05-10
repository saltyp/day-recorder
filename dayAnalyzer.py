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
T4 = 'supercat'
ATT4 = SEN_ATT3
SEN_ATT4 = 'category'
tables = (T1,T2,T3,T4)
rel_atts = (ATT1, SEN_ATT2, SEN_ATT3, SEN_ATT4)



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
            WHERE what LIKE ?
            COLLATE NOCASE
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
            WHERE task LIKE ?
            COLLATE NOCASE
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
def find_dangles(t1=T1, relatt1 = ATT1, t2=T2,relatt2 = ATT2 , sen_attr2 = SEN_ATT2 , max=30):
    # finds missing relationships between two tables t1 and t2
    
    # INPUT : names of schemas' tuple fields :
        # relatt1 : name of the field (keyname_here) in the table #1 being queried
        # relatt2 :  -"- in the table #2 -"- to which the above should correspond
        # sen_attr2 : the key's other more 'senior' tuple in the table #2
    # OUTPUT : dangles (a list of items) as well as existing senior attributes (list) of the 2nd table

    # perform the queries:
    DB = connect()
    c = DB.cursor()   
    c.execute("PRAGMA foreign_keys = ON;")
    #list of missing relationships, in descending order of *frequency* (note: not cumulative time):
    c.execute('SELECT a.{k1} FROM {t1n} a LEFT JOIN {t2n} b ON a.{k1} = b.{k2} \
                WHERE b.{k2} IS NULL \
                GROUP BY a.{k1} ORDER BY COUNT(a.{k1}) DESC \
                LIMIT {m};'\
                .format(k1=relatt1, k2=relatt2,t1n=t1, t2n=t2,m=max))
    dangles = [str((row[0])) for row in c.fetchall()]
    c.execute('SELECT {kt} FROM {t2n} \
                GROUP BY {kt} ORDER BY COUNT({kt}) DESC;'\
                .format(kt=sen_attr2,t2n=t2)) #super category 
    exsatts = [str((row[0])) for row in c.fetchall()] #existing attributes 
    DB.close()
    print("{} recorded {}'s in the {} table are not found in the {} table.".format(len(dangles),relatt1,t1,t2))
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

    # #alternative 2 :
    # DB = connect()
    # c = DB.cursor()   
    # c.execute("PRAGMA foreign_keys = ON;")
    # c.execute('SELECT {hatt} FROM {_t} \
    #             GROUP BY {hatt} ORDER BY COUNT({hatt}) DESC;'\
    #             .format(hatt=sratt,_t=t)) #head attribute
    # headatts=[str((row[0])) for row in c.fetchall()] #head attributes 
    # print(headatts)
    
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
    
    att = rel_atts[tables.index(tn)]#lookup in table
    if not item :
        if tn == T1:
            query = 'SELECT day, startTime, endTime, {a} \
                FROM {t} WHERE date(day) BETWEEN date(?) AND date(?) ORDER BY day DESC;'.\
                format(a=att,t=tn)
        elif tn == T2 : 
            query = 'SELECT day, startTime, endTime, {a} FROM {t1} LEFT JOIN {t2} USING({catt1}) \
                WHERE date(day) BETWEEN date(?) AND date(?) ORDER BY day DESC;'.\
                format(a=att,t1=T1,t2=T2,catt1=ATT1)
        elif tn == T3:
            query = ''
        elif tn == T4:
            query = 'T4 not set up yet'
            
    # query and load into df :
    DB = connect()
    c = DB.cursor()
    df = pd.read_sql(query, DB,params=(d1,d2,))
    print("Query returns :\n",df.head(10))
    
    #convert strings into appropriate time objects
    df['start'] = df[['day','startTime']].apply(lambda x : dtobj(x[0],x[1]),axis=1) #datetime
    df['duration'] = df[['day','startTime','endTime']].apply(lambda x : td(x[0],x[1],x[2]),axis=1) #timedelta object
    
    dindex = pd.DatetimeIndex(df['day']) #creates datetime index
    reddf = df[['start','duration',att]].set_index(dindex) #reduced dataframe
    # df['day'] = df['start'].apply(lambda x : x.date()) #replace string with date object, but this doesn't allow grouping?
    

    # trying to group by week ...
    print("Performing group operations on df....")
    reddf['week']=reddf['start'].dt.week
    df2=reddf.groupby(['week',att]).agg({'duration':'sum'}) #groups by week first, summing across duration; start & day which can't be added disappear
    df2_reset=df2.reset_index().sort_values(by=['week','duration'], ascending=[True,False]) #restores index, restores columns week, what
    print("..... the top durations grouped by week : ")
    df2_reset.groupby('week').head(5) #only shows the top 5 results
    return (df, reddf, df2, df2_reset)

    # produce 2 groupby objects : to answer, how much time have I spent on this, and what does my day (then week/month/etc) look like :
    


def activityroll():
    # OUTPUT : rolling query showing by intvl  :
    pass




############# CODE TESTING #####################################################
def main():
    # #tests to run:

    # #sumt_bytask_sql:
    # tn = 'dayrecord'
    # task = 'yoga'
    s = '2018-05-01'
    e = '2018-05-08'
    # tt,_ = sumt_bytask_sql(tn,task,s,e)
    # print(tt)
    # print(tobj(startt))
    # print(dtobj(day,startt))
    
    # #finds missing relationships between two tables t1 and t2
    # #example : fill in 2nd table "tasks" to match the table dayrecord 'what' field
    # dangles, exsatts = find_dangles() 
    # fill_dangles(dangles, exsatts)

    # analyzes data :
    # ... between 2 dates:
    t = T1

    df,_,_,_ = activitysnap(t,s,e)
    df.head()

    #Test Print similar phrases:
    """print("...Testing calculate similar phrases : ")
                att = rel_atts[tables.index(t)]
                l = pd.unique(df[att]).tolist()
                print("....number of phrases = ",len(l),"....")
                phpairs = TestStr.mostsimilar(l)
                for p in phpairs:
                        print(repr(p[0]),"~",repr(p[1]),":",p[2] )
            """
    # ... rolling :





    #pull tables :
    # (df_dr, _ , _ ) = pulltables()
    # print(df_dr.head()) 

if __name__ == '__main__':
    main()



"""
def collapseName(expensestn,likestr, newname):
    #tn is table name, likestr is the sql lookup, newname is the new name the recipient should be set to
    #  ADJUSTED : only change amount if non-unique date AND amount are found : ie for each date, if amount is same, then adjust the amounts for the same amounts

    incr = 0.01 #amount to infincrement the transaction amts by in order to avoid getting a unique transaction constraint failure
    
    DB = connect()
    c = DB.cursor()   
    c.execute("PRAGMA foreign_keys = ON;")
    c.execute('''SELECT pID, day, recipient, amount FROM {tn} 
        WHERE recipient LIKE ? COLLATE NOCASE;'''\
        .format(tn=expensestn),('%'+likestr+'%',))
    trl = [ [str(item) for item in row] for row in c.fetchall()]
    # print 'Recipients with name containing %s : %d transactions: ' %(likestr, len(trl))
    # namedist = list(set(retcol(trl,2))) 
    # for i in list(set(retcol(trl,2))):
    #     print i
    # # ADD : prompt for proceed or adjust name
    distdates = list(set(retcol(trl,1)))
    # if same dates exist, then adjust infincrementally amount for all transactions one that date st none are similar
    # ADJUSTED : only make changes only for amounts that are equal on same date
    if len(distdates) < len(trl): 
        print '...duplicate dates found. Proceeding to analyze amounts ...'
        for oned in distdates:
            # only give those transactions for which duplicate amounts
            c.execute('''SELECT * FROM {tn} WHERE recipient LIKE ? COLLATE NOCASE 
               and date(day) = ? and amount in
               (select amount from {tn} where recipient like ? COLLATE NOCASE and date(day) = ?
               group by amount having count(*)>1);'''\
               .format(tn=expensestn),('%'+likestr+'%',oned,'%'+likestr+'%',oned,))
            dayts = [ [str(item) for item in row] for row in c.fetchall() ]
            # for each of this days transaction, adjust amounts by inf amount, starting from 2nd & up: 
            if len(dayts) > 1 : #this is probably REDUNDANT
                # adjust amount
                for i, t in enumerate(dayts) :
                    if i > 0:
                        c.execute('''UPDATE {tn} SET amount = (amount + ?*?) 
                            WHERE pID = ?;'''.format(tn=expensestn),(i,incr,t[0],))
    # now batch adjust name
    c.execute('''UPDATE {tn} SET recipient = ? 
                    WHERE recipient LIKE ? COLLATE NOCASE;'''.format(tn=expensestn),(newname,'%'+likestr+'%',))
    DB.commit()
    DB.close()

def showNames(expensestn, likestr):
    # show names like likename
    DB = connect()
    c = DB.cursor()   
    c.execute("PRAGMA foreign_keys = ON;")
    c.execute('''SELECT pID, day, recipient, amount FROM {tn} 
        WHERE recipient LIKE ? COLLATE NOCASE;'''\
        .format(tn=expensestn),('%'+likestr+'%',))
    trl = [ [str(item) for item in row] for row in c.fetchall()]
    print 'Recipients with name containing %s : %d transactions: ' %(likestr, len(trl))
    namedist = list(set(retcol(trl,2))) 
    for i in list(set(retcol(trl,2))):
        print i
    showmore = raw_input('...show actual transactions (Y for yes, otherwise other key)? :')
    if showmore == 'Y':
        # show all transactions related to that name 
        printll(('pID' , 'day', 'recipient','amount'), trl)
    DB.close()

def scrubDuplNames():
    tn = raw_input('Enter table to scrub: ')
    likename = raw_input('..Enter what name contains: ')
    showNames(tn,likename)
    proceed = raw_input('..Would you like to proceed (Y for yes, otherwise other key)? ')
    if proceed == 'Y':
        toname = raw_input('...Enter scrubbed name: ')
        print '...collapsing names...'
        collapseName(tn,likename,toname)
        print ' ...Done collapsing...'
    else : 
        print '... Aborting...'
    print '...Exit.'
# ----------------------------------------------------------------------------------------------------------------



def scrubMissPayees():
    fillPayees('expenses','payees')

    def fillPayees(expensestn, payeestn):
    # INPUT : payees table name, expenses table name
    # Hard-Coded : categories table
    # this fills in the payees [payee, pmtcategory] table by matching expenses [pID, date, recipient== payee, amount ] table ag payees table
    # create list of distinct recipients from expenses table (eg SELECT DISTINCT(recipient) FROM expenses;)
    # modification : include readline module to use predictive keying in
        
        # readline.parse_and_bind("bind ^I rl_complete")

        DB = connect()
        c = DB.cursor()   
        c.execute("PRAGMA foreign_keys = ON;")
        # list of unique recipients:
        c.execute('SELECT recipient, SUM(-amount) AS sumamt from {tn} GROUP BY recipient ORDER BY sumamt DESC;'.format(tn=expensestn)) 
        # recipl = [str(row[0]) for row in c.fetchall()] #can throw a UnicodeEncodeError: 'ascii' codec can't encode character u'\xc9'
        recipl = [str((row[0])) for row in c.fetchall()]
        recipl = list(set(recipl))
        # list of payees:
        c.execute('SELECT payee, pmtcategory from {tn} GROUP BY payee;'.format(tn=payeestn))       
        payeel = [str(row[0]) for row in c.fetchall()] 
        # for each name in expenses list, see if that name is contained in payees table:
        num = len([x for x in recipl if x not in payeel])
        if num > 0 :
          # get from categories table head_cat which will later be used as choices :
          c.execute('SELECT DISTINCT head_cat from {tn};'.format(tn='categories'))
          head_catl = [str(row[0]) for row in c.fetchall()]
          # create a list of exp_cat, head_cat from table:
          c.execute('SELECT * from {tn};'.format(tn='categories'))
          expcats = [(str(row[0]), str(row[1])) for row in c.fetchall()] #this is a list of tuples
          
          print "\n %s recipients in the transaction list are not found in PAYEES [payee, pmtcategory] table." %num
          print 'Please add a pmtcategory for each recipient, from following list of super categories: \n'       
          
          for item in head_catl:
            subitems = [i[0] for i in expcats if i[1] == item]
            tex = "\t %s : " %item 
            for j in subitems:
              tex = tex+" %s, " %j
            print tex  

          print ("\n (Q to quit & rollback, S to stop, ? to query related transactions) : \n")
          for r in recipl:
            if r not in payeel :
              # first prompt for head_cat & then drill down to exp_cat
              # prompt for head_cat:
              completer = MyCompleter(head_catl) #create a MyCompleter instance 
              readline.set_completer(completer.complete) #set MyCompleter's complete function as the new readline completer function
              ans1 = raw_input("%s super-category:  " %r ) # prompt to enter category
              if ans1 == '?':
                print ("\n ... transactions related to %s :" %r)
                alltransxByN(expensestn, r)
                ans1 = raw_input("\n %s super-category:  " %r )
              # prompt for exp_cat:
              if ans1 in head_catl:
                # show sub-categories:
                exp_catl = [item[0] for item in expcats if item[1] == ans1]

                completer = MyCompleter(exp_catl) #create a MyCompleter instance 
                readline.set_completer(completer.complete) #set MyCompleter's complete function as the new readline completer function
                ans = raw_input("\t %s 's expense-category within %s:  " %(r, ans1)) # prompt to enter category
                if ans == 'Q':
                  DB.rollback()
                  break
                elif ans == 'S':
                  DB.commit()
                  break
                else :
                  for attempt in range(2):
                    try:          
                      c.execute('INSERT INTO {tn} (payee, pmtcategory) VALUES (?,?);'.\
                          format(tn = payeestn), (r, ans,))
                    except (sqlite3.IntegrityError, sqlite3.OperationalError) as err:  
                      print "Error given : ",err
                      if 'FOREIGN KEY' in str(err) :                
                        addf = raw_input("%s isn't in the category table. Would you like to add it (Y/N)? " %ans)
                        if addf == 'Y' :
                          headcat = raw_input("Please specify head category for %s :  " %ans)
                          c.execute('INSERT INTO {tn} (exp_cat, head_cat) VALUES (?,?);'.format(tn = 'categories'), (ans, headcat,))
                        else :
                          break
                    except:
                      print "Not entered (reason unknown)"
                      break
                    else:
                      break
              else:
                #if entered super-category is not in head_catl, then do nothing (eg carriage return just entered) unless Q or S
                if ans1 == 'Q':
                  DB.rollback()
                  break
                elif ans1 == 'S':
                  DB.commit()
                  break
                else : 
                  pass    
        DB.commit()
        DB.close()

    -------------------------------------------------------------------------------------------------------------------------

    def dbExtract():
        # exproll(sd,ed,intvl, mode, *fsort): #mode = { recip, cat, hc }
        # exprollByp(payee, sd, ed, intvl):
        choices = [ '1. Rolling summary.',
                '2. Simple summary btw 2 dates.']   
        while True :
            print '\n Please detail form of extract: (or Enter to exit):'
            for i in choices:
                print i
            choice = raw_input("\t ...Choice:  ")
            if choice =='':
                break
            else:
                #ADD : prompt here for dates, feed this forward & possibly allow prompt to change
                dates = specdates() 
                if int(choice) == 2 :
                    dbExtract2dates(dates)
                elif int(choice) == 1 :
                    intvl = raw_input("Please enter rolling interval in weeks :")
                    dbExtractRoll(dates,intvl)
                else:
                    print 'Please make a valid choice.'

    def dbExtractRoll(dates,intvl):
        # this method produces a rolling table which shows stat by month : eg startdate | enddate | 
        # uses following methods :
        # exproll(sd,ed,intvl, mode, *fsort): #mode = { recip, cat, hc }
        # exprollByp(sd, ed, intvl, payee, ??):
        choices = [ '1. Rolling breakdown by head expense category for all transactions.',
                '2. '+17*'.'+' by pmt category within head category.',
                '3. '+17*'.'+' by payee within pmt category.',
                '4. '+17*'.'+' for one payee.']
        argprompt = ['expenses tn','head pmt category (eg adobe)','pmt category (eg renovation)','payee (eg XXL)']
        mode = ['hc','cat','recip']
        while True :
            print '\n Please detail what kind of extract: (or Enter to exit):'
            for i in choices: 
                print i
            choice = raw_input("\t ...Choice:  ")
            if choice =='':
                break
            else:
                # try :
                    choice = int(choice)
                    if (choice-1) in range(len(choices)):
                        if choice != 1: #NOT by hc
                            # produce completer lists
                            # readline.parse_and_bind("bind ^I rl_complete")
                            infol = retCats(None,mode[choice-2])
                            completer = MyCompleter(infol) #create a MyCompleter instance 
                            readline.set_completer(completer.complete)
                            # link this to the myarg prompt
                            myarg = raw_input("Please enter %s (or ? to show categories):" %argprompt[choice-1])
                            if myarg =='?' :
                                showcats()
                                myarg = raw_input("Please enter %s :" %argprompt[choice-1])

                        if choice == 4 : #for one payee
                            exprollByp(dates[0], dates[1], intvl, myarg)
                        elif choice == 1 : #by hc
                            exproll(dates[0], dates[1], intvl, mode[choice-1])
                        else:
                            exproll(dates[0], dates[1], intvl, mode[choice-1],myarg)
                # except:
                #   print 'Error processing dbExtractRoll try block.Ensure choice # valid.'

    def dbExtract2dates(dates):
        choices = [ '1. Summary btw the dates by head category',
                '2. '+21*'.'+' by pmtcategory within one head category.',
                '3. '+21*'.'+' by payee within one pmtcategory.',
                '4. '+21*'.'+' by date for one payee.',
                '5. Raw output of all transactions grouped by payee.',
                '6. '+21*'.'+' ungrouped, by date.']  
        argprompt = ['expenses tn','head category (eg Adobe)','pmt category (eg Renovation)', 
                    'payee (eg XXL)','expenses tn','expenses tn']
        methods = [expensesnap,expdd0,expdd,expdd2, expddrawg,alltrans]
        while True :
            print '\n Please detail what kind of simple extract: (or Enter to exit):'
            for i in choices: 
                print i
            choice = raw_input("\t ...Choice:  ")
            if choice =='':
                break
            else:
                # try :
                    choice = int(choice)
                    myarg = raw_input("Please enter %s :" %argprompt[choice-1])
                    # dates = specdates()
                    methods[choice-1](myarg,dates[0],dates[1])
                # except:
                #     print 'Error processing dbExtract try block. Poss reason: query gave no result.'

    def promptNcallmethods():
        taskchoices = ['1. Load txt file into expenses database table.',
                '2. Database statistics.',
                '3. Extract summary from db']
        methods = [upload2db, ptableStats, dbExtract]
        while True :
            print '\n Please choose a task to perform amongst the preceding (or Enter to exit):'
            for i in taskchoices: 
                print i
            choice = raw_input("Choice:  ")
            if choice =='':
                break
            else:
                # try :
                choice = int(choice)
                methods[choice-1]()




        """




