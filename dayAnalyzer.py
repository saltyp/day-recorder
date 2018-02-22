import sys, sqlite3, re
import datetime as dt
import functools
from statistics import mean, stdev
from tabulate import tabulate
import readline

import pandas as pd
import numpy as np

import TestDatetime

if 'libedit' in readline.__doc__:
    readline.parse_and_bind("bind ^I rl_complete")
else:
    readline.parse_and_bind("tab: complete")


def connect():
    """Connect to the sqlite3 database.  Returns a database connection."""
    return sqlite3.connect("dayPlanner.db")

############# SUMMARY STATISTICS #####################################################

def sumtime_bytask(task, d1,d2):
    # select from db all the entries that have a task like '%searchTask%' within dates start and end
    # calc amount of time spent on each entry
    # sum up all these times 
    # return: th = total hours summed up, each individual recorded task event 
    DB = connect()
    choose = 'pandas' #choose from ['usual','pandas'], to determine which method to use:
    
    if choose == 'usual':
        #1. using usual sqlite3 python query
        c = DB.cursor() 
        c.execute('''SELECT task, day, startTime, endTime FROM completed
            WHERE task LIKE ?
            COLLATE NOCASE
            AND date(day) BETWEEN date(?) AND date(?)
            ORDER BY day DESC;''', (('%'+task+'%'),d1,d2,) )
        results = [tuple([str(i) for i in row ]) for row in c.fetchall()]
        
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
        
        df = pd.read_sql(query, DB, params=(('%'+task+'%'),d1,d2,))
        df['elapsedt'] = df[['day','startTime','endTime']].apply(lambda x: TestDatetime.td(*x), axis=1)
        th = (df['elapsedt'].sum().total_seconds())/3600 //1
        print(str(th)+" hours")
        DB.close()
        return th, df
        #manipulate data:
    else:
        print("Choose a valid method for function sumtime_bytask")


############# CODE TESTING #####################################################


def main():
    #tests to run:
    task = 'AI -'
    s = '2017-01-01'
    e = '2018-01-01'
    tt,_ = sumtime_bytask(task,s,e)
    print(tt)
    # print(tobj(startt))
    # print(dtobj(day,startt))
    # print(sumtime_bytask(day,startt,endt))
  
if __name__ == '__main__':
    main()
