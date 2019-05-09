
COMPLETED TODOs : 


TODOs: (see below for details)
    DONE decide on schema of tables
        dayrecord(day, starttime, endtime, what) | activity_cat(what, activity_kind) | supercat(activity_kind, activity_type)
    DONE fill in tables that don't require user input - eg projects
    DONE framework for implementing below features
    *IP-TBC* scikit-learn to condense 'what's by detecting commmon words in each 'what'


FEATURES MUST HAVE:
    dayAnalyzer:
        Starting point is table dayrecord which is given. Here user fills in what the day was.
        Categorization of what kind of task the 'what' performed was is done by prompt.
        All querying / writing to DB is done by sqlite3-python module, as deemed that with large amount of records, more efficient to do that , instead of dumping entire database to panda table which is then worked on.
        However, queries can if possible be transferred to pandas table if possible. 










================================================================================================================================
DETAILS:

1. SCHEMA DEFINITION

dayRecord schema : 
CREATE TABLE planned (day TEXT, startTime TEXT, endTime TEXT, task REFERENCES activities(activity));
CREATE TABLE dayrecord (day TEXT, startTime TIME, endTime TIME, what TEXT);
CREATE UNIQUE INDEX no_multitask on dayrecord(day,startTime,endTime);
CREATE TABLE tasks (what TEXT PRIMARY KEY, project TEXT, FOREIGN KEY(project) REFERENCES activities(project));
CREATE TABLE activities (project TEXT PRIMARY KEY, activity TEXT);
[ to avoid too many foreign key errors:
CREATE TABLE activities (project TEXT PRIMARY KEY, activity TEXT, FOREIGN KEY(activity) REFERENCES supercat(activity) );
CREATE TABLE supercat (activity TEXT PRIMARY KEY, category TEXT); ]

[ the following was incorrect definition of primary key:
CREATE TABLE planned (day TEXT, startTime TEXT, endTime TEXT, task REFERENCES activities(activity));
CREATE TABLE dayrecord (day TEXT, startTime TIME, endTime TIME, what TEXT);
CREATE UNIQUE INDEX no_multitask on dayrecord(day,startTime,endTime);
CREATE TABLE tasks (what TEXT REFERENCES dayrecord(what), project TEXT, PRIMARY KEY (project, what));
CREATE TABLE activities (project TEXT REFERENCES tasks(project), activity TEXT, PRIMARY KEY (project, activity));
CREATE TABLE supercat (activity TEXT REFERENCES activities(activity), category TEXT, PRIMARY KEY (activity, category));
]

- eg :
ie tackskiva garderob (table: dayrecord/completed) | garderobhack (table: tasks) | mobelsnickeri (table:activities) | DIY (table: supercategory)  

    what                project      activity           category
    ---------------------------------------------------------------
    Laga frukost        Matlagning   Family             Unavoidable 
    Ata lunch           Ata          Health             Life-requirement
    tackskiva garderob  garderobhack mobelsnickeri      Renovation
   *Skjutsa N till CHH  N hockey     Barn aktiviteter   Barn
    N Djurgarden        Ute med N    ST med N           Barn
    


2. 
    category: Health, Family 
    activity: Health: Special Time
    task:             Yoga, Running, Skiing, Langdakning,  
    what:

3. what about many-to-many

eg 
code decorators, day, hrs , a_id (2NF)
code decorators (activity), learn python (project)
code decorators, projectA (project)
code classes, projectA
projectA (project), CS projects (project type)
learn python, learn CS (project, project type)
learn CS, study (project type, project classification)
stada badrum (activity) -> stada huset (project) -> husmor (project type) -> husmor (project classification)

when filling-in :
input : day, startt, endt, a_done (can query), comments, 
prompt (input) : which project does input relate to ? printout previous 
check : FK constraint that each project should relate to the activity table

