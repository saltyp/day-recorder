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


class TestDayRecord(unittest.TestCase):
    # run once at beginning , ie prior to all tests
    @classmethod
    def setUpClass(cls):
        # TODO : testdal = s.DataAccessLayer() , substitute for s.dal
        s.dal.db_url = 'sqlite:///tests/unittests/tests.db'  # 'sqlite:///:memory:'  # use an in-memory SQLite database during the tests
        s.dal.connect()

        # comment out if you don't want destroy all tables before repopulating  : doing this before, not after so can inspect via sqlite shell
        s.Base.metadata.drop_all(s.dal.engine)
        s.dal.connect()

        s.dal.create_session()
        cls.prep_db(s.dal.session)  # load some data : comment out if you re (not using memory && not tearing down Clas)
        s.dal.session.close()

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

        s.dal.session.add(s.Category('Hushallsskotsel'))
        s.dal.session.commit()
        s.dal.session.add(s.Categorization(proj_type='Husmor', category='Hushallsskotsel'))
        s.dal.session.commit()
        s.dal.session.add(s.Project(project='Stada och Tvatta', proj_type = 'Husmor'))
        s.dal.session.commit()
        s.dal.session.add_all([A1, A2])
        s.dal.session.commit()

        a_id = s.dal.session.query(s.ActvtyRec).filter(s.ActvtyRec.a_done == 'Laundry').one().a_id
        punchin = s.ProjectPunchin(a_id=a_id, project='Stada och Tvatta')
        s.dal.session.add(punchin)
        s.dal.session.commit()

    # comment out if you don't want to destroy all tables after tests run:
    @classmethod
    def tearDownClass(cls):
        s.Base.metadata.drop_all(s.dal.engine)

    # run before each unit test
    def setUp(self):
        s.dal.create_session()
        print("setUp")

    # run after each unit test
    def tearDown(self):
        s.dal.session.rollback()
        s.dal.session.close()

    def test_0_starting_db(self):
        self.assertEqual(s.dal.session.query(s.Category).filter(s.Category.category == 'Hushallsskotsel').count(), 1)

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

        s.dal.session.add_all([A1, A2])
        s.dal.session.commit()

    def test_2_retrieve_activity(self):
        results = s.dal.session.query(s.ActvtyRec)
        print([str(_.startt) for _ in results])

        keyedin_ = 'email'
        results = s.dal.session.query(s.ActvtyRec).filter(s.ActvtyRec.a_done.like('%' + keyedin_ + '%'))
        # print([str(_.startt) for _ in results])
        self.assertEqual([str(_.a_done) for _ in results], ['email', 'email hatha'])
        # check that comments
        self.assertEqual([str(_.comments) for _ in results.filter(s.ActvtyRec.a_done == 'email hatha')], ['testing'])

    # @unittest.skip("skipping")
    def test_3_model_records_category(self):
        '''state can be which table you are looking to populate as well as in what part of the CRUD cycle you are in ()
        user can define/choose a category, which can lead to either:
           a previous category being chosen: no new record created in db, in which case user should confirm  & next state is DEFINE_PROJTYPE
           a new category being chosen, in which case the user should confirm, new record created in db, and next state is DEFINE_PROJTYPE
           a wrong category being chosen (error message - eg if string is empty)
        '''
        # Starting db:
        chosen_category = 'Hushallsskotsel'  # user input which already exists (see above in prep_db)
        self.assertEqual(s.dal.session.query(s.Category).filter(s.Category.category == chosen_category).count(), 1)
        # user input:
        user_state = m.ChooseCategory(m.UserIs.CHOOSE_CATEGORY, None, None)  # define/choose state (an enum) for the context
        context = m.Context(s.dal.session, user_state)  # create a context object with the state as an attribute
        response = context.choose(chosen_category)
        # tests:
        self.assertEqual(
            s.dal.session.query(s.Category)
            .filter(s.Category.category == chosen_category)
            .count(),
            1,
            msg="context.choose should record the given category",
        )  # no new record created in db
        self.assertEqual(
            type(context._user_state),
            m.ChooseProjType,
            msg="Internal check that context's state has been updated.",
        )
        self.assertEqual(
            context._user_state._user_level,
            m.UserIs.CHOOSE_PROJTYPE,
            msg="Internal check that UserIs enum has been updated.",
        )  # user_state moves on to next level of record creation

        #! TODO : check that the user is prompted to confirm the choice (unless we agree that chosen_category is confirmed before choose is called)

    @unittest.skip("skipping")
    def test_4_collapse_acts(self):
        def test_query():
            return s.dal.session.query(s.ActvtyRec).filter(s.ActvtyRec.a_done == updated_actvty_name)

        updated_actvty_name = 'Emailing'
        act_list = ['email', 'email hatha']
        self.assertEqual(test_query().count(), 0)
        bl.collapse_acts(s.dal.session, act_list, updated_actvty_name) # , count_thresh=1)

        results = test_query()
        self.assertEqual(results.count(), 2)
        self.assertEqual(results.filter(s.ActvtyRec.comments == 'testing email hatha').count(), 1)

        #     self.assertFalse(u.check_this('dog'))
        #     self.assertTrue(u.check_that('cat'))


if __name__ == '__main__':
    unittest.main(verbosity=3)  # run all the tests defined in child of unittest.TestCase
