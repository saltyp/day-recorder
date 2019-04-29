
import unittest
import datetime as dt
from dateutil.parser import parse

import dr_schema as s
from dr_schema import dal
import dr_bll as bl


def prep_db(session):
    # populate db
    d = dt.datetime.now().date()
    st = parse('10:00').time()
    et = parse('10:01').time()
    acty = 'yoga'
    A1 = s.ActvtyRec(day=d, startt=st, endt=et, a_done=acty)

    st = et
    et = parse('10:02').time()
    acty = 'hatha yoga'
    A2 = s.ActvtyRec(day=d, startt=st, endt=et, a_done=acty)
    dal.session.add_all([A1, A2])
    dal.session.commit()


class TestDayRecord(unittest.TestCase):

    # run once at beginning , ie prior to all tests
    @classmethod
    def setUpClass(cls):
        dal.db_url = 'sqlite:///tests.db'  # 'sqlite:///:memory:'  # use an in-memory SQLite database during the tests
        dal.connect()

        # comment out if you don't want destroy all tables before repopulating  : doing this before, not after so can inspect via sqlite shell
        s.Base.metadata.drop_all(dal.engine)
        dal.connect()

        dal.create_session()
        prep_db(dal.session)  # load some data : comment out if you re (not using memory && not tearing down Clas)
        dal.session.close()

    @classmethod
    def prep_db(cls, session):
        # populate db
        d = dt.datetime.now().date()
        st = parse('10:00').time()
        et = parse('10:01').time()
        acty = 'yoga'
        A1 = s.ActvtyRec(day=d, startt=st, endt=et, a_done=acty)

        st = et
        et = parse('10:02').time()
        acty = 'hatha yoga'
        A2 = s.ActvtyRec(day=d, startt=st, endt=et, a_done=acty, comments='not sweaty')

        dal.session.add_all([A1, A2])
        dal.session.commit()

    # comment out if you don't want to destroy all tables after tests run:
    # @classmethod
    # def tearDownClass(cls):
    #     s.Base.metadata.drop_all(dal.engine)

    # run before each unit test
    def setUp(self):
        dal.create_session()
        print("setUp")

    # run after each unit test
    def tearDown(self):
        dal.session.rollback()
        dal.session.close()

    def test_1_record_activity(self):
        d = dt.datetime.now().date()
        st = parse('10:03').time()
        et = parse('10:04').time()
        acty = 'email'
        A1 = s.ActvtyRec(day=d, startt=st, endt=et, a_done=acty)

        st = et
        et = parse('10:05').time()
        acty = 'email hatha'
        A2 = s.ActvtyRec(day=d, startt=st, endt=et, a_done=acty, comments='testing')

        dal.session.add_all([A1, A2])
        dal.session.commit()

    def test_2_retrieve_activity(self):
        results = dal.session.query(s.ActvtyRec)
        print([str(_.startt) for _ in results])

        keyedin_ = 'email'
        results = dal.session.query(s.ActvtyRec).filter(s.ActvtyRec.a_done.like('%' + keyedin_ + '%'))
        # print([str(_.startt) for _ in results])
        self.assertEqual([str(_.a_done) for _ in results], ['email', 'email hatha'])
        # check that comments
        self.assertEqual([str(_.comments) for _ in results.filter(s.ActvtyRec.a_done == 'email hatha')], ['testing'])

    def test_3_collapse_acts(self):
        def test_query():
            return dal.session.query(s.ActvtyRec).filter(s.ActvtyRec.a_done == updated_actvty_name)

        updated_actvty_name = 'Emailing'
        act_list = ['email', 'email hatha']
        self.assertEqual(test_query().count(), 0)
        bl.collapse_acts(dal.session, act_list, updated_actvty_name, count_thresh=1)

        results = test_query()
        self.assertEqual(results.count(), 2)
        self.assertEqual(results.filter(s.ActvtyRec.comments == 'testing email hatha').count(), 1)

        # def test_password_hashing(self):
        #     u = User(username='susan')
        #     u.set_password('cat')
        #     self.assertFalse(u.check_password('dog'))
        #     self.assertTrue(u.check_password('cat'))

        # def test_avatar(self):
        #     u = User(username='john', email='john@example.com')
        #     self.assertEqual(u.avatar(128), ('https://www.gravatar.com/avatar/'
        #                                      'd4c74594d841139328695756648b6bd6'
        #                                      '?d=identicon&s=128'))

        # def test_follow(self):
        #     u1 = User(username='john', email='john@example.com')
        #     u2 = User(username='susan', email='susan@example.com')
        #     db.session.add(u1)
        #     db.session.add(u2)
        #     db.session.commit()
        #     self.assertEqual(u1.followed.all(), [])
        #     self.assertEqual(u1.followers.all(), [])

        #     u1.follow(u2)
        #     db.session.commit()
        #     self.assertTrue(u1.is_following(u2))
        #     self.assertEqual(u1.followed.count(), 1)
        #     self.assertEqual(u1.followed.first().username, 'susan')
        #     self.assertEqual(u2.followers.count(), 1)
        #     self.assertEqual(u2.followers.first().username, 'john')

        #     u1.unfollow(u2)
        #     db.session.commit()
        #     self.assertFalse(u1.is_following(u2))
        #     self.assertEqual(u1.followed.count(), 0)
        #     self.assertEqual(u2.followers.count(), 0)

        # def test_follow_posts(self):
        #     # create four users
        #     u1 = User(username='john', email='john@example.com')
        #     u2 = User(username='susan', email='susan@example.com')
        #     u3 = User(username='mary', email='mary@example.com')
        #     u4 = User(username='david', email='david@example.com')
        #     db.session.add_all([u1, u2, u3, u4])

        #     # create four posts
        #     now = datetime.utcnow()
        #     p1 = Post(body="post from john", author=u1,
        #               timestamp=now + timedelta(seconds=1))
        #     p2 = Post(body="post from susan", author=u2,
        #               timestamp=now + timedelta(seconds=4))
        #     p3 = Post(body="post from mary", author=u3,
        #               timestamp=now + timedelta(seconds=3))
        #     p4 = Post(body="post from david", author=u4,
        #               timestamp=now + timedelta(seconds=2))
        #     db.session.add_all([p1, p2, p3, p4])
        #     db.session.commit()

        #     # setup the followers
        #     u1.follow(u2)  # john follows susan
        #     u1.follow(u4)  # john follows david
        #     u2.follow(u3)  # susan follows mary
        #     u3.follow(u4)  # mary follows david
        #     db.session.commit()

        #     # check the followed posts of each user
        #     f1 = u1.followed_posts().all()
        #     f2 = u2.followed_posts().all()
        #     f3 = u3.followed_posts().all()
        #     f4 = u4.followed_posts().all()
        #     self.assertEqual(f1, [p2, p4, p1])
        #     self.assertEqual(f2, [p2, p3])
        #     self.assertEqual(f3, [p3, p4])
        #     self.assertEqual(f4, [p4])


if __name__ == '__main__':
    unittest.main(verbosity=3)  # run all the tests defined in child of unittest.TestCase
