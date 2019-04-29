from dateutil.parser import parse
import datetime as dt

import myutil as util
import dr_schema as s
import dr_bll as bll

from sqlalchemy import exc  # for exceptions
import pandas as pd


# ====== CONSTANTS =================================================================================
DEFAULT_DB = 'day_record.db'
SHOW_RESULTS_NO = 5


# ======== INTERACTION UTILS =======================================================================
import readline
import rlcompleter
if 'libedit' in readline.__doc__:
    readline.parse_and_bind("bind ^I rl_complete")
else:
    readline.parse_and_bind("tab: complete")


class MyCompleter(object):  # Custom completer
    """
    usage : readline.set_completer(MyCompleter(_obj_names).complete)
            _obj_name = input("Add a(nother) {} from {} : >>  ".format(orm_class, _obj_names))
    """

    def __init__(self, options):
        self.options = sorted(options)

    def complete(self, text, state):
        if state == 0:  # on first trigger, build possible matches
            if text:  # cache matches (entries that start with entered text)
                self.mymatches = [s for s in self.options
                                  if s and s.lower().startswith(text.lower())]
            else:  # no text entered, all matches possible
                self.mymatches = self.options[:]
        # return match indexed by state
        try:
            # print("state: ", state, "; text: ", text)
            return self.mymatches[state]
        except IndexError:
            return None


# ===================================================================================================

def prompt_for_db():
    # assumes sqlite
    subchoice = input("... Please specify db to use [db hardkeyed] >> ")
    if subchoice == '':
        db = DEFAULT_DB  # ':memory:'
    else:
        db = subchoice
    return 'sqlite:///' + db


def choose_date(return_none=False, greeting='Enter date: ([today]) >>>'):
    """
    Prompts user to enter dates , with prompt greeting found in dgreetings
    """
    def parse_date(date_str, return_none=False):
        if date_str != '':
            return parse(date_str).date()
        else:
            if return_none:
                return None
            else:
                return dt.datetime.now().date()
    d1 = input(greeting)
    return parse_date(d1, return_none=False)


def choose_time(return_none=False, greeting='Enter time: [now] >>>'):
    """
    Prompts user to enter time , with prompt greeting found in dgreetings
    """
    def parse_time(time_str, return_none=False):
        if time_str != '':
            t = parse(time_str).time()
        else:
            if return_none:
                return None
            else:
                t = dt.datetime.now().time()
        return t.replace(second=0, microsecond=0)

    t1 = input(greeting)
    return parse_time(t1, return_none=False)


def start_collapse(session, _act_names):
    """give option to collapse all activities below certain counts to the same activity, 
    moving over activity name to comments"""

    collapse_prompt_2 = "Please enter count of items below which will collapse to same activity >>> "
    collapse_prompt_3 = "Please enter name of collapsed activity name >>> "
    count_thresh = input(collapse_prompt_2)
    try:
        count_thresh = int(count_thresh)
    except Exception as err:
        print("Threshold must be an integer!. Aborting collapse.")
    else:
        updated_actvty_name = input(collapse_prompt_3)
        collapse_stats = bll.collapse_acts(session, _act_names, count_thresh, updated_actvty_name)


def choose_activity(session, greeting='Enter activity >>> '):
    # enter some characters (eg4) -> send sql query (select where like '%cha%') to bl which sends back results
    # also asks if user wants to collapse many records
    greeting = "Choose activity : please enter some letters for activity and hit enter >>> "  # override
    collapse_prompt = "Collapse all items below certain count (y/[n]) >>> ?"
    keyedin_ = input(greeting)
    while keyedin_ != '':
        similar_acts = session.query(s.ActvtyRec.a_done).filter(s.ActvtyRec.a_done.like('%' + keyedin_ + '%'))
        distinct_stats = dict()
        for _act in similar_acts.distinct():
            distinct_stats[_act[0]] = similar_acts.filter(s.ActvtyRec.a_done == _act[0]).count()  # since distinct returns 1-item tuple : eg (queryresult, )
        # distinct_stats_t = sorted(distinct_stats.items(), key=lambda t: t[1], reverse=True)
        _act_names, _counts = list(distinct_stats.keys()), list(distinct_stats.values())
        print(pd.Series(_counts, index=_act_names).sort_values(ascending=False).head(5), "\n")
        keyedin_ = input("Re-enter? " + greeting)
    if input(collapse_prompt).lower() == 'y':
        start_collapse(session, _act_names)
    # now use this as basis for myCompleter
    readline.set_completer(MyCompleter(_obj_names).complete)
    _obj_name = input("Add a(nother) {} from {} : >>  ".format(orm_class, _obj_names))
    # return activity


def test_input():
    keyedin_ = 'workout'
    # similar_stats = similar_act_names.distinct()
    # create a readline object from these results


def handle_IE_exc(session, err, event_):
    # handles integrity error exception
    print("***** handle_IE_exc : IE encountered in recording event_")
    print(err)
    pass
    if 'foreign key' in str(err).lower():
        pass
        # addf = raw_input("%s isn't in the category table. Would you like to add it (Y/N)? " %ans)
        # if addf == 'Y' :
        #   headcat = raw_input("Please specify head category for %s :  " %ans)
        #   c.execute('INSERT INTO {tn} (exp_cat, head_cat) VALUES (?,?);'.format(tn = 'categories'), (ans, headcat,))


def record_activity(session):
    """
    Record activity : allows entering some activity, & then returns matching entries in that db
    Records time spent in activity, given start time and end Time
    """
    d = choose_date()
    st = choose_time(greeting='Enter start time [now] (eg 22:39) >>> ')
    et = choose_time(greeting='Enter end time [now] (eg 22:39) >>> ')
    acty = choose_activity(session, greeting='Enter activity >>> ')
    event_ = s.ActvtyRec(day=d, startt=st, endt=et, a_done=acty)
    try:
        #add & commit
        session.add(event_)
        session.commit()
    except (exc.IntegrityError, exc.OperationalError) as err:  # eg foreign key error
        handle_IE_exc(session, err, event_)
        session.rollback()
    except Exception as e:
        print("... !! Unspecified non-IntegrityError for feeding in row : %s" % r)
        print(err)
        session.rollback()
    else:
        print("... succesfully commited record. ")


class TaskMenu:
    # class variables
    std_prompt = "\nPlease choose the integer corresponding to task to perform (or Enter to exit): >> "
    std_farewell = "Bye-bye!"

    def __init__(self, task_choices, task_methods):
        self.task_choices = task_choices  # string of task explanations
        self.task_methods = task_methods  # functions corresponding to above
        self.session = None

    def user_choose(self, session=None, db=None, welcome_str=std_prompt, farewell_str=std_farewell):
        """prompt user to choose, implement choice & then begin again """
        if session is not None:  # update
            self.session = session
        while True:
            print("\nWhat would you like to do ? (Enter to exit)")
            for i, t in enumerate(self.task_choices):
                print("{}. {}".format(i + 1, t))
            choice = input(welcome_str)
            if choice == '':
                break
            else:
                if self.session:
                    self.session.expire_all()  # refresh all connections in case dbase updated
                else:  # connect to a session
                    if not db:
                        db_url = prompt_for_db()
                    # session, _ = s.loadSession(db_url, FK_on=True)
                    dal = s.DataAccessLayer(db_url)
                    dal.connect()
                    dal.create_session()
                    self.session = dal.session
                choice = int(choice)
                chosen = self.task_methods[choice - 1](self.session)
            print("\n")
        print(farewell_str)


if __name__ == '__main__':
    main_choices = ["Record activity"]
    main_methods = [record_activity]

    main_task = TaskMenu(main_choices, main_methods)
    main_task.user_choose()
