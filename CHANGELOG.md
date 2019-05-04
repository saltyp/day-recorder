changelog for dayplanner

*ORDERED TASKS TO DO*



*CHANGES NEEDED*
Q: best implementation in using SA session ? Can I keep the session open for longer ? How about refreshing to see the recenty updated database?


****************************************************************************************************
*DONE* 
20190504: Problem with sqlite3 that pragma FK on was only "active" for 1 commit, and then reverting to off. 
            +soln : adding event listener to connection (see https://stackoverflow.com/questions/2614984/sqlite-sqlalchemy-how-to-enforce-foreign-keys)


20190501: refactor code so that dr_ui is implemented with classes
    - rationale : since there s alot of rat-mazing, easier if have instance variables that get modified. allows code reuse.
    - each task is a self contained Task, perhaps instantiated with functions from outside (eg parsedate, parsetime, etc)
    - task implementation is under run() method (like in Java)



 20190429:
 - sqlite3 does not support Time format. Problem is that Alembic implements Time as CREATE ... TIME() statement
     Possible solutions: (Pro/Con)
         - use another dbms like mysql which does support this
         - use datetime instead of time stamp
         - change column type in SA to be String, which is then converted to time in python
         - same as above, but use SA s TypeDecorator
         - "", but use override compiler (DONE, but didn't solve loading data from sqlite)
         - -> change timestamps so that they are HH:MM:SS format



20190412:
- migrated over data from old db to a new db "day_record.db". (seems you can't use Alembic to do this on an already)
    + created ORM declarative schema (
    + since different unique constraints, and some failed with old db, due to some 2x100 events with duplicate start or end times, 
    I deleted these (can see .sql for attempts to adust records - delete_uniq_fails.sql)
    + copied over records from dayRecord.db to day_record.db using :
            sqlite> attach database 'dayRecord.db' as origdb;
            sqlite> INSERT INTO act_recs (day, startt, endt, a_done) SELECT day, startTime,endTime, what FROM origdb.dayrecord;
20170724:
- new tables added. Now we have :
ie tackskiva garderob (table: completed == dayrecord) | garderobhack (table: task == activities) | mobelsnickeri (table:activity == projects) | DIY (table: supercategory)  
- check that the copied-over tables can actually be dropped : find all (item, item) that don't match the other table. 



