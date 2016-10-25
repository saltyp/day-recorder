-- creates a database where I can specify what I plan on doing
-- as well as what the actual things I did was

DELETE FROM activities;
DELETE FROM planned;
DELETE FROM actual;

-- CREATE TABLE users (uID serial PRIMARY KEY, uName text); 

CREATE TABLE activities (activity TEXT, category TEXT, PRIMARY KEY (activity, category)); 						
CREATE TABLE planned (day TEXT, startTime TEXT, endTime TEXT, task REFERENCES activities(activity));
CREATE TABLE completed (day TEXT, startTime TEXT, endTime TEXT, task REFERENCES activities(activity));
-- include primary key
-- include constraint that can't have 2 overlapping tasks


-- tests
INSERT INTO activities (activity, category) VALUES ('ved','Hus'),('CS','Education');
INSERT INTO planned (day, startTime,endTime, task) VALUES ('2015-11-19',' 12:30','13:30','ved');
-- calculate planned time spent on activity

-- calculate in seconds time planned for one activity
SELECT strftime('%s',endTIME) - strftime('%s',startTime) FROM planned;

-- -strftime('%s',SELECT startTime FROM planned);

-- - strftime('%s','2004-01-01 02:34:56');




