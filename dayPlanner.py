#!/usr/bin/env python
# 
# dayPlanner.py -- implementing functions to track planned and actualized activities
#

import sqlite3, datetime

def connect():
    """Connect to the sqlite3 database.  Returns a database connection."""
    return sqlite3.connect("dayPlanner.db")

def deleteAllTables():
    """Remove all entries from tables in the database."""
    DB = connect()
    c = DB.cursor()
    c.execute("DELETE FROM activities")
    c.execute("DELETE FROM planned")
    c.execute("DELETE FROM actual")
    DB.commit() #provides concurrency 
    DB.close()

def deletePlanned():
    """Remove all the planned work from the database."""
    DB = connect()
    c = DB.cursor()
    c.execute("DELETE FROM planned")
    DB.commit() #provides concurrency 
    DB.close()

# create a list of dicts of the activities, return this and print this to screen
def showActivities():
    """Show the current tables"""
    DB = connect()
    c = DB.cursor()
    
    #  another way to print out
    #  OBS : how you need to have cursor fetch the items from db before having anything to work on
    c.execute("SELECT * FROM activities")
    # create a list of tuples now, using list comprehension where fetchall returns the table as a list (of tuples)
    activities = [(str(row[0]), str(row[1])) for row in c.fetchall()]
    print '(TABLE,\t ACTIVITIES) :'
    for item in activities : 
        print item
    DB.close()
    return activities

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
    # newAct[1] = raw_input('Please input associated activity category : ')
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

def readInDate() :
    #create a datetime.date object, which you send a today() message to
    d = datetime.date.today() 
    dt = datetime.timedelta(days=int(raw_input('Please enter the number of days from today(eg 0, 1, 2, etc) : ')))
    d = d + dt 
    return d

def readInTime():    
    f = '%H%M'
    while True:
        t = raw_input('\tPlease enter the start time (format 0000): ')
        try:
            t = datetime.datetime.strptime(t,f).time()
            break
        except ValueError:
            print 'Please reenter time in the specified format:'
    return t

def readInDurn():
    """Returns timedelta object""" 
    durn = raw_input('Please enter the duration of the task (in min) : ')
    durn = int(60*float(durn))
    durn = datetime.timedelta(seconds = durn) 
    return durn

def addPlanned(day, startTime, endTime, task):
    DB = connect()
    c = DB.cursor()
    # may want to enclose the following in another try : except Exception , e: print 'ERROR:',e[0]
    try:
        c.execute('INSERT INTO planned VALUES (?,?,?,?);', (day, startTime, endTime, task,))        
    except sqlite3.IntegrityError:
        DB.rollback()        
        print "SQL Integrity Error. Entry rolled back. Check input."
    else:
        DB.commit()
    DB.close()

def readInPlanned():
    # for user input, let user input query in the form of string
    # use re to read in date and then put in format of sql database python datetime object
    #take in system arguements and use them
    
    task = readInActivity() 
    d = readInDate() #returns datetime date object
    t0 = readInTime() #returns datetime time object    
    dt = readInDurn() #returns datetime timedelta object
    # combine times, dates to give datetime objects; then add timedelta to datetime instance
    d0 = datetime.datetime.combine(d,t0)
    d1 = d0+dt
    # convert all dates & times to strings before adding them to SQL table
    f = '%Y-%m-%d %H:%M'
    addPlanned(d.strftime('%Y-%m-%d'), d0.strftime(f), d1.strftime(f),task)

# def showAllPlanned:
    # shows a full dump of planned activities

# def returnPlanned(act):
    # return a list of planned activities for a given activity
    # sql returns a list of dates as strings, which need to be converted to datetime types, before sorting 

# def readInActual:

# def showAllActual: 

# def showActual: 