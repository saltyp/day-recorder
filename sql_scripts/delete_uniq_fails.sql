-- WORKS : 


-- SELECT *
--     FROM dayrecord t1, dayrecord t2 
--     WHERE t1.day = t2.day AND t1.startTime = t2.startTime AND t1.what <> t2.what 
--     -- get rid of duplicates:
--     AND t1.endTime < t2.endTime 
--     ORDER BY t1.day DESC;

-- equivalently : 
-- SELECT * 
--     FROM dayrecord t1 
--     WHERE EXISTS (SELECT * 
--                 FROM dayrecord t2
--                 -- same day, starttime, but different endTimes and different tasks
--                 WHERE t1.day = t2.day AND t1.startTime = t2.startTime AND t1.what <> t2.what AND t1.endTime < t2.endTime);

-- DELETE FROM dayrecord WHERE EXISTS (SELECT * FROM dayrecord t2
--                 -- same day, starttime, but different endTimes and different tasks
--      WHERE dayrecord.day = t2.day AND dayrecord.startTime = t2.startTime AND dayrecord.what <> t2.what AND dayrecord.endTime < t2.endTime);

DELETE FROM dayrecord WHERE EXISTS (SELECT * FROM dayrecord t2
                -- same day, starttime, but different endTimes and different tasks
     WHERE dayrecord.day = t2.day AND dayrecord.startTime > t2.startTime AND dayrecord.what <> t2.what AND dayrecord.endTime = t2.endTime);



-- SELECT t1.endTime
--         FROM dayrecord as t1, dayrecord 
--         WHERE t1.day = dayrecord.day AND t1.startTime = dayrecord.startTime AND t1.what <> dayrecord.what 
--         -- get rid of duplicates:
--         AND t1.endTime < dayrecord.endTime 
--         ORDER BY t1.day DESC;


--  **************************************************************************************************
-- SELECT count(t1.endTime) 
--         FROM dayrecord t1 
--         WHERE EXISTS (SELECT * 
--                 FROM dayrecord t2
--                 -- same day, starttime, but different endTimes and different tasks
--                 WHERE t1.day = t2.day AND t1.startTime = t2.startTime AND t1.what <> t2.what AND t1.endTime < t2.endTime);

-- UPDATE dayrecord
--     SET startTime = 
--     (SELECT t1.endTime 
--         FROM dayrecord t1 
--         WHERE EXISTS (SELECT * 
--                 FROM dayrecord
--                 -- same day, starttime, but different endTimes and different tasks
--                 WHERE t1.day = dayrecord.day AND t1.startTime = dayrecord.startTime AND t1.what <> dayrecord.what AND t1.endTime < dayrecord.endTime));

-- DELETE
--         FROM dayrecord t1 
--         WHERE EXISTS (SELECT * 
--                 FROM dayrecord
--                 -- same day, starttime, but different endTimes and different tasks
--                 WHERE t1.day = dayrecord.day AND t1.startTime = dayrecord.startTime AND t1.what <> dayrecord.what AND t1.endTime < dayrecord.endTime));


-- **************************************************************************************************
--  DOESNT WORK

-- UPDATE dayrecord
--     SET dayrecord.startTime = 
--         (SELECT t1.endTime
--         FROM dayrecord as t1, dayrecord 
--         WHERE t1.day = dayrecord.day AND t1.startTime = dayrecord.startTime AND t1.what <> dayrecord.what AND t1.endTime < dayrecord.endTime)
--     WHERE  EXISTS (SELECT t1.endTime
--         FROM dayrecord as t1, dayrecord 
--         WHERE t1.day = dayrecord.day AND t1.startTime = dayrecord.startTime AND t1.what <> dayrecord.what AND t1.endTime < dayrecord.endTime);

-- UPDATE dayrecord
--     SET dayrecord.startTime = 
--         (SELECT t1.endTime
--         FROM dayrecord as t1, dayrecord 
--         WHERE t1.day = dayrecord.day AND t1.startTime = dayrecord.startTime AND t1.what <> dayrecord.what AND t1.endTime < dayrecord.endTime)
--     WHERE  EXISTS (SELECT t1.endTime
--         FROM dayrecord as t1, dayrecord 
--         WHERE t1.day = dayrecord.day AND t1.startTime = dayrecord.startTime AND t1.what <> dayrecord.what AND t1.endTime < dayrecord.endTime);

-- UPDATE dayrecord
--     SET dayrecord.startTime = 
--         (SELECT t1.endTime
--         FROM dayrecord as t1, dayrecord 
--         WHERE t1.day = dayrecord.day AND t1.startTime = dayrecord.startTime AND t1.what <> dayrecord.what AND t1.endTime < dayrecord.endTime)
--     WHERE  t1.day = dayrecord.day AND t1.startTime = dayrecord.startTime AND t1.what <> dayrecord.what AND t1.endTime < dayrecord.endTime;




-- UPDATE dayrecord as t2
--     SET t2.startTime = (SELECT t1.endTime
--         FROM dayrecord t1, t2 
--         WHERE t1.day = t2.day AND t1.startTime = t2.startTime AND t1.what <> t2.what 
--         -- get rid of duplicates:
--         AND t1.endTime < t2.endTime 
--         ORDER BY t1.day DESC);

-- UPDATE t
-- SET c = (SELECT c
--          FROM t AS parent
--          WHERE parent.a = t.b)
-- WHERE c = 0;




-- SELECT * FROM dayrecord 
--     WHERE (day, startTime) IN 
--         (SELECT (t1.day, t1.startTime) FROM dayrecord AS t1 WHERE t1.day='2019-04-03' AND t1.startTime='12:00');

-- UPDATE t2 
--     SET t2.startTime = t1.endTime 
--     FROM
--         (SELECT *
--         FROM dayrecord t1, dayrecord t2 
--         WHERE t1.day = t2.day AND t1.startTime = t2.startTime AND t1.what <> t2.what 
--         -- get rid of duplicates:
--         AND t1.endTime < t2.endTime 
--         ORDER BY t1.day DESC);



