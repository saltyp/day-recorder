import sys, sqlite3, re
import datetime as dt
import functools
from statistics import mean, stdev
from tabulate import tabulate
import readline

import pandas as pd
import numpy as np

import TestDatetime
# import PandaSQL as ps 

if 'libedit' in readline.__doc__:
    readline.parse_and_bind("bind ^I rl_complete")
else:
    readline.parse_and_bind("tab: complete")


def connect():
    """Connect to the sqlite3 database.  Returns a database connection."""
    return sqlite3.connect("dayPlanner.db")

############## PULL RAW DATA FROM DB #####################################################
def pulltables():
    # using pandas framework, pull all the tables from db into pandas df
    # which we then return 
    DB = connect()
    c = DB.cursor()
    q1='''SELECT * FROM dayrecord
            ORDER BY day DESC;''' #dayrecord OR completed 
    q2='''SELECT * FROM tasks;'''
    q3='''SELECT * FROM projects;'''
    df_dayrecord = pd.read_sql(q1, DB)
    df_tasks = pd.read_sql(q2, DB)
    df_cats = pd.read_sql(q3, DB)
    return (df_dayrecord, df_tasks, df_tasks)

def pull_todf(tn):
    #pulls table into pandas dataframe
    # ARGUMENT: tn : table name 
    DB = connect()
    query='''SELECT * FROM {t};'''.format(t=tn)    
    #can do it using read_sql....
    df = pd.read_sql(query, DB)
    DB.close()
    return df


############# PULL SUMMARY STATISTICS #####################################################


def sumt_bytask(tn,field, d1,d2):
    #uses pandas framework to calc amount of time spent on each entry:
    pass

def sumt_bytask_sql(tn,field, d1,d2):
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
        sumt = dt.timedelta(hours=0)
        for ev in results:
            sumt += TestDatetime.td(ev[1],ev[2],ev[3])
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
        df['hours'] = df[['day','startTime','endTime']].apply(lambda x: TestDatetime.td(*x).total_seconds()/3600, axis=1)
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
def find_dangles(t1='dayrecord', relatt1 = 'what', t2='tasks',relatt2 = 'task' , sen_attr2 = 'project' , max=30):
    # finds missing relationships between two tables t1 and t2
    
    # INPUT : names of schemas' tuple fields :
        # relatt1 : name of the field (keyname_here) in the table #1 being queried
        # relatt2 :  -"- in the table #2 -"- to which the above should correspond
        # sen_attr2 : the key's other more 'senior' tuple in the table #2
    # OUTPUT : dangles as well as existing senior attributes of the 2nd table

    # perform the queries:
    DB = connect()
    c = DB.cursor()   
    c.execute("PRAGMA foreign_keys = ON;")
    #list of missing relationships, in descending order of frequency:
    c.execute('SELECT {k1} FROM {t1n} a LEFT JOIN {t2n} b ON a.{k1} = b.{k2} \
                WHERE b.{k2} IS NULL \
                GROUP BY {k1} ORDER BY COUNT({k1}) DESC \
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


def print_listoflist(out,2):
    pass

def print_relshps(t='activities',att1='project',sratt='activity'):
    #print a set of relationships in the form of t3 att1 : att2, att2, att2, ...

    #alternative 1 : use pandas
    df = pull_todf(t)
    # atts = [c for c in pd.unique(df[att1])]
    grouped = df[att1].groupby(df[sratt]) #
    out = [(name,list(group)) for name, group in grouped] #
    print_listoflist(out,2)

    #alternative 2 :
    DB = connect()
    c = DB.cursor()   
    c.execute("PRAGMA foreign_keys = ON;")
    c.execute('SELECT {hatt} FROM {_t} \
                GROUP BY {hatt} ORDER BY COUNT({hatt}) DESC;'\
                .format(hatt=sratt,_t=t)) #head attribute
    headatts=[str((row[0])) for row in c.fetchall()] #head attributes 
    print(headatts)
    



    



    # for hc in headcats:
    #     #find which subcats
    #     c.execute()
    #     subcats=[str((row[0])) for row in c.fetchall()] #existing attributes 
    #     #make string headcat: subcat1, subcat2, ....etc
    # print out the string

    #   for item in head_catl:
    #     subitems = [i[0] for i in expcats if i[1] == item]
    #     tex = "\t %s : " %item 
    #     for j in subitems:
    #       tex = tex+" %s, " %j
    #     print tex  


def fill_dangles(dangles, exatts, t2='tasks',att = 'task' , sen_attr = 'project',t3='activities'):
    # finds missing relationships between two tables t1 and t2
    # example : fill in 2nd table "tasks" to match the table dayrecord 'what' field
    # when an entry in dayrecord does not have a matching 'task' field in table tasks, prompt user to fill that in
    # INPUT ARGS: t = tablename, max = max no of items to return
    
    # TODOs 
    # modification : include readline module to use predictive keying in
    
    #names of schemas' tuple fields:
    
    #prompt user to either add one of the dangles to one of the existing attributes, or else create a new attribute
    #which is then added to the senior table :    

    # prompt user to specify which next-to-top table's attribute for this task to be added to 
    
    print("Please add a {} for each {}, either from following list or creating a new one:".format(sen_attr,att))
    print_relshps(t2, att, sen_attr)

      
    #   for item in head_catl:
    #     subitems = [i[0] for i in expcats if i[1] == item]
    #     tex = "\t %s : " %item 
    #     for j in subitems:
    #       tex = tex+" %s, " %j
    #     print tex  

    #   print ("\n (Q to quit & rollback, S to stop, ? to query related transactions) : \n")
    #   for r in recipl:
    #     if r not in payeel :
    #       # first prompt for head_cat & then drill down to exp_cat
    #       # prompt for head_cat:
    #       completer = MyCompleter(head_catl) #create a MyCompleter instance 
    #       readline.set_completer(completer.complete) #set MyCompleter's complete function as the new readline completer function
    #       ans1 = raw_input("%s super-category:  " %r ) # prompt to enter category
    #       if ans1 == '?':
    #         print ("\n ... transactions related to %s :" %r)
    #         alltransxByN(expensestn, r)
    #         ans1 = raw_input("\n %s super-category:  " %r )
    #       # prompt for exp_cat:
    #       if ans1 in head_catl:
    #         # show sub-categories:
    #         exp_catl = [item[0] for item in expcats if item[1] == ans1]

    #         completer = MyCompleter(exp_catl) #create a MyCompleter instance 
    #         readline.set_completer(completer.complete) #set MyCompleter's complete function as the new readline completer function
    #         ans = raw_input("\t %s 's expense-category within %s:  " %(r, ans1)) # prompt to enter category
    #         if ans == 'Q':
    #           DB.rollback()
    #           break
    #         elif ans == 'S':
    #           DB.commit()
    #           break
    #         else :
    #           for attempt in range(2):
    #             try:          
    #               c.execute('INSERT INTO {tn} (payee, pmtcategory) VALUES (?,?);'.\
    #                   format(tn = payeestn), (r, ans,))
    #             except (sqlite3.IntegrityError, sqlite3.OperationalError) as err:  
    #               print "Error given : ",err
    #               if 'FOREIGN KEY' in str(err) :                
    #                 addf = raw_input("%s isn't in the category table. Would you like to add it (Y/N)? " %ans)
    #                 if addf == 'Y' :
    #                   headcat = raw_input("Please specify head category for %s :  " %ans)
    #                   c.execute('INSERT INTO {tn} (exp_cat, head_cat) VALUES (?,?);'.format(tn = 'categories'), (ans, headcat,))
    #                 else :
    #                   break
    #             except:
    #               print "Not entered (reason unknown)"
    #               break
    #             else:
    #               break
    #       else:
    #         #if entered super-category is not in head_catl, then do nothing (eg carriage return just entered) unless Q or S
    #         if ans1 == 'Q':
    #           DB.rollback()
    #           break
    #         elif ans1 == 'S':
    #           DB.commit()
    #           break
    #         else : 
    #           pass    
    # DB.commit()
    # DB.close()


############# CODE TESTING #####################################################
def main():
    #tests to run:

    #sumt_bytask_sql:
    tn = 'dayrecord'
    task = 'yoga'
    s = '2018-02-01'
    e = '2018-05-01'
    tt,_ = sumt_bytask_sql(tn,task,s,e)
    print(tt)
    # print(tobj(startt))
    # print(dtobj(day,startt))
    
    #pulls in data:
    pull_todf('tasks')

    # finds missing relationships between two tables t1 and t2
    # example : fill in 2nd table "tasks" to match the table dayrecord 'what' field
    dangles, exsatts = find_dangles() 
    print(len(dangles)) 
    fill_dangles(dangles, exsatts)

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






    """




