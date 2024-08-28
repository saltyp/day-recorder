changelog for dayplanner

*ORDERED TASKS TO DO*



*CHANGES NEEDED*
- error catching for entering data
- ability to go back when entering
- ability to collapse entries when entering data 


Q: best implementation in using SA session ? Can I keep the session open for longer ? How about refreshing to see the recenty updated database?




****************************************************************************************************
*DONE* 
20190509:
    Problem with exception handling - eg FK constraint. Wnat to be able to keep failing until you get to table that doesn't have a FK fail, 
    at which point you fill it and then fill all the other records that are daisy chained. 
    Soln: implement stack structure to deal with FK errors : recursive : 
        def start():
            record0 = prompt for newrecord
            stack.append(record0)
            add_records()
        def handleFK(): #implement as class : FKhandler(); fkh.handle()
            record_highertable = record for missing FK error
            stack.append(record_highertable)
            add_records()
        def add_records():
            while stack not empty:
                record_to_commit = stack.pop()
                try:
                    commit(record_to_commit)
                except Exception:
                    rollback
                    stack.append(record_to_commit)
                    handleFK(record_to_commit) (which tries adding_record_for_higherup_table()

20190507: DONE change schema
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



*NEVER MIND*
UI : 
    1. enter day, start, end, then...
    2. *either* enter (project or) activity.
     - either way, choose existing or create new one (project/activity)
    3. give choice of supplying missing relationship ((activity done /) project done)
    - either way, choose existing or create new one (activity / project)
    4. try populating the *3* tables : act_rec, project_steps, projects
    - sort out IE error if thrown (eg FK error on project_steps)
