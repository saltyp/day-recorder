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
#for testing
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
        # populate db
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
        cls.dal.session.add_all([A1, A2, A3, A4, A5, A6, A7])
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
        self.assertEqual(context._user_state._user_level,m.UserIs.START,
            msg="Internal check that UserIs enum has been updated.",
        )

    def test_3_subtree_info(self):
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

    @unittest.skip("Not implemented yet")
    def test_6_exc_catching(self):
        ''' tests that exceptions are correctly caught and displayed '''
        raise NotImplementedError

    def test_5a_controller_main_exits(self) :
        ''' tests that the controller can handle user input to exit '''
        # Checks that user is prompted to choose a task, and if they enter empty string then the program exits
        with patch('controllers.TerminalView') as MockTerminalView:
            mock_view = MockTerminalView.return_value  # since TerminalView is a class, we need to mock its instance. Here we declare the instance
            mock_view.select_choice.side_effect = ['']  # Simulate choosing "Record activity"
            mock_view.show.return_value = None
            controller = MainController(db_url='sqlite:///:memory:')
            controller.run()
            self.assertEqual(mock_view.select_choice.call_count, 1)

    def test_5b_controller_other_controllers_called(self) :
        with patch('controllers.TerminalView') as MockTerminalView:
            mock_view = MockTerminalView.return_value  # since TerminalView is a class, we need to mock its instance. Here we declare the instance ot be the return_value, which by default is a MagicMock
            mock_view.select_choice.side_effect = ['1','','']  # Simulate choosing "Record activity", empty entry while in "Record Activity",etc.
            mock_view.show.return_value = None
            with patch('controllers.TerminalControllerRecord') as MockTerminalControllerRecord:
                # Mock the TerminalControllerRecord instance and its view attribute
                mock_record_controller = MockTerminalControllerRecord.return_value  # the instance
                #
                controller = MainController(db_url='sqlite///:memory:')
                controller.run()
                # Verify that correct controller instantiated and run
                MockTerminalControllerRecord.assert_called_once_with(db_url='sqlite///:memory:')
                mock_record_controller.run.assert_called_once()
                # self.assertEqual(id(controller.view), id(controller.controller_for_chosen_task.view),msg="Singleton pattern means that same view should be used.")
                self.assertEqual(MockTerminalView.call_count,1,
                                 msg='As we are mocking the TerminalControllerRecord class but no the MainController, only the one TerminalView created by non-mocke MainController will be instantiated')

    def test_5c_controller_other_controllers_called_exit_properly(self) :
        #! TODO : check that the user is prompted to confirm the choice (unless we agree that chosen_category is confirmed before choose is called)
        # mock_config = {'select_choice.side_effect': ['1','',''], 'show.return_value': None}
        with patch('controllers.TerminalView') as MockTerminalView:
            mock_view = MockTerminalView.return_value
            mock_view.select_choice.side_effect = ['1','','']  # Simulate choosing "Record activity", empty entry while in "Record Activity",etc.
            mock_view.show.return_value = None
            # mock_select_choice.side_effect = ['1','','']  # Simulate choosing "Record activity"
            controller = MainController(db_url='sqlite:///:memory:')
            controller.run()
            self.assertEqual(mock_view.select_choice.call_count, 3, msg='Three UI prompts: one for choosing task, one for choosing activity(top-down), then choose task again.')

    def test_5d_view_is_singleton(self) :
        with patch.object(TerminalView, 'select_choice', side_effect = ['1','','']) as mock_select_choice:
            main_controller = MainController(db_url='sqlite:///:memory:')
            main_controller.run()
            self.assertEqual(id(main_controller.view),id(main_controller.controller_for_chosen_task.view),msg='Singleton pattern means that same view should be used.')

    @unittest.skip("Not implemented yet")
    def test_6_controller_shortkey_menu_explanation(self):
        ''' Tests that shortkey_menu works: eg in `git add -p` you have shortkey_menu "[y,n,q,a,d,j,J,g,/,s,e,?]?"
        where if you type "?" you get the explanation of each of the shortkeys
        '''
        pass

    def test_7_controller_prompts_user_to_confirm_new_record_before_committing(self):

        self.assertNotEqual(self.dal.session.query(s.Category).count(), 0)
        self.assertEqual(self.dal.session.query(s.Category).count(), 2)
        # Simulate aceeding to add new category, then typing in a new category 'Foo'
        with patch('controllers.TerminalView') as MockTerminalView:
            new_category = 'Foo'
            mock_view = MockTerminalView.return_value  # a Mock instance of TerminalView
            mock_view.select_choice.side_effect = ['y',new_category,'q','']
            mock_view.show.return_value = None
            controller = TerminalControllerRecord(session = self.dal.session)
            controller.run()
            # Confirm correct view output to user:
            greeting:str = f'\nPlease choose a {"category"} from the list below, or enter a new category:'
            mock_view.show.assert_any_call(greeting)
            expected_prompt = "Please enter your choice"
            logging.debug('Calls to mock_view:')
            logging.debug(mock_view.select_choice.mock_calls)
            mock_view.select_choice.assert_any_call(expected_prompt,completing_choices=['Hushallsskotsel','Motion'])
            mock_view.select_choice.assert_any_call(expected_prompt,completing_choices=[])  # last call in main menu
            calls_to_select_choice = [
                call('\nWould you like to punch in an activity (top-down)? (y/[Enter to exit])'),
                call(expected_prompt, completing_choices=['Hushallsskotsel','Motion']),
                call(expected_prompt, completing_choices=[]),
                call('\nWould you like to punch in an activity (top-down)? (y/[Enter to exit])')
            ]
            mock_view.select_choice.assert_has_calls(calls_to_select_choice, any_order=False)

    @unittest.skip("Not implemented yet")
    def test_10_collapse_acts(self):
        def test_query():
            return self.dal.session.query(s.ActvtyRec).filter(s.ActvtyRec.a_done == updated_actvty_name)

        updated_actvty_name = 'Emailing'
        act_list = ['email', 'email hatha']
        self.assertEqual(test_query().count(), 0)
        bl.collapse_acts(self.dal.session, act_list, updated_actvty_name) # , count_thresh=1)

        results = test_query()
        self.assertEqual(results.count(), 2)
        self.assertEqual(results.filter(s.ActvtyRec.comments == 'testing email hatha').count(), 1)

        #     self.assertFalse(u.check_this('dog'))
        #     self.assertTrue(u.check_that('cat'))


if __name__ == '__main__':
    logging.basicConfig(format='[%(filename)s:%(lineno)d] %(message)s', level = logging.DEBUG)
    logging.captureWarnings(True)  # for deprecation warnings
    logging.info('Starting unittests.....')


    unittest.main(verbosity=1)  # run all the tests defined in child of unittest.TestCase
