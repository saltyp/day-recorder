""" Application level layer for the dayrecorder layered application
TODO: make a separate UI layer which handles prints and userinputs , agnostic about how that is performed (ie agnostic whether terminal, gui, etc.)
TODO: ensure that colobj_l is in order of FK parents dependent on whether BU or TD approach is used
"""

from dateutil.parser import parse
import datetime as dt

import myutil as u
import mydecorators as d
import dr_schema as s
import dr_bll as bll

from sqlalchemy import exc  # for exceptions
import pandas as pd

from dr_uil import UIO


# ====== CONSTANTS =================================================================================
DEFAULT_DB = 'day_record.db'
SHOW_RESULTS_NO = 20
MAX_REPROMPTS = 5  # how many times to allow reentering a prompt
# hack as I don't have time to figure out how to arbitrarily pull up table that has missing FK from a failing record with >1 FK constrained cols
# mappping of sql table name to (failing_fkcolumn, Class, entry method) :
FK_RESOLUTION = {'project_steps': ('project', 's.Project', 'self.add_new_project'),
                 'projects': ('proj_type', 's.Categorization', 'self.add_new_categorization'),
                 'categorizations': ('category', 's.Category', 'self.add_new_category'), }
DEFAULT_FK_CHAIN = [(s.Category, 'category'), (s.Categorization, 'proj_type'), (s.Project, 'project'),
                    (s.ProjectPunchin, 'a_id')]

# ===================================================================================================
# Decorators:


def handle_exc(func):  # eg check that no exception thrown
    """decorator which wraps func in an exception handler"""
    def oncall(*pargs, **kargs):
        while True:  # creates a reprompt
            try:
                return func(*pargs, **kargs)
            except Exception as err:
                print("..exception encountered; caught by handle_exc wrapper")
    return oncall


# ===================================================================================================
class Task:
    """ A semi-abstract class for one of the user-implemented methods chosen by user
    """

    def __init__(self, session, queue_not_stack = False):
        self.session = session
        self.entry_stack = u.Stack(queue_not_stack)  # an empty *stack* in which to put records to be processed (eg incl failed ones that are back on stack awaiting processing)
        self.num_onto_stack = 0  # num items that landed on the stack
        self.num_off_stack = 0  # num items that came off of stack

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

    @d.handle_exc
    # @d.regextestout(poss_forms=['^\d{2}:\d{2}$'], cant_be=['^$'])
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
        d.regextestout(poss_forms=[r'^\d{2}:\d{2}$'], cant_be=['^$'])(lambda x: x)(t1)
        return parse_time(t1, default_time)

    def prompt_for_name(self, column_obj, greeting='Enter value: (? to show current list) >>>'):
        """ prompts user to choose activity. shows a nice pandas frame with results before returning
        Returns:
            _names (list of str), _counts (list of int), keyedin_ (str) : names and count of names that match substring keyed_in"""
        _names = list()
        _counts = list()
        keyedin_ = None
        for i in range(MAX_REPROMPTS):
            entered_ = input(greeting + "(substring/? for sample/[exit-continue]) >>>")
            if entered_ == '':
                break
            if entered_ == '?':
                # show all current categories
                all_attrs = [val[0] for val in self.session.query(column_obj).distinct()[:SHOW_RESULTS_NO]]
                print(all_attrs)
            keyedin_ = entered_
            distinct_stats = dict()  # effectively clears previous results
            results = self.session.query(column_obj).filter(column_obj.like('%' + keyedin_ + '%'))
            for _result in results.distinct():  # fill dict with count of each distinct result
                distinct_stats[_result[0]] = results.filter(column_obj == _result[0]).count()  # since distinct returns 1-item tuple : eg (queryresult, )
            if len(distinct_stats) == 0:
                print("... no results found ...")
                # continue
            else:
                _names, _counts = [list(_tuple) for _tuple in zip(*distinct_stats.items())]
                # print a nice pandas series frame :
                print(pd.Series(_counts, index=_names).sort_values(ascending=False).head(SHOW_RESULTS_NO), "\n")
            greeting = "Re-enter? "
        return _names, _counts, keyedin_

    def help_choose(self, greeting_var='activity', column_obj=s.ActvtyRec.a_done):
        # helps user choose a column object value,
        # by prompting for a substring , showing results like that substring, & then having user make a final choice
        # Returns: _final_choice (str)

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

    def add_records(self, carefully=True):
        """
        attempts to commit self.entry_stack to database using the stack to handle IE errors or aborting if not IE error
        """
        while not self.entry_stack.isEmpty():
            _record = self.entry_stack.pop()
            if carefully:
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
                self.num_onto_stack += 1
                self.handle_IE_exc(err, _record)  # will pass off to  self.handle_FKE(err, _record)  # which tries adding_record_for_higherup_table but doesn't try commiting it
            except Exception as e:
                print(f"... !! unspecified non-IntegrityError for feeding in row : {_record}")
                print(f"...error: {e}...")
                self.session.rollback()
                print("...aborting....")
                break
            else:
                self.num_off_stack += 1
                print(f"... succesfully commited record {self.num_off_stack}.... ")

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

    def add_new_categorization(self, carrythru):
        """ adds a Project instance
        Args:
            carrythru (str) : name of new proj_type not in categorization table
        """
        # prompt for 2nd field
        categorization_ki = self.help_choose(greeting_var='categorization', column_obj=s.Categorization.category)
        # try adding
        cat_ = s.Categorization(proj_type=carrythru, category=categorization_ki)
        # self.try_adding_record(proj)
        self.entry_stack.push(cat_)
        self.add_records()

    def add_new_category(self, carrythru):
        """ adds a Category instance
        Args:
            carrythru (str) : name of new proj_type not in categorization table
        """
        # prompt for 2nd field
        category_ki = self.help_choose(greeting_var='category', column_obj=s.Category.category)
        # try adding
        cat_ = s.Category(proj_type=carrythru, category=category_ki)
        # self.try_adding_record(proj)
        self.entry_stack.push(cat_)
        self.add_records()

    def choose_from_list(self, myClass, column_, filterdict, nextClassTuple = None):
        '''
        Args:
            nextClass : name of nextORMClass that references as a FK the myClass ORM.
        '''
        PRINT_LIST_LIMIT = 5
        FIRST_ITEM_W = 15

        query = self.session.query(myClass)
        if filterdict:
            for attr, value in filterdict.items():
                query = query.filter(getattr(myClass, attr) == value)
        choices = [getattr(_r, column_) for _r in query]  #eg proj_type
        # determine subchoices (to give a bit of a map of what the above choices subcategories are)
        if nextClassTuple is None:
            print(f"...Choices for {myClass.__name__} with filter {filterdict}:  {choices}...")
        else: # eg projects
            print(f"...Choices for {myClass.__name__} with filter {filterdict}:")
            for _attrchoice in choices:  #some proj_type values
                query = self.session.query(nextClassTuple[0]).filter(getattr(nextClassTuple[0], column_) == _attrchoice)  # query on Project
                child_col = nextClassTuple[1]
                poss_child_choices = [getattr(_r, child_col) for _r in query]
                # pretty print :
                print(f"{_attrchoice} ", end=f": {' '*(FIRST_ITEM_W-len(_attrchoice))}")
                for i,_child_choice in enumerate(poss_child_choices):
                    if i >= PRINT_LIST_LIMIT:
                        break
                    print(f"{_child_choice} ", end=", ")
                print("")
        u.readline.set_completer(u.MyCompleter(choices).complete)
        choice = input("......choose from the preceding list or enter new one >>  ")
        is_new = choice not in choices
        return choice, is_new

    def add_all_seq(self, colobj_l=DEFAULT_FK_CHAIN, follow_thru=None, commit_last = True):
        """ instead of adding records bottom-up in which case FK error may occur, add records here going from most general down
        Args:
            colobj_l (list of column attributes) : columns (eg s.Project.proj_type) which are placed in order of FK parents
                colobj_l = [(s.Category, 'category'), (s.Categorization, 'proj_type'), (s.Project, 'project'), (s.ProjectPunchin, 'a_id')]
            follow_thru (generic type ) : value of the last attribute in the list (eg a_id)
            commit_last : commits the last record even if it is not new
        Returns:
            Last commmited value
        ****Assumes*** :
            that column names are same for FKs : ie if col1 of object1 has a FK to col0 of class0, hten col1.__name__ == col2.__name__
        TODO: any way to only have a portion of categorization done depending on activity
        """

        filterdict = None
        prev_attr = None
        prev_val = None
        num_commits = 0
        for i, (table_class, col) in enumerate(colobj_l):  # add a row for each table
            _lastb = i == (len(colobj_l) - 1)
            if follow_thru is not None and _lastb:  # col == colobj_l[-1][1]:  # if colobj is last one
                attr_ki = follow_thru
            else:
                if _lastb:
                    attr_ki, is_new = self.choose_from_list(table_class, column_=col, filterdict=filterdict, nextClassTuple = None)
                else:
                    attr_ki, is_new = self.choose_from_list(table_class, column_=col, filterdict=filterdict, nextClassTuple = colobj_l[i+1])
            if is_new or (_lastb and commit_last):  # new attr : add a new row; if not new attr, don't add it , (removed `or _lastb` as why care if its the last one
                _row = table_class()
                setattr(_row, col, attr_ki)
                if prev_attr is not None:
                    setattr(_row, prev_attr, prev_val)
                self.entry_stack.push(_row)
                self.add_records()
                num_commits += 1
            prev_attr = col  # ** assumes ** here that column names are same for the FK constrained column and the FK column
            prev_val = attr_ki
            filterdict = {col: attr_ki}
        print(f'...{num_commits} commitments made ....')
        return attr_ki


class RecordActivity(Task):
    """ User gets to record an event : eg 20:00 to 22:00, coded dayplanner.
    """

    def __init__(self, session, topdown=True):
        if topdown:
            Task.__init__(self, session, queue_not_stack=True)
        else:
            Task.__init__(self, session)
        self.last_et = self.last_recordt

    @property
    def last_recordt(self):
        lastt, = self.session.query(s.ActvtyRec.endt).order_by(s.ActvtyRec.a_id.desc()).first()
        return lastt.replace(second=0, microsecond=0)

    @property
    def now(self):
        return dt.datetime.now().time().replace(second=0, microsecond=0)

    def add_punchin(self, event_):  # , assoc_cls, ass_proxy):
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
        # Method 1 : bottom-up using error handler and stack to push errors onto
        poss_projects = self.session.query(s.Project).join(s.ProjectPunchin).join(s.ActvtyRec).filter(s.ActvtyRec.a_done == event_.a_done)
        poss_projects_s = [_.project for _ in poss_projects]
        print(f"... already associated projects with '{event_.a_done} ': ", poss_projects_s)
        if input("Allocate project via top-down approach ([y]/n ? >> ") != 'n':
            self.add_all_seq(follow_thru=event_.a_id)
        else:
            u.readline.set_completer(u.MyCompleter(poss_projects_s).complete)
            choice_str_ = input(f"... bottom-up approach : choose from already assoc'd project list [or skip to enter new one] >> ")
            if choice_str_ == '':
                choice_str_ = self.help_choose(greeting_var='associated project', column_obj=s.Project.project)
            punchin_ = s.ProjectPunchin(a_id=event_.a_id, project=choice_str_)
            self.entry_stack.push(punchin_)
            self.add_records()

        # Method 2: top-down

    def run_bottom_up(self):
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
            self.add_punchin(event_)  # , assoc_cls=s.Project, ass_proxy='project_names')
            if input("... Continue adding event ? (y/[n])") != 'y':
                continue_adding = False
            self.session.close()

    def run(self):
        """
        Record activity using top-down approach:
        - starts prompting for category,
        - then proj_types
        - then project
        - then act_recs (day, start, end, what, comments),
        - which will also create entry in association table for that (project, act_rec) tuple
        """
        def prompt_activity():
            d = self.choose_date()
            st = self.choose_time(greeting=f'Enter start time [last endtime] (eg {self.last_et}) >>> ', default_time=self.last_et)
            et = self.choose_time(greeting=f'Enter end time [now] (eg {self.now}) >>> ', default_time=dt.datetime.now().time())
            self.last_et = et
            acty = self.help_choose(greeting_var='activity', column_obj=s.ActvtyRec.a_done)
            comment = self.enter_comment()
            return  s.ActvtyRec(day=d, startt=st, endt=et, a_done=acty, comments=comment)

        continue_adding = True
        self.session.expire_all()
        TaskMenu.uio.inform("\nEntering activity records using top-down approach...")
        while continue_adding:
            # add all the upstream records:
            colobj_l = DEFAULT_FK_CHAIN[:-1]
            last_v = self.add_all_seq(colobj_l=colobj_l, commit_last=False)  # everything except for assocn table
            # create the activity record
            event_ = prompt_activity()
            self.entry_stack.push(event_)
            self.add_records()
            # add the assocn table record
            # self.add_punchin(event_)
            punchin = s.ProjectPunchin(a_id=event_.a_id, project=last_v)
            self.entry_stack.push(punchin)
            self.add_records()

            if input("... Continue adding event ? (y/[n])") != 'y':
                continue_adding = False
        self.session.close()


class CleanUp(Task):
    def __init__(self, session):
        Task.__init__(self, session)

    def collapse_activities(self, _act_names, _counts):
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

    def choose_n_collapse(self):
        """
        """
        # choose activities that are like string
        _names, _counts, keyedin_ = self.prompt_for_name(column_obj=s.ActvtyRec.a_done, greeting='Enter substring of activity to collapse: >>>')
        self.collapse_activities(_names, _counts)

    def bulk_punchin(self):
        _names, _counts, keyedin_ = self.prompt_for_name(column_obj=s.ActvtyRec.a_done, greeting='Enter substring of ACTIVITY to BULK punchin with: >>>')
        # show if any of these events have associated projects
        events = [e for e in self.session.query(s.ActvtyRec).filter(s.ActvtyRec.a_done.in_(_names))]
        assoc_projects = list(set([p.project for pl in [e.punchins for e in events if e.punchins] for p in pl]))  # current punchins (if any)
        # choose associated project
        print(f"Associated projects which some of these activities are already punched in to : ", assoc_projects)
        bulk_project_n = self.help_choose(greeting_var='project', column_obj=s.Project.project)

        # IMPLEMENTN 1 : fill stack sequentially :
        while events:
            _ev = events.pop()
            if _ev.punchins:  # either adjust an existing punchin ... ACTUALLY, these need to be deleted, and then readded
                for _pi in _ev.punchins:
                    self.session.delete(_pi)
            self.session.commit()
            _punchin = s.ProjectPunchin(a_id=_ev.a_id, project=bulk_project_n)
            self.entry_stack.push(_punchin)
            self.add_records()
        # self.session.close()

        # IMPLEMENTN 2 : fill stack completely *with new punchins* (amendments are inherent in session), then add records
        #  OBS : seems to drop some
        # self.session.expire_all()
        # for _ev in events:
        #     _ev = events.pop()
        #     if _ev.punchins:  # either adjust an existing punchin ...
        #         for _pi in _ev.punchins:
        #             _pi.project = bulk_project_n
        #     else:  # ... or create one if one does not exist
        #         _punchin = s.ProjectPunchin(a_id=_ev.a_id, project=bulk_project_n)
        #         self.entry_stack.push(_punchin)
        # print(f"... {self.entry_stack.num_onto} onto commit stack ...")
        # self.add_records()
        # print(f"... {self.entry_stack.num_off} off of commit stack ...")
        # self.session.close()

    def clean_dangles(self):
        """ for given
        """
        raise NotImplementedError("TODO")

    def run(self):
        # TODO : menu to choose instead of hard-keying it in here
        main_choices = ["Choose and collapse multiple events to 1 event", "Bulk punchin of multiple events to 1 associated project"]
        main_methods = [self.choose_n_collapse, self.bulk_punchin]
        tasks = TaskMenu(main_choices, main_methods, session=self.session)
        tasks.user_choose_method_run()

        # self.choose_n_collapse()
        # self.bulk_punchin()
        # print("num succesful commitments : ", self.num_off_stack)


class TaskMenu:
    # Class variables
    std_prompt = "\nPlease choose the integer corresponding to task to perform (or Enter to exit): >> "
    std_farewell = "Bye-bye!"
    # the user interface :
    uio = UIO()

    def __init__(self, task_choices, task_procedures, session=None, db_url=None):
        self.task_choices = task_choices  # string of task explanations
        self.task_procedures = task_procedures  # functions corresponding to above
        self.session = session
        self.db_url = db_url

    @staticmethod
    def prompt_for_db():
        # assumes sqlite
        subchoice = TaskMenu.uio.readin("... Please specify db to use [db hardkeyed] >> ")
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

    def user_choose_cls_run(self, session=None, welcome_str=std_prompt, farewell_str=std_farewell):
        """prompt user to choose, implement choice of Class & then begin Class.run() & then repeat """
        if session is not None:  # update
            self.session = session
        while True:
            TaskMenu.uio.inform("\nWhat would you like to do ? (Enter to exit)")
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
            TaskMenu.uio.inform("\n")
        TaskMenu.uio.inform(farewell_str)

    def user_choose_method_run(self, welcome_str=std_prompt, farewell_str=std_farewell):
        """for running methods within a class"""
        while True:
            TaskMenu.uio.inform("\nWhat would you like to do ? (Enter to exit)")
            for i, t in enumerate(self.task_choices):
                print("{}. {}".format(i + 1, t))
            choice = input(welcome_str)
            if choice == '':
                break
            else:
                self.refresh_session()
                choice = int(choice)
                self.task_procedures[choice - 1]()
            TaskMenu.uio.inform("\n")
        TaskMenu.uio.inform(farewell_str)


if __name__ == '__main__':
    main_choices = ["Record activity", "Collapse activity"]
    main_methods = [RecordActivity, CleanUp]

    main_task = TaskMenu(main_choices, main_methods)
    main_task.user_choose_cls_run()
