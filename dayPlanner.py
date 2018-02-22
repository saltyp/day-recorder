#!/usr/bin/env python
# 
# dayPlanner.py -- implementing functions to track planned and actualized activities
#

import sys, sqlite3, re
# from datetime import *
import datetime as dt
from statistics import mean, stdev
from tabulate import tabulate
import readline

import TestDatetime

if 'libedit' in readline.__doc__:
    readline.parse_and_bind("bind ^I rl_complete")
else:
    readline.parse_and_bind("tab: complete")


def connect():
    """Connect to the sqlite3 database.  Returns a database connection."""
    return sqlite3.connect("dayPlanner.db")

############# SETTING UP #####################################################

def createTables():
    DB = connect()
    c = DB.cursor()
    #previously had the 1key as activity, category but this would require other tables referencing this to also reference both fields
    c.execute("CREATE TABLE IF NOT EXISTS activities (activity TEXT, category TEXT, PRIMARY KEY activity;") 
    c.execute("CREATE TABLE IF NOT EXISTS planned (day TEXT, startTime TEXT, endTime TEXT, task REFERENCES activities(activity));")
    c.execute("CREATE TABLE IF NOT EXISTS completed (day TEXT, startTime TEXT, endTime TEXT, task REFERENCES activities(activity));")

def clearAllTables():
    """Remove all entries from tables in the database."""
    DB = connect()
    c = DB.cursor()
    c.execute("DELETE FROM activities;")
    c.execute("DELETE FROM planned;")
    c.execute("DELETE FROM completed;")
    DB.commit() #provides concurrency 
    DB.close()

def clearTable():
    """Remove all entries of a specified table from the database."""
    DB = connect()
    c = DB.cursor()
    table = 'planned'
    c.execute('DELETE FROM {tn};'.format(tn=table))
    DB.commit() #provides concurrency 
    DB.close()

# create a list of dicts of the activities, return this and print this to screen
def showActivities():
    """Show the current tables"""
    DB = connect()
    c = DB.cursor()   
    #  OBS : how you need to have cursor fetch the items from db before having anything to work on
    c.execute("SELECT * FROM activities")   
    # create a list of tuples now, using list comprehension where fetchall returns the table as a list (of tuples)
    activities = [(str(row[0]), str(row[1])) for row in c.fetchall()]
    print '(Activity ,\t Category) :'
    for item in activities : 
        print item
    DB.close()
    # return activities

# add a new activity to the activities table
def addActivity(act, categ):
    DB = connect()
    c = DB.cursor()
    # may want to enclose the following in another try : except Exception , e: print 'ERROR:',e[0]
    try:
        c.execute('INSERT INTO activities VALUES (?, ?);', (act,categ,))        
    except sqlite3.IntegrityError:
        DB.rollback()        
        print "An activity, category pair must be unique. Dont add the activity as it already exists."
    else:
        DB.commit()
    DB.close()

# return a user-input activity
def readNewActivity():
    # to be refined later
    newAct = []
    newAct.append(raw_input('Please input activity : '))
    newAct.append(raw_input('Please input associated activity category : '))
    return newAct

# read in an activity, either new or already existing
def readInActivity():
    DB = connect()
    c = DB.cursor()
    # get current list of activities
    c.execute("SELECT * FROM activities")
    acts = [(str(row[0]), str(row[1])) for row in c.fetchall()] #this is a list of tuples
    acts = dict(acts) #produce a dict from it   

    # read in activity plan
    task = raw_input('Please input planned task:')
    if task not in acts: #this can only check the key part of the key:value dict pair
        ans = raw_input('This activity is not defined yet. Do you want to add a new one? (Y/N)')
        if ans == 'Y' :
            newAct = readNewActivity() #CHANGE : to use the task read in above
            addActivity(newAct[0],newAct[1])
        else :
            print "In that case, please choose one of the following already-defined activities: "
            for item in acts.keys() : 
                print '\t'+item
            task = raw_input('Choice: ')
            print task.upper()+' chosen'
    DB.close()
    return task

def chooseTable():
    ans = raw_input('(F for planned tasks; P for things done in past):  ')
    if ans in ('F','P'):
        if ans == 'F': table = 'planned'
        else: table = 'completed'
    else:
        print 'Valid inputs are only F or P. Please check your inputs.'
        table = None
    return table

def cleanQuery(qresult):
    """ Input: c.fetchall of query result. 
        Output: cleaned up list of string tuples """
    ltable = [list(aTuple) for aTuple in qresult] 
    ttable = [tuple([str(item) for item in row]) for row in ltable]
    return ttable
    
def showAllEvents():
    """Show the current tables"""
    DB = connect()
    c = DB.cursor()
    # choose table
    print 'Please specify events to show.'
    table = chooseTable()
    if table:
        # perform query
        c.execute('SELECT * FROM {tn};'.format(tn=table))
        #create a cleaned-up list of tuples
        ttable = cleanQuery(c.fetchall())
        print 'fetched table : ',table,' :'
        print '(Date,\t\t startTime,\t\t endTime,\t Task) :'
        for row in ttable:
            print row
    DB.close()

def readInDate() :
    #create a datetime.date object, which you send a today() message to
    d = dt.date.today() 
    dt = dt.timedelta(days=int(raw_input('Please enter the number of days from today(eg 0, 1, 2, etc) : ')))
    d = d + dt 
    return d

def readInTime():    
    f = '%H%M'
    while True:
        t = raw_input('\tPlease enter the start time (format 0000): ')
        try:
            t = dt.datetime.strptime(t,f).time()
            break
        except ValueError:
            print 'Please reenter time in the specified format:'
    return t

def readInDurn():
    """Returns timedelta object""" 
    durn = raw_input('Please enter the duration of the task (in min) : ')
    durn = int(60*float(durn))
    durn = dt.timedelta(seconds = durn) 
    return durn

def addEvent(table, day, startTime, endTime, task):
    DB = connect()
    c = DB.cursor()    
    # may want to enclose the following in another try : except Exception , e: print 'ERROR:',e[0]
    try:
        c.execute('INSERT INTO {tn} VALUES (?,?,?,?);'.\
            format(tn = table), (day, startTime, endTime, task,))
    except (sqlite3.IntegrityError, sqlite3.OperationalError) as err:
        print err
        # print err.args
        print '...Error! Nothing will be entered...'
        DB.rollback()
    else:
        DB.commit()
    DB.close()

def readInEvent():
    # user input, let user input query in the form of string
    print 'Please specify past or future event to enter.'
    tn = chooseTable()
    if tn:
        task = readInActivity() 
        d = readInDate() #returns datetime date object
        t0 = readInTime() #returns datetime time object    
        dt = readInDurn() #returns datetime timedelta object
        # combine times, dates to give datetime objects; then add timedelta to datetime instance
        d0 = dt.datetime.combine(d,t0)
        d1 = d0+dt
        # convert all dates & times to strings before adding them to SQL table
        f = '%Y-%m-%d %H:%M'
        addEvent(tn, d.strftime('%Y-%m-%d'), d0.strftime(f), d1.strftime(f),task)

def showActivity():
# this method takes in user defined task and then queries database for just this task. 
# for both tasks
# also performs additions, comparison btw actual and planned
    DB = connect()
    c = DB.cursor()    
    # select table
    print 'Please specify whether past or future of specified actvity to show.'
    table = chooseTable()
    if table : 
        # select activity
        stask = raw_input('Please specify task to show: ')
        # perform query
        c.execute('SELECT * FROM {tn} WHERE task = (?);'.format(tn=table),(stask,))
        # clean up & display query result
        ttable = cleanQuery(c.fetchall())
        print 'Fetched table : ',table,' :'
        print '(Date,\t\t startTime,\t\t endTime,\t Task) :'
        for row in ttable:
                print row
        print '\n'
        # perform summary statistics
    DB.close()
    
def transDB(table):
    # remove date prefaces to times
    DB = connect()
    c = DB.cursor()
    c.execute('SELECT * FROM {tn};'.format(tn=table))
    for row in c.fetchall():
        st = re.sub(r'\d{4}-\d{2}-\d{2} ','',row[1])
        et = re.sub(r'\d{4}-\d{2}-\d{2} ','',row[2])
        c.execute('''UPDATE {tn} SET startTime = ?, endTime =? 
                            WHERE day = ? AND startTime = ? AND endTime = ?;
                            '''.format(tn=table),(st,et,row[0],row[1],row[2]))
    DB.commit()
    DB.close()
