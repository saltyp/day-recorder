'''
Testing strategy in this file:
- Check that CRUD (create, read, update, delete) operations work as expected from the model
- Check that errors are handled properly
    - user entry errors
    - db errors (eg FK constraint violations)
'''

import unittest
from unittest.mock import patch, Mock, call
import logging
import datetime as dt
from dateutil.parser import parse

import sys
import os
current = os.path.dirname(os.path.realpath(__file__))
sys.path.append('..')  # unittests/
sys.path.append('...') # dayrecorder/

import model as m
import schema as s
from controllers import MainController, TerminalControllerRecord, TerminalView
# for testing
from sqlalchemy import MetaData


class TestDayRecord(unittest.TestCase):
    # run once at beginning , ie prior to all tests
    @classmethod
    def setUpClass(cls):
        # TODO : testdal = s.DataAccessLayer() , substitute for s.dal
        db_url = 'sqlite:///tests/unittests/tests.db'  # 'sqlite:///:memory:'  # use an in-memory SQLite database during the tests
        cls.dal = s.DataAccessLayer(db_url)
        cls.dal.connect()
        # comment out if you don't want destroy all tables before repopulating  : doing this before, not after so can inspect via sqlite shell
        s.Base.metadata.drop_all(cls.dal.engine)
        cls.dal.connect()
        cls.dal.create_session()
        cls.dal.session.close()

    @classmethod
    def prep_db(cls, session):
        """populate db
            Will produce:
            - Hushallsskotsel
                |---- Husmor
                        |---- Stada och Tvatt : [ Laundry ]   # (shown here as a list to avoid too many rows)
                                |---- Laundry
            - Motion
                |---- Workout
                        |---- Strength : ['Glute workout BWS wk1','Glutes','Upper body']
                        |---- Core : ['Diggins Core']
                        |---- Alignment : ['Glute activation','Stretching']
                |---- Ski
        """
        cls.dal.session.add(s.Category('Hushallsskotsel'))
        cls.dal.session.add(s.Category('Motion'))
        cls.dal.session.commit()
        cls.dal.session.add(s.Categorization(proj_type='Husmor', category='Hushallsskotsel'))
        cls.dal.session.add(s.Categorization(proj_type='Workout', category='Motion'))
        cls.dal.session.add(s.Categorization(proj_type='Ski', category='Motion'))
        cls.dal.session.commit()
        cls.dal.session.add(s.Project(project='Stada och Tvatta', proj_type = 'Husmor'))
        cls.dal.session.add(s.Project(project='Strength', proj_type = 'Workout'))
        cls.dal.session.add(s.Project(project='Core', proj_type = 'Workout'))
        cls.dal.session.add(s.Project(project='Alignment', proj_type = 'Workout'))
        cls.dal.session.commit()

        d = dt.datetime.now().date()
        A1 = s.ActvtyRec(day=d, startt=parse('10:00').time(), endt=parse('10:01').time(), a_done='Laundry')
        A2 = s.ActvtyRec(day=d, startt=parse('10:01').time(), endt=parse('10:02').time(), a_done='Glute workout BWS wk1', comments='not sweaty')
        A3 = s.ActvtyRec(day=d, startt=parse('10:05').time(), endt=parse('10:10').time(), a_done='Glutes', comments='not sweaty')
        A4 = s.ActvtyRec(day=d, startt=parse('10:15').time(), endt=parse('10:20').time(), a_done='Upper body')
        A5 = s.ActvtyRec(day=d, startt=parse('10:25').time(), endt=parse('10:30').time(), a_done='Diggins core')
        A6 = s.ActvtyRec(day=d, startt=parse('10:35').time(), endt=parse('10:40').time(), a_done='Glute activation')
        A7 = s.ActvtyRec(day=d, startt=parse('10:45').time(), endt=parse('10:45').time(), a_done='Stretching')
        A8 = s.ActvtyRec(day=d, startt=parse('11:01').time(), endt=parse('11:02').time(), a_done='Glute workout BWS wk1', comments='not sweaty at all')
        A9 = s.ActvtyRec(day=d, startt=parse('11:05').time(), endt=parse('11:07').time(), a_done='Ate something gluey', comments='just to test the query partial string method')
        cls.dal.session.add_all([A1, A2, A3, A4, A5, A6, A7, A8, A9])
        cls.dal.session.commit()

        punchin1 = s.ProjectPunchin(a_id=A1.a_id, project='Stada och Tvatta')
        punchin2 = s.ProjectPunchin(a_id=A2.a_id, project='Strength')
        punchin3 = s.ProjectPunchin(a_id=A3.a_id, project='Strength')
        punchin4 = s.ProjectPunchin(a_id=A4.a_id, project='Strength')
        punchin5 = s.ProjectPunchin(a_id=A5.a_id, project='Core')
        punchin6 = s.ProjectPunchin(a_id=A6.a_id, project='Alignment')
        punchin7 = s.ProjectPunchin(a_id=A7.a_id, project='Alignment')

        cls.dal.session.add_all([punchin1, punchin2, punchin3, punchin4, punchin5, punchin6, punchin7])
        cls.dal.session.commit()

    # comment out if you don't want to destroy all tables after tests run:
    @classmethod
    def tearDownClass(cls):
        s.Base.metadata.drop_all(cls.dal.engine)

    @classmethod
    def truncate_db(cls, engine):
        # delete all table data (but keep tables)
        meta = MetaData()
        meta.reflect(bind=cls.dal.engine)
        con = cls.dal.engine.connect()
        trans = con.begin()
        # con.execute('SET FOREIGN_KEY_CHECKS = 0;')
        for table in reversed(meta.sorted_tables):
            con.execute(table.delete())
        # con.execute('SET FOREIGN_KEY_CHECKS = 1;')
        trans.commit()

        # run before each unit test

    # run before each unit test
    def setUp(self):
        self.dal.create_session()
        self.prep_db(self.dal.session)  # load some data : comment out if you re (not using memory && not tearing down Clas)
        logging.debug("setUp (incl prep_db) completed...")

    # run after each unit test
    def tearDown(self):
        # truncate tables
        self.truncate_db(self.dal.engine)
        self.dal.session.rollback()
        self.dal.session.close()
        logging.debug("tearDown completed...")

    def test_0_starting_db(self):
        self.assertEqual(self.dal.session.query(s.Category).filter(s.Category.category == 'Hushallsskotsel').count(), 1)

    def test_1_record_activity(self):
        ''' tests that a record can be added to the db '''
        d = dt.datetime.now().date()
        st = parse('10:03').time()
        et = parse('10:04').time()
        acty = 'email'
        A1 = s.ActvtyRec(day=d, startt=st, endt=et, a_done=acty)
        st = et
        et = parse('10:05').time()
        acty = 'email hatha'
        A2 = s.ActvtyRec(day=d, startt=st, endt=et, a_done=acty, comments='testing')
        self.dal.session.add_all([A1, A2])
        self.dal.session.commit()

        # check results retreivable from db
        results = self.dal.session.query(s.ActvtyRec)
        print([str(_.startt) for _ in results])
        keyedin_ = 'email'
        results = self.dal.session.query(s.ActvtyRec).filter(s.ActvtyRec.a_done.like('%' + keyedin_ + '%'))
        self.assertEqual([str(_.a_done) for _ in results], ['email', 'email hatha'])
        self.assertEqual([str(_.comments) for _ in results.filter(s.ActvtyRec.a_done == 'email hatha')], ['testing'])

    def test_2_model_db_commiting(self):
        '''state can be which table you are looking to populate as well as in what part of the CRUD cycle you are in ()
        user can define/choose a category, which can lead to either:
           (this test) a previous category being chosen: no new record created in db, in which case user should confirm  & next state is DEFINE_PROJTYPE
           (this test) a new category being chosen, in which case the user should confirm, new record created in db, and next state is DEFINE_PROJTYPE
           #TODO: a wrong category being chosen (error message - eg if string is empty)
        OBS: note in below code, how State in Context/Model automatically gets updated
        '''
        # Starting db:
        chosen_category = 'Hushallsskotsel'  # user input which already exists (see above in prep_db)
        self.assertEqual(self.dal.session.query(s.Category).filter(s.Category.category == chosen_category).count(), 1)
        # user input:
        user_state = m.ChooseCategory(user_level = m.UserIs.CHOOSE_CATEGORY, prev_user_level = None, prev_choice_info = None)  # define/choose state (an enum) for the context
        context = m.Context(user_state, session = self.dal.session)  # create a context object with the state as an attribute
        response_1 = context.commit_selection({'category': chosen_category}, item_is_from_list=False)
        # tests:
        self.assertEqual(self.dal.session.query(s.Category).filter(s.Category.category == chosen_category).count(),1,
            msg="Context.choose should not throw an error from trying to record an existing given category into the db",
        )
        self.assertEqual(type(context._user_state),m.ChooseProjType,
            msg="Internal check that context's state has been updated.",
        )
        self.assertEqual(context._user_state._user_level,m.UserIs.CHOOSE_PROJTYPE,
            msg="Internal check that UserIs enum has been updated.",
        )
        # choose ProjType now via context
        chosen_projtype = 'Husmor_extra'
        response_2 = context.commit_selection({'proj_type':chosen_projtype}, item_is_from_list=False)
        self.assertEqual(self.dal.session.query(s.Categorization).filter(s.Categorization.proj_type == chosen_projtype).count(),1,
            msg="Context.choose should now record a new categorization record into the db",
        )
        self.assertEqual(type(context._user_state),m.ChooseProject,
            msg="Internal check that context's state has been updated.",
        )
        self.assertEqual(context._user_state._user_level,m.UserIs.CHOOSE_PROJ,
            msg="Internal check that UserIs enum has been updated.",
        )
        # choose Project now via context
        chosen_project = 'Borsta toalett'
        response_3 = context.commit_selection({'project':chosen_project}, item_is_from_list=False)
        self.assertEqual(self.dal.session.query(s.Project).filter(s.Project.project == chosen_project).count(),1,
            msg="Context.choose should now record a new project record into the db",
        )
        self.assertEqual(type(context._user_state),m.ChooseActivity,
            msg="Internal check that context's state has been updated.",
        )
        self.assertEqual(context._user_state._user_level,m.UserIs.CHOOSE_ACTY,
            msg="Internal check that UserIs enum has been updated.",
        )
        # choose Activity now via context
        chosen_activity: str = 'Rengor alla badrum'
        response_4 = context.commit_selection({'activity':chosen_activity, 'sdate': '2024-10-10', 'stime':'10:00', 'etime':'10:30', 'comments':''}, item_is_from_list=False)
        self.assertEqual(response_4['new_commit'], True, "Response should be that a new commit occured.")
        self.assertEqual(response_4['selection_noted'], True, "Response should be that a selection was made.")
        queried4 = self.dal.session.query(s.ActvtyRec).filter(s.ActvtyRec.a_done == chosen_activity)
        record4 = queried4.first()
        self.assertEqual(queried4.count(),1,
            msg="Context.choose should now record a new activity record into the db",
        )
        self.assertEqual(type(context._user_state),m.ConfirmPunchin,
            msg="Internal check that context's state has been updated.",
        )
        self.assertEqual(context._user_state._user_level,m.UserIs.CONFIRM_PUNCHIN,
            msg="Internal check that UserIs enum has been updated.",
        )

        response_5 = context.commit_selection({'a_id':record4.a_id, 'project': chosen_project}, item_is_from_list=False)
        self.assertEqual(response_5['new_commit'], True, "Response should be that a new commit occured.")
        self.assertEqual(response_5['selection_noted'], True, "Response should be that a selection was made.")
        queried5 = self.dal.session.query(s.ProjectPunchin).filter(s.ProjectPunchin.a_id == record4.a_id)
        self.assertEqual(queried5.count(),1,
            msg="Context.choose should now record a new punchin record into the db",
        )
        self.assertEqual(queried5.one().project,chosen_project,
            msg="Record should show correct a_id, project pairing",
        )

        self.assertEqual(type(context._user_state),m.CleanSlate,
            msg="Internal check that context's state has been updated.",
        )
        self.assertEqual(context._user_state._user_level,m.UserIs.DONE,
            msg="Internal check that UserIs enum has been updated.",
        )

    def test_3a_subtree_info(self):
        '''
        Given the above db state, the following should be true:
        category subtree_info() should show:
            Hushallsskotsel: Husmor
            Motion: Workout, Ski
        proj_types subtree_info(category = Motion) should show:
            Workout: Strength, Core, Alignment
            Ski: <None>
        projects subtree_info(proj_type = Workout) should show:
            Strength: Glutes, Upper body
            Core: Diggins core
            Alignment: Glute activation, Stretching
        '''
        user_state = m.ChooseCategory(user_level = m.UserIs.CHOOSE_CATEGORY, prev_user_level = None, prev_choice_info = None)  # define/choose state (an enum) for the context
        context = m.Context(user_state, session = self.dal.session)  # create a context object with the state as an attribute
        response_1 = context.subtree_info()
        self.assertEqual(response_1, {'Hushallsskotsel': ['Husmor'], 'Motion': ['Ski','Workout']})

        context.transition_to(m.ChooseProjType(context = context, user_level = m.UserIs.CHOOSE_PROJTYPE, prev_user_level = m.UserIs.CHOOSE_CATEGORY, prev_choice_info = {'category':'Motion'}))
        response_2 = context.subtree_info()
        self.assertEqual(response_2, {'Workout': ['Alignment','Core', 'Strength'], 'Ski': []})

        context.transition_to(m.ChooseProject(context = context, user_level = m.UserIs.CHOOSE_PROJ, prev_user_level = m.UserIs.CHOOSE_PROJTYPE, prev_choice_info = {'proj_type':'Workout'}))
        response_3 = context.subtree_info()
        self.assertEqual(response_3, {'Strength': ['Glute workout BWS wk1', 'Glutes', 'Upper body'], 'Core': ['Diggins core'], 'Alignment': ['Glute activation', 'Stretching']})

        context.transition_to(m.ChooseActivity(context = context, user_level = m.UserIs.CHOOSE_ACTY, prev_user_level = m.UserIs.CHOOSE_PROJ, prev_choice_info = {'project':'Strength'}, existing_choices=['Glute workout BWS wk1', 'Glutes', 'Upper body']))
        response_4 = context.subtree_info()
        self.assertEqual(response_4, {'Glute workout BWS wk1':[], 'Glutes':[], 'Upper body':[]}, msg= "Even with activity, extra_info should show at least one level, even if a second level doesnt exist.")

        context.transition_to(m.ConfirmPunchin(context = context, user_level = m.UserIs.CONFIRM_PUNCHIN, prev_user_level = m.UserIs.CHOOSE_ACTY, prev_choice_info = {'activity':'Glutes'}))
        response_5 = context.subtree_info()
        self.assertEqual(response_5, {}, msg= "With punchin, no subtree_info as simply confirmation.")

    def test_3b_correct_prompt(self):
        ''' Checks that correct info is passed to the prompt, including previously tested subtree_info
        Starts with ChooseProject, which switches automatically to ChooseActivity which should show choices for the project chosen
        eg Strength : ['Glute workout BWS wk1','Glutes','Upper body']
        '''
        user_state = m.ChooseProject(user_level = m.UserIs.CHOOSE_PROJ, prev_user_level = m.UserIs.CHOOSE_PROJTYPE, prev_choice_info = {'proj_type':'Workout'})
        context = m.Context(user_state, session = self.dal.session)  # create a context object with the state as an attribute
        prompts = context.prompt_to_choose()
        for p in prompts:
            if p['field_name'] == 'activity':
                self.assertEqual(p['choices'], ['Alignment','Core','Strength'],msg="Prompt should have choices for the proj_type chosen.")
        # move forward to ChooseActivity:
        _ = context.commit_selection({'project':'Strength'}, item_is_from_list=True)
        self.assertEqual(type(context._user_state),m.ChooseActivity,
            msg="Internal check that context's state has been updated.",
        )
        self.assertEqual(context._user_state._user_level,m.UserIs.CHOOSE_ACTY,
            msg="Internal check that UserIs enum has been updated.",
        )
        prompts = context.prompt_to_choose()
        # find the prompt for activity
        for p in prompts:
            if p['field_name'] == 'activity':
                self.assertEqual(p['choices'], ['Glute workout BWS wk1','Glutes','Upper body'],msg="Prompt should show choices for the project chosen.")

    @unittest.skip("Not implemented yet")
    def test_3c_item_from_list(self)->None:
        '''
        what happens if item_is_from_list is relaye as false, but it is in fact true ? Will it be handled correctly ?
        '''
        pass

    def test_4_validate(self):
        ''' tests that the parsing and validation of user input works as expected
        tests that:
        A. user input is validated (by the context):
        - user input returning blank string is caught
        - user input for a date and not returning a date object is caught
        - user input for a time and not returning a time object is caught
        '''
        user_state = m.ChooseCategory(user_level = m.UserIs.CHOOSE_CATEGORY, prev_user_level = None, prev_choice_info = None)  # define/choose state (an enum) for the context
        context = m.Context(user_state, session = self.dal.session)  # create a context object with the state as an attribute
        user_input = 'Hushallsskotsel'  # user input which already exists (see above in prep_db)
        self.assertTrue(context.are_choices_valid({'item_name':user_input}))
        user_input = ''
        self.assertFalse(context.are_choices_valid({'item_name':user_input}))

        context.transition_to(m.ChooseActivity(user_level=m.UserIs.CHOOSE_ACTY))
        user_input: dict[str,str] = {'item_name':'Core workout', 'start_date':'2024-10-09', 'start_time':'14:00', 'end_time':'14:30'}
        self.assertTrue(context.are_choices_valid(user_input), msg = 'Standard format for date and time should be valid format.')
        user_input: dict[str,str] = {'item_name':'Core workout', 'start_date':'20241009', 'start_time':'14:00', 'end_time':'14:30'}
        self.assertTrue(context.are_choices_valid(user_input), msg = 'Abbreviated format for date should also be valid')

        user_input: dict[str,str] = {'item_name':'Core workout', 'start_date':'20241009', 'start_time':'1400', 'end_time':'1430'}
        self.assertTrue(context.are_choices_valid(user_input), msg = 'Abbreviated format for time without the colons should work')
        user_input: dict[str,str] = {'item_name':'Core workout', 'start_date':'', 'start_time':'14:00', 'end_time':'14:30'}
        self.assertTrue(context.are_choices_valid(user_input), msg = 'Empty string for start date should be accepted in order to default to todays date in Parser.')
        # OBS : these formats work
        # ? Should the formats be consistent : eg same format for t1 entered as for t2 ?
        user_input: dict[str,str] = {'item_name':'Core workout', 'start_date':'', 'start_time':'14', 'end_time':'14:3'}
        self.assertTrue(context.are_choices_valid(user_input), msg = 'These formats actually work.')
        # .....
        user_input: dict[str,str] = {'item_name':'Core workout', 'start_date':'202410', 'start_time':'14:00', 'end_time':'14:30'}
        self.assertFalse(context.are_choices_valid(user_input))
        user_input: dict[str,str] = {'item_name':'Core workout', 'start_date':'', 'start_time':'14', 'end_time':'15000'}
        self.assertFalse(context.are_choices_valid(user_input), msg = 'Two valid=False should not give a valid=True.')

    def test_5_substring_matches(self):
        '''tests that substring query function of State classes work
        '''
        user_state = m.ChooseActivity(user_level = m.UserIs.CHOOSE_ACTY, prev_user_level = m.UserIs.CHOOSE_PROJ, prev_choice_info = {'project':'Strength'}, existing_choices=['Glute workout BWS wk1', 'Glutes', 'Upper body'])
        context = m.Context(user_state, session = self.dal.session)  # create a context object with the state as an attribute
        qry_string = 'Glu'
        match_results = user_state.query_partial_string(qry_string)
        self.assertEqual(
            len(match_results),
            4,
            msg="Query partial string does a left [outer] join and as a result does not drop a_done with no punch_in",
        )
        self.assertEqual(
            [("Glute workout BWS wk1","Strength", 2), ('Ate something gluey', None, 1), ("Glute activation","Alignment", 1), ("Glutes","Strength", 1)],
            match_results,
            msg="Query partial string now gives back the correct list of matches and their respective 'popularity'"
        )

    @unittest.skip("Not implemented yet")
    def test_5_exc_catching(self):
        ''' tests that exceptions are correctly caught and displayed '''
        raise NotImplementedError

    @unittest.skip("Not implemented yet")
    def test_6_collapse_acts(self):
        def test_query():
            return self.dal.session.query(s.ActvtyRec).filter(s.ActvtyRec.a_done == updated_actvty_name)

        updated_actvty_name = 'Emailing'
        act_list = ['email', 'email hatha']
        self.assertEqual(test_query().count(), 0)
        bl.collapse_acts(self.dal.session, act_list, updated_actvty_name) # , count_thresh=1)

        results = test_query()
        self.assertEqual(results.count(), 2)
        self.assertEqual(results.filter(s.ActvtyRec.comments == 'testing email hatha').count(), 1)



if __name__ == '__main__':
    logging.basicConfig(format='[%(filename)s:%(lineno)d] %(message)s', level = logging.DEBUG)
    logging.captureWarnings(True)  # for deprecation warnings
    logging.info('Starting unittests.....')


    unittest.main(verbosity=1)  # run all the tests defined in child of unittest.TestCase
