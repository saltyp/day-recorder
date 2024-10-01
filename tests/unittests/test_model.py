'''
Testing strategy in this file:
- Check that CRUD (create, read, update, delete) operations work as expected from the model
- Check that errors are handled properly
    - user entry errors
    - db errors (eg FK constraint violations)
'''


import unittest
import datetime as dt
from dateutil.parser import parse

import sys
import os
current = os.path.dirname(os.path.realpath(__file__))
sys.path.append('..')  # unittests/
sys.path.append('...') # dayrecorder/

import model as m
import schema as s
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
        d = dt.datetime.now().date()
        st = parse('10:00').time()
        et = parse('10:01').time()
        acty = 'Laundry'
        A1 = s.ActvtyRec(day=d, startt=st, endt=et, a_done=acty)

        st = et
        et = parse('10:02').time()
        acty = 'hatha yoga'
        A2 = s.ActvtyRec(day=d, startt=st, endt=et, a_done=acty, comments='not sweaty')

        cls.dal.session.add(s.Category('Hushallsskotsel'))
        cls.dal.session.commit()
        cls.dal.session.add(s.Categorization(proj_type='Husmor', category='Hushallsskotsel'))
        cls.dal.session.commit()
        cls.dal.session.add(s.Project(project='Stada och Tvatta', proj_type = 'Husmor'))
        cls.dal.session.commit()
        cls.dal.session.add_all([A1, A2])
        cls.dal.session.commit()

        a_id = cls.dal.session.query(s.ActvtyRec).filter(s.ActvtyRec.a_done == 'Laundry').one().a_id
        punchin = s.ProjectPunchin(a_id=a_id, project='Stada och Tvatta')
        cls.dal.session.add(punchin)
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
        print("setUp")

    # run after each unit test
    def tearDown(self):
        # truncate tables
        self.truncate_db(self.dal.engine)
        self.dal.session.rollback()
        self.dal.session.close()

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
           a previous category being chosen: no new record created in db, in which case user should confirm  & next state is DEFINE_PROJTYPE
           a new category being chosen, in which case the user should confirm, new record created in db, and next state is DEFINE_PROJTYPE
           a wrong category being chosen (error message - eg if string is empty)
        '''
        ''' tests that a record won't be added to the db if it already exists, and is added if it doesn't '''
        # Starting db:
        chosen_category = 'Hushallsskotsel'  # user input which already exists (see above in prep_db)
        self.assertEqual(self.dal.session.query(s.Category).filter(s.Category.category == chosen_category).count(), 1)
        # user input:
        user_state = m.ChooseCategory(user_level = m.UserIs.CHOOSE_CATEGORY, prev_user_level = None, prev_choice_made = None)  # define/choose state (an enum) for the context
        context = m.Context(self.dal.session, user_state)  # create a context object with the state as an attribute
        response_1 = context.make_selection({'item_name': chosen_category}, item_is_from_list=False)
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
        response_2 = context.make_selection({'item_name':chosen_projtype}, item_is_from_list=False)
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
        response_3 = context.make_selection({'item_name':chosen_project}, item_is_from_list=False)
        self.assertEqual(self.dal.session.query(s.Categorization).filter(s.Categorization.proj_type == chosen_projtype).count(),1,
            msg="Context.choose should now record a new project record into the db",
        )
        self.assertEqual(type(context._user_state),m.ChooseActivity,
            msg="Internal check that context's state has been updated.",
        )
        self.assertEqual(context._user_state._user_level,m.UserIs.CHOOSE_ACTY,
            msg="Internal check that UserIs enum has been updated.",
        )

    @unittest.skip("skipping")
    def test_3_prompt_displays_info(self):
        # Starting db:
        chosen_category = 'Hushallsskotsel'

    @unittest.skip("skipping")
    def test_3_choose_projectivity():
        # Starting db:
        pass

    @unittest.skip("skipping")
    def test_4_choose_activity():
                # Starting db:
                pass

    #! TODO : check that the user is prompted to confirm the choice (unless we agree that chosen_category is confirmed before choose is called)

    @unittest.skip("skipping")
    def test_4_collapse_acts(self):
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
    unittest.main(verbosity=3)  # run all the tests defined in child of unittest.TestCase
