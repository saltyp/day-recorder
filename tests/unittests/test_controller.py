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
                        |---- Strength : [Glute workout BWS wk1,Glutes,Upper body]
                        |---- Core : [Diggins Core]
                        |---- Alignment : [Glute activation,Stretching]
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

    def test_6_controller_shortkey_menu_explanation(self):
        ''' Tests that shortkey_menu works: eg in `git add -p` you have shortkey_menu "[y,n,q,a,d,j,J,g,/,s,e,?]?"
        where if you type "?" you get the explanation of each of the shortkeys
        '''
        #  mock up TerminalView
        with patch('controllers.TerminalView') as MockTerminalView:
            old_category = 'Hushallsskotsel'
            mock_view = MockTerminalView.return_value  # a Mock instance of TerminalView
            # Define mocked class methods called :
            # - simulate user input, with the following sequeunce of user inputs:
            mock_view.select_choice.side_effect = ['y','?','q','' ]#,'?','q','']
            # - simulate the view methods
            mock_view.show.return_value = None
            mock_view.show_shortkeys.return_value = "? : help\nq : quit\nl : list\n"
            # run the controller
            controller = TerminalControllerRecord(session = self.dal.session)
            controller.run()
            # Confirm correct view output to user:
            expected_prompt = "" # "Please enter your choice"
            # define the expected sequence of calls to the mocked TerminalView methods
            calls_to_confirm_in_order = [
                call.select_choice("Would you like to punch in an activity (top-down)? (y/[Enter to exit])"),
                call.show("Please choose a category, or enter a new category:"),
                call.select_choice(f"{expected_prompt}",completing_choices=["Hushallsskotsel", "Motion"], show_shortkeys=True),
                # shortkey menu explanation is shown
                call.show_shortkeys(),
                call.show("? : help\nq : quit\nl : list\n"),
                # call repeats after the shortkey menu is shown
                call.show("Please choose a category, or enter a new category:"),
                call.select_choice(f"{expected_prompt}",completing_choices=["Hushallsskotsel", "Motion"], show_shortkeys=True),
                # after quitting ('q'), restart from beginning:
                call.select_choice("Would you like to punch in an activity (top-down)? (y/[Enter to exit])")
            ]
            mock_view.assert_has_calls(calls_to_confirm_in_order, any_order=False)

    def test_7a_controller_prompts_user_simple_preexisting_cat(self):
        self.assertNotEqual(self.dal.session.query(s.Category).count(), 0)
        self.assertEqual(self.dal.session.query(s.Category).count(), 2)
        # Simulate aceeding to add new category, then typing in a new category 'Foo'
        with patch('controllers.TerminalView') as MockTerminalView:
            old_category = 'Hushallsskotsel'
            mock_view = MockTerminalView.return_value  # a Mock instance of TerminalView
            mock_view.select_choice.side_effect = ['y',old_category,'q','']
            mock_view.show.return_value = None
            controller = TerminalControllerRecord(session = self.dal.session)
            controller.run()
            # Confirm correct view output to user:
            greeting:str = f'Please choose a {"category"}, or enter a new category:'
            mock_view.show.assert_any_call(greeting)
            expected_prompt = "" # "Please enter your choice"
            logging.debug('Calls to mock_view:')
            logging.debug(mock_view.select_choice.mock_calls)
            mock_view.select_choice.assert_any_call('Would you like to punch in an activity (top-down)? (y/[Enter to exit])')
            mock_view.select_choice.assert_any_call(expected_prompt,completing_choices=['Hushallsskotsel','Motion'], show_shortkeys=True)
            mock_view.select_choice.assert_any_call(expected_prompt,completing_choices=['Husmor'], show_shortkeys=True)  # last call in main menu
            calls_to_select_choice = [
                call('Would you like to punch in an activity (top-down)? (y/[Enter to exit])'),
                call(expected_prompt, completing_choices=['Hushallsskotsel','Motion'], show_shortkeys=True),
                call(expected_prompt, completing_choices=['Husmor'], show_shortkeys=True),
                call('Would you like to punch in an activity (top-down)? (y/[Enter to exit])')
            ]
            mock_view.select_choice.assert_has_calls(calls_to_select_choice, any_order=False)

    def test_7b_controller_prompts_user_simple_new_cats(self):
        ''' same as above but now with a new category'''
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
            greeting:str = f'Please choose a {"category"}, or enter a new category:'
            mock_view.show.assert_any_call(greeting)
            expected_prompt = '' # "Please enter your choice"
            logging.debug('Calls to mock_view:')
            logging.debug(mock_view.select_choice.mock_calls)
            mock_view.select_choice.assert_any_call('Would you like to punch in an activity (top-down)? (y/[Enter to exit])')
            mock_view.select_choice.assert_any_call(expected_prompt,completing_choices=['Hushallsskotsel','Motion'], show_shortkeys=True)
            mock_view.select_choice.assert_any_call(expected_prompt,completing_choices=[], show_shortkeys=True)  # empty now
            calls_to_select_choice = [
                call('Would you like to punch in an activity (top-down)? (y/[Enter to exit])'),
                call(expected_prompt, completing_choices=['Hushallsskotsel','Motion'], show_shortkeys=True),
                call(expected_prompt, completing_choices=[], show_shortkeys=True),  # empty now !
                call('Would you like to punch in an activity (top-down)? (y/[Enter to exit])')
            ]
            mock_view.select_choice.assert_has_calls(calls_to_select_choice, any_order=False)

    @unittest.skip("Not implemented yet")
    def test_7c_controller_ends_correctly_after_punchin(self):
        raise NotImplementedError

    def test_7d_controller_prompts_user_full_flow_preexisting_data(self):
        ''' tests controller for case where user, using top-down punching in of an activity,
        chooses category, projtype, project and then activity, and then accepts punch in,
        before quitting
        '''
        self.assertNotEqual(self.dal.session.query(s.Category).count(), 0)
        self.assertEqual(self.dal.session.query(s.Category).count(), 2)
        # Simulate aceeding to add new category, then typing in a new category 'Foo'
        with patch('controllers.TerminalView') as MockTerminalView:
            old_category = 'Motion'
            old_projtype = 'Workout'
            old_project = 'Strength'
            activity_date = '2024-10-19'
            activity_startt = '10:15'
            activity_endt = '11:30'
            old_activity = 'Glutes'
            activity_comments = ""
            mock_view = MockTerminalView.return_value  # a Mock instance of TerminalView
            # Mocker user enters/chooses all necessary data, then accepts punchin, then quits
            mock_view.select_choice.side_effect = ['y',old_category,old_projtype,old_project,
                                                   activity_date, activity_startt, activity_endt, old_activity, activity_comments,
                                                   'y', '']
            mock_view.show.return_value = None
            controller = TerminalControllerRecord(session = self.dal.session)
            controller.run()
            # Confirm correct view output to user:
            expected_prompt = "" # "Please enter your choice"
            calls_to_confirm_in_order = [
                call.select_choice("Would you like to punch in an activity (top-down)? (y/[Enter to exit])"),
                call.show("Please choose a category, or enter a new category:"),
                call.select_choice(f"{expected_prompt}",completing_choices=["Hushallsskotsel", "Motion"], show_shortkeys=True),
                call.show("Selection noted, no new commit as already exists.."),
                call.show("Please choose a project type, or enter a new project type:"),
                call.select_choice(f"{expected_prompt}", completing_choices=["Workout", "Ski"], show_shortkeys=True),
                call.show("Selection noted, no new commit as already exists.."),
                call.show("Please choose a project, or enter a new project:"),
                call.select_choice(f"{expected_prompt}",completing_choices=["Strength", "Core", "Alignment"], show_shortkeys=True),
                call.show("Selection noted, no new commit as already exists.."),
                call.show("Please choose an activity start date: [today]"),
                call.select_choice(f"{expected_prompt}", completing_choices=[], show_shortkeys=True),
                call.show('Please choose an activity start time: [now]'),
                call.select_choice(f'{expected_prompt}', completing_choices=[], show_shortkeys=True),
                call.show('Please choose an activity end time: [now]'),
                call.select_choice(f'{expected_prompt}', completing_choices=[], show_shortkeys=True),
                call.show('Please choose an activity name:'),
                call.select_choice(f'{expected_prompt}', completing_choices=['Glute workout BWS wk1','Glutes','Upper body'], show_shortkeys=True),
                call.show('Enter any comments for the activity:'),
                call.select_choice(f'{expected_prompt}', completing_choices=[], show_shortkeys=True),
                call.show('New record committed...'),
                call.show('Please confirm linking of activity  with project : ([y]/n)'),
                call.select_choice(f'{expected_prompt}', completing_choices=[], show_shortkeys=True),
                call.show('New record committed...'),
                call.select_choice('Would you like to punch in an activity (top-down)? (y/[Enter to exit])'),
            ]
            logging.debug(mock_view.mock_calls)
            mock_view.assert_has_calls(calls_to_confirm_in_order, any_order=False)

    @unittest.skip("Not implemented yet")
    def test_7e_controller_prompts_user_full_flow_new_data(self):
        raise NotImplementedError

    @unittest.skip("Not implemented yet")
    def test_8_controller_prompts_user_to_confirm_new_record_before_committing(self):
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
            greeting:str = f'\nPlease choose a {"category"}, or enter a new category:'

    def test_9_pretty_printing(self):
        ''' Tests that the pretty printing of the activity records works as expected
        pretty_format_3tuples
        '''
        c = TerminalControllerRecord()
        data: list[tuple[str,str|None,int]] = [('Glutes A','Weights',2),('Glutes','Weights',1),('Utegym',None,1)]
        expected = (
                    "Glutes A:       (2 counts) <- Weights\n"+
                    "Glutes:         (1 counts) <- Weights\n"+
                    "Utegym:         (1 counts) <- None\n"
                    )
        self.assertEqual(c.pretty_format_3tuples(data), expected)

if __name__ == '__main__':
    logging.basicConfig(format='[%(filename)s:%(lineno)d] %(message)s', level = logging.DEBUG)
    logging.captureWarnings(True)  # for deprecation warnings
    logging.info('Starting unittests.....')
    unittest.main(verbosity=1)  # run all the tests defined in child of unittest.TestCase