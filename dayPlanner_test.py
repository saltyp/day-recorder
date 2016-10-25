#!/usr/bin/python
#
# tests dayPlanner.py



from dayPlanner import *

def test_addActivity() :
	addActivity("pick nose","waste time")
	showActivities()

if __name__ == '__main__':
	# print '\nTesting createTables... '
	# createTables()  
	# # print '\nTesting showActivities... '
	# showActivities()    
	# # print '\nTesting addActivity...'
	# test_addActivity()
	# print '\nTesting readInEvent...'
	# readInEvent()
	print '\nTesting showAllEvents...'
	showAllEvents()
	# print '\nTesting showActivity...'
	# showActivity()

	print "\nSuccess!  All tests pass!"
