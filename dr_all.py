""" Application level layer for the dayrecorder layered application
TODO: make a separate UI layer which handles prints and userinputs , agnostic about how that is performed (ie agnostic whether terminal, gui, etc.)
"""

from dateutil.parser import parse
import datetime as dt

import myutil as u
import dr_schema as s
import dr_bll as bll

from sqlalchemy import exc  # for exceptions
import pandas as pd


# ====== CONSTANTS =================================================================================
DEFAULT_DB = 'day_record.db'
SHOW_RESULTS_NO = 20
# hack as I don't have time to figure out how to arbitrarily pull up table that has missing FK from a failing record with >1 FK constrained cols
FK_RESOLUTION = {'project_steps': ('project', 's.Project', 'self.add_new_project')}  # mappping of sql table name to (failing_fkcolumn, Class, entry method)

# ===================================================================================================


class Task:
    """ A semi-abstract class for one of the user-implemented methods chosen by user
    """

    def __init__(self, session):
        self.session = session
        self.entry_stack = u.Stack()  # an empty *stack* in which to put failed records

    def run(self):
        """ runs the given Task sub-class"""
        raise NotImplementedError("method not implemented yet")

    def choose_date(self, return_none=False, greeting='Enter date: ([today]) >>>'):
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

    def choose_time(self, default_time=dt.datetime.now().time(), greeting='Enter time: [now] >>>'):
        """
        Prompts user to enter time , with prompt greeting found in dgreetings
        TODO: make this have a default return argument :
            if default = None, then return None (easy); if default = dt.datetime.now().time or , then returns default()
        """
        def parse_time(time_str, default_time):
            if time_str != '':
                t = parse(time_str).time()
            else:
                if default_time is None:
                    return None
                else:
                    t = default_time
            return t.replace(second=0, microsecond=0)

        t1 = input(greeting)
        return parse_time(t1, default_time)

    def prompt_for_name(self, column_obj, greeting='Enter name: >>>'):
        """ prompts user to choose activity"""
        _names = list()
        _counts = list()
        keyedin_ = None
        for i in range(2):
            entered_ = input(greeting)
            if entered_ == '':
                break
            keyedin_ = entered_
            distinct_stats = dict()  # effectively clears previous results
            results = self.session.query(column_obj).filter(column_obj.like('%' + keyedin_ + '%'))
            for _result in results.distinct():
                distinct_stats[_result[0]] = results.filter(column_obj == _result[0]).count()  # since distinct returns 1-item tuple : eg (queryresult, )
            _names, _counts = list(distinct_stats.keys()), list(distinct_stats.values())
            # print a nice pandas series frame :
            print(pd.Series(_counts, index=_names).sort_values(ascending=False).head(SHOW_RESULTS_NO), "\n")
            greeting = "Renter ? "
        return _names, _counts, keyedin_

    def help_choose(self, greeting_var='activity', column_obj=s.ActvtyRec.a_done):
        # enter some characters (eg4) -> send sql query (select where like '%cha%') to bl which sends back results
        # also asks if user wants to collapse many records

        greeting = f"... Choose {greeting_var}: please enter some letters for {greeting_var} and hit enter >>> "  # override
        _name_choices, _counts, keyedin_ = self.prompt_for_name(column_obj=column_obj, greeting=greeting)
        # now use this as basis for myCompleter :
        _name_choices.append(keyedin_)
        u.readline.set_completer(u.MyCompleter(_name_choices).complete)
        _final_choice = input(f"Complete {greeting_var} choice >>  ")
        return _final_choice

    def enter_comment(self, greeting='Enter comment ([default]) >>> '):
        keyedin_ = input(greeting)
        if keyedin_ == '':
            return None
        else:
            return keyedin_

    def handle_IE_exc(self, err, record_, verbage=True):
        # handles integrity error exception
        # ?? perhaps make this a separate class with user-methods having this object as an attribute which can then get actioned?
        # advantages: allows definition of object

        if verbage:
            print(f".... !! IE encountered in recording {record_}")
        if 'foreign key' in str(err).lower():
            self.handle_FKE(err, record_)  # which tries adding_record_for_higherup_table but doesn't try commiting it
        else:
            print("!! Non-FK error encountered in IE exception.")

    def handle_FKE(self, err, record_, verbage=True):
        """ when FKE detected, it adds record_for_the FK containing table to the stack
        """
        if verbage:
            print(f".... handle_FKE : FK encountered in recording {record_}....")
        # get info from record_ about which FK table is missing the FK that one of the attributes in the record_ is pointing to
        failing_table = record_.__tablename__
        fkcfailing_attr = FK_RESOLUTION[failing_table][0]
        # get which method to implement to fill the fk table with the missing row :
        method_str = FK_RESOLUTION[failing_table][2]
        # fill the table in question (the calling method will create record, add to stack, & when exiting will tried to be added )
        eval(method_str)(carrythru=getattr(record_, fkcfailing_attr))  # eg 'self.add_new_project'

    def add_records(self):
        while not self.entry_stack.isEmpty():
            _record = self.entry_stack.pop()
            proceed_ = input(f"... Proceed to enter {_record} ([y]/n)? >> ")
            if proceed_ == 'n':
                print("...aborting...")
                break
            try:
                # add & commit
                self.session.add(_record)
                self.session.commit()
            except (exc.IntegrityError, exc.OperationalError) as err:  # eg foreign key error
                self.session.rollback()
                self.entry_stack.push(_record)  # push it back onto stack
                self.handle_IE_exc(err, _record)  # will pass off to  self.handle_FKE(err, _record)  # which tries adding_record_for_higherup_table but doesn't try commiting it
            except Exception as e:
                print(f"... !! unspecified non-IntegrityError for feeding in row : {_record}")
                print(f"...error: {e}...")
                self.session.rollback()
                print("...aborting....")
                break
            else:
                print("... succesfully commited record.... ")


class RecordActivity(Task):
    """ User gets to record an event : eg 20:00 to 22:00, coded dayplanner.
    """

    def __init__(self, session):
        Task.__init__(self, session)
        self.last_et = self.last_recordt

    @property
    def last_recordt(self):
        lastt, = self.session.query(s.ActvtyRec.endt).order_by(s.ActvtyRec.a_id.desc()).first()
        return lastt.replace(second=0, microsecond=0)

    @property
    def now(self):
        return dt.datetime.now().time().replace(second=0, microsecond=0)

    def add_punchin(self, event_, assoc_cls, ass_proxy):
        """ adds a record in the associated (many-to-many) table that the event_ forms part of
        Args:
            event_ : the record which has already been added
            assoc_cls : the class with which the event_ is related to , via a 2y table
            ass_proxy : attribute name of event_ class for the assoc_cls
        Usage :
            eg self.add_punchin(event_, assoc_cls=s.Project, ass_proxy='project_names')
        """

        # for the event_, show what it is tied to for info purposes
        firstlet = input("... associate done activity with project ?  ([proceed]/n) >>> ")
        if firstlet == 'n':
            return
        # show current associated projects if any
        poss_projects = self.session.query(s.Project).join(s.ProjectPunchin).join(s.ActvtyRec).filter(s.ActvtyRec.a_done == event_.a_done)
        print(f"... already associated projects with '{event_.a_done} ': ", [_.project for _ in poss_projects])
        # get choice
        choice_str_ = self.help_choose(greeting_var='associated project', column_obj=s.Project.project)
        # create a new record in 2y table
        punchin_ = s.ProjectPunchin(a_id=event_.a_id, project=choice_str_)
        # self.try_adding_record(punchin)
        self.entry_stack.push(punchin_)
        self.add_records()

    def add_new_project(self, carrythru):
        """ adds a Project instance
        Args:
            carrythru (str) : name of new project not in projects table
        """
        # prompt for 2nd field
        proj_type_ki = self.help_choose(greeting_var='project_type', column_obj=s.Project.proj_type)
        # try adding
        proj_ = s.Project(project=carrythru, proj_type=proj_type_ki)
        # self.try_adding_record(proj)
        self.entry_stack.push(proj_)
        self.add_records()

    def run(self):
        """
        Record activity : allows entering some activity (day, start, end, what, comments),
        & then returns matching entries in that db for that activity
        Also prompts for entering many-to-many relationship tables
        Implementation: 
        uses a stack of records to enter, so that if one fails (eg FK error), it gets rolledback but pushed back on stack; 
        alternatively, if succeeds, it stays off stack & next one on stack is attempted to be committed.
        """
        continue_adding = True
        while continue_adding:
            self.session.expire_all()
            # print("\n")
            d = self.choose_date()
            st = self.choose_time(greeting=f'Enter start time [last endtime] (eg {self.last_et}) >>> ', default_time=self.last_et)
            et = self.choose_time(greeting=f'Enter end time [now] (eg {self.now}) >>> ', default_time=dt.datetime.now().time())
            self.last_et = et
            acty = self.help_choose(greeting_var='activity', column_obj=s.ActvtyRec.a_done)
            comment = self.enter_comment()
            event_ = s.ActvtyRec(day=d, startt=st, endt=et, a_done=acty, comments=comment)
            # self.try_adding_record(event_)
            self.entry_stack.push(event_)
            self.add_records()
            # add entry in mtm association table
            self.add_punchin(event_, assoc_cls=s.Project, ass_proxy='project_names')
            if input("... Continue adding event ? (y/[n])") != 'y':
                continue_adding = False
            self.session.close()


class CollapseActivity(Task):
    def __init__(self, session):
        Task.__init__(self, session)

    def run(self, _act_names, _counts):
        """give option to collapse all activities below certain counts to the same activity,
        moving over activity name to comments

        implementation eg :
        # option to collapse entries :
        collapse_prompt = "... Collapse all items below certain count (y/[n]) >>> ?"
        while input(collapse_prompt).lower() == 'y':
            start_collapse(session, _act_names, _counts)
            _act_names, _counts, keyedin_ = prompt_for_name(session, column_obj=s.ActvtyRec.a_done, greeting=greeting)
        """

        collapse_prompt_2 = "... enter count of items at or below which will collapse to same activity >>> "
        collapse_prompt_3 = "... enter name of collapsed activity name >>> "
        collapse_stats = (0, 0)

        session = self.session
        count_thresh = input(collapse_prompt_2)
        try:
            count_thresh = int(count_thresh)
        except Exception as err:
            print("... Threshold must be an integer!. Aborting collapse.")
        else:
            updated_actvty_name = input(collapse_prompt_3)
            _act_names = [_a for _i, _a in enumerate(_act_names) if _counts[_i] <= count_thresh]
            print(_act_names)
            collapse_stats = bll.collapse_acts(session, act_list=_act_names, updated_actvty_name=updated_actvty_name)
            collapse_prompt_3 = f" ... Proceed with {collapse_stats[0]} concatenations and {collapse_stats[1]} replacements for {updated_actvty_name} (y/[n])? >>> "
            if input(collapse_prompt_3) == 'y':
                session.commit()
        session.close()


class TaskMenu:
    # class variables
    std_prompt = "\nPlease choose the integer corresponding to task to perform (or Enter to exit): >> "
    std_farewell = "Bye-bye!"

    def __init__(self, task_choices, task_procedures):
        self.task_choices = task_choices  # string of task explanations
        self.task_procedures = task_procedures  # functions corresponding to above
        self.session = None
        self.db_url = None

    @staticmethod
    def prompt_for_db():
        # assumes sqlite
        subchoice = input("... Please specify db to use [db hardkeyed] >> ")
        if subchoice == '':
            db = DEFAULT_DB  # ':memory:'
        else:
            db = subchoice
        return 'sqlite:///' + db

    def refresh_session(self):
        # if self.session:
        #     self.session.expire_all()  # refresh all connections in case dbase updated
        if not self.session:  # connect to a session
            if not self.db_url:
                self.db_url = TaskMenu.prompt_for_db()
            dal = s.DataAccessLayer(self.db_url)
            dal.connect()
            dal.create_session()
            self.session = dal.session

    def user_choose(self, session=None, welcome_str=std_prompt, farewell_str=std_farewell):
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
                self.refresh_session()
                choice = int(choice)
                chosen_task = self.task_procedures[choice - 1](self.session)
                chosen_task.run()
            print("\n")
        print(farewell_str)


if __name__ == '__main__':
    main_choices = ["Record activity", "Collapse activity"]
    main_methods = [RecordActivity, CollapseActivity]

    main_task = TaskMenu(main_choices, main_methods)
    main_task.user_choose()
