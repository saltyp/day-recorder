from enum import Enum
from  typing import Protocol, Any, Optional, TypedDict, Callable
import schema as s
from dateutil.parser import parse
import datetime as dt
# for type-hints
from sqlalchemy.orm import Session
from sqlalchemy import select, func, desc

class UserIs(Enum):
    ''' state can be which table you are looking to populate as well as in what part of the CRUD cycle you are in '''
    START = 0
    CHOOSE_CATEGORY = 1
    CHOOSE_PROJTYPE = 2
    CHOOSE_PROJ = 3
    CHOOSE_ACTY = 4
    CONFIRM_PUNCHIN = 5
    CONFIRM = 6
    DONE = 7


class PromptDict(TypedDict):
    ''' typed dict to be used to transmit prompt info to user for user input to be committed to database'''
    field_name: str
    greeting: str | None
    extra_info: dict[str,list] | None
    choices: list[str] | None  # ? should this be list[Any]
    validation_method:Callable[[str], bool] | None


class CommitResponse(TypedDict):
    '''typed dict to show the response given from commiting row to db'''
    selection_noted: bool
    new_commit: bool
    filtered_next_level: list

class ChooseState(Protocol):
    '''Protocol for the State class
    where State describes where the user of the app "is" :
    - looking to do
    - has done
    - Context is the Model in the MVC architecture which si looking to do something, such as add a record to the db
    '''
    _context: Any
    _user_level: UserIs
    _prev_user_level: Optional[UserIs]
    _prev_choice_info: Optional[dict[str, Any]]  #  information about prev choice made eg {'a_id': 57, 'activity':'Picking apples', ...}
    _existing_choices:Optional[list[str]]
    #? : should this be moved to schema? for: ; ag: its dependent on how any input string is processed
    input_validation: dict  # a dict giving the field name to Validator validation method for that field

    @property
    def context(self) -> Any:
        return self._context

    @context.setter
    def context(self, context: Any) -> None:
        self._context = context

    @property
    def user_level(self) -> UserIs:
        return self._user_level

    @user_level.setter
    def user_level(self, user_level: UserIs) -> None:
        self._user_level = user_level

    @property
    def prev_user_level(self) -> Optional[UserIs]:
        return self._prev_user_level

    @prev_user_level.setter
    def prev_user_level(self, prev_user_level: Optional[UserIs]) -> None:
        self._prev_user_level = prev_user_level

    @property
    def prev_choice_info(self) -> Optional[dict[str,Any]]:
        return self._prev_choice_info

    @prev_choice_info.setter
    def prev_choice_info(self, prev_choice_info: Optional[dict[str,Any]]) -> None:
        self._prev_choice_info = prev_choice_info

    def subtree_info(self) -> dict[str,list]:
        ''' method which will
            - return the next level of choices available to the user given the chosen_item (if any)
            eg if level1 item (eg category) chosen, then return the level2 items (eg project_types) available
                    based on the (level1, level2) (eg (category, project_type) categorization) table
            eg if no level1 (eg category) chosen, then return the level1 and their associated level2 items (eg category: project_types) available
            Args:
                chosen_item : dict : json like object with the choice made by the user:
                            {item_name: str, [sdate, stime, etime, edate, comments]}
            Returns:
            Raises:
            '''
        raise NotImplementedError

    def prompt_to_choose(self) -> list[PromptDict]:
        """ Method which will return the prompt to the user to choose from the next level of choices available to the user

        Args:    None
        Returns: a list of dict, where each item in the list is a dict with the {'field_name' which is the key for that variable to fillin,
                    'greeting','extra_info' to display to user, 'validation_method' method to validate info,
                    possible 'choices' to choose from (if any) }

        Raises:

        Rationale for returning list of dict is that the controller will be agnostic of which state is called,
            and so when self.model.prompt_to_choose is run, all of the necessary fields must be passed
        """
        raise NotImplementedError

    def are_choices_valid(self, user_choices: dict[str, str]) -> bool:
        ''' Checks that the entire choice (which may include more than one field) is valid.
        Usage: before trying to commit selection
        Args:
            user_choices (dict) : field_name: value input
        '''
        is_valid = True
        for (_item, _user_input) in user_choices.items():
            is_valid = is_valid and self.input_validation[_item](_user_input)
        return is_valid

    def commit_selection(self, chosen_item: dict, item_is_from_list:bool=False) -> CommitResponse:
        ''' method which will
            - record the choice made by the user
            - update the state of the user
            - return the next level of choices available to the user
            Args:
                chosen_item : dict : json like object with the choice made by the user:
                            {item_name: str, [sdate, stime, etime, edate, comments]}
            Returns:
            Raises:
            '''
        raise NotImplementedError


class Context:
    '''class which acts as Model in the MVC architecture
    - Model will commit info to the db (`commit_selection`)
    - Model will query the db for info to display to the user (eg next level of choices) (`subtree_info`)
    - Model will transition the state of the user from one state to another (`transition_to`)
    - Model will prompt the user for info (`prompt_info`)
    - Model will validate the user's entered info (`validate_info`)
            *by passing the Validation methods to the controller for each item to be prompted for*
    '''
    def __init__(self, state: ChooseState, db_url : Optional[str] = None, session: Optional[Session] = None) -> None:
        ''' Initialize the DataAccessLayer, the Context and the State
        Pre-conditions:
            Either the session is passed in (a convenience feature),
                or the db_url is passed in to create the session (usual practice)
        '''
        assert db_url is not None or session is not None, 'Either db_url or session must be passed in'
        if session is None:
            self.db_url = db_url
            self.dal = s.DataAccessLayer(self.db_url)
            self._setup_db()
        else:
            self.session: Session = session
        self._user_state : ChooseState = state
        self._user_state.context = self  # backreference the context for the state

    def _setup_db(self) -> None:
        self.dal.connect()
        self.dal.create_session()
        self.session =  self.dal.session

    def transition_to(self, newState: ChooseState) -> None:
        self._user_state = newState

    def subtree_info(self) -> dict[str,list]:
        return self._user_state.subtree_info()

    def prompt_to_choose(self) -> list[PromptDict]:
        return self._user_state.prompt_to_choose()

    def are_choices_valid(self, user_choices: dict[str, str]) -> bool:
        return self._user_state.are_choices_valid(user_choices)

    def commit_selection(self, choice: dict, item_is_from_list:bool = False) -> CommitResponse:
        '''
        '''
        # while True:
        choice_commited:CommitResponse = self._user_state.commit_selection(choice, item_is_from_list = item_is_from_list)
            # if not choice_commited:
            #     #! TODO : to be added with error handling & reprompting
            #     break
            # # controller in MVC should now query for next UserIs
            # break
        return choice_commited


class Validator:
    @staticmethod
    def is_valid_string(input_string:str) -> bool:
        ''' check if input is a string and not empty '''
        return isinstance(input_string, str) and len(input_string) > 0

    @staticmethod
    def is_valid_date(input_date:str) -> bool:
        ''' if input is a valid date, which can then be passed to parse it, returns True
         If not valid as ValueError raised, then False is returned
         OBS: coupled with Parser
         '''
        if input_date == '':
            return True  # see Parser : defaults to
        try:
            Parser.parse_date(input_date)
            return True
        except ValueError:
            return False

    @staticmethod
    def is_valid_time(input_time:str)-> bool:
        ''' if input is a valid time, which can then be passed to parse it, returns True
         If not valid as ValueError raised, then False is returned '''
        try:
            dt.datetime.strptime(input_time, '%H:%M')
            return True
        except ValueError:
            try:
                dt.datetime.strptime(input_time, '%H%M')
                return True
            except ValueError:
                return False

    @staticmethod
    def is_yes_no(input_confirm:str) -> bool:
        ''' check if input is yes, no, or empty '''
        return (input_confirm.lower() == 'y' or input_confirm == '' or input_confirm.lower() == 'n')


class Parser:
    @staticmethod
    def parse_date(date_str):
        if date_str != '':
            return parse(date_str).date()
        else:
            return dt.datetime.now().date()

    @staticmethod
    def parse_time(time_str: str):
        if time_str != '':
            return parse(time_str).time()
        else:
            return dt.datetime.now().time()

    @staticmethod
    def parse_defaultyes_no(input_confirm:str) -> bool:
        if input_confirm.lower() == 'y' or input_confirm == '':
            return True
        else :
            return False

    @staticmethod
    def parse_yes_defaultno(input_confirm:str) -> bool:
        if input_confirm.lower() == 'y':
            return True
        else:
            return False

class ChooseCategory(ChooseState):
    '''State for choosing a category'''
    def __init__(self, context: Optional[Context] = None,
                    user_level: UserIs = UserIs.CHOOSE_CATEGORY, prev_user_level: Optional[UserIs] = None,
                    prev_choice_info: Optional[dict[str,Any]] = None, existing_choices : list|None = None) -> None:
        self._context: Optional[Context] = context
        self._user_level: UserIs = user_level
        self._prev_user_level: Optional[UserIs] = prev_user_level
        self._prev_choice_info: Optional[dict[str,Any]] = prev_choice_info
        self.input_validation: dict = {'item_name':Validator.is_valid_string}
        self._existing_choices: Optional[list[str]] = existing_choices

    def subtree_info(self) -> dict[str,list]:
        subtree:dict = dict()
        queried : Any = self._context.session.query(s.Category)
        for _record in queried:
            _subrecords  = self._context.session.query(s.Categorization).filter(s.Categorization.category == _record.category)
            subtree[_record.category] = sorted([_r.proj_type for _r in _subrecords if _r.proj_type is not None])
        return subtree

    def prompt_to_choose(self) -> list[PromptDict]:
        greeting:str = f'Please choose a {"category"}, or enter a new category:'
        extra_info:dict[str,list] = self.subtree_info()
        choices = [key for key in extra_info.keys()]
        return [{'field_name':'category', 'greeting':greeting, 'extra_info':extra_info, 'choices':choices, 'validation_method':Validator.is_valid_string}]

    def commit_selection(self, chosen_item: dict, item_is_from_list:bool = False) -> CommitResponse:
        #TODO replace with own handler
        response: CommitResponse = {'selection_noted':False, 'new_commit': False, 'filtered_next_level': []}
        if not item_is_from_list:
            count: int = (
                self._context.session.query(s.Category)
                .filter(s.Category.category == chosen_item['category'])
                .count()
            )
            if count == 0:  # new item
                self._context.session.add(s.Category(category=chosen_item['category']))
                self._context.session.commit()
                response['new_commit'] = True
        if item_is_from_list:
            response['filtered_next_level'] = sorted(list(self.subtree_info().keys()))
        newState = ChooseProjType(context = self._context, user_level = UserIs.CHOOSE_PROJTYPE, prev_user_level = self._user_level, prev_choice_info = {'category': chosen_item['category']},
                                  existing_choices=response['filtered_next_level'])
        self._context.transition_to(newState)
        response['selection_noted'] = True
        # get next display info
        return response

class ChooseProjType(ChooseState):
    '''State for choosing a project type'''
    def __init__(self, context:Optional[Context] = None, user_level : UserIs = UserIs.DONE, prev_user_level : Optional[UserIs] = None, prev_choice_info : Optional[dict[str,Any]] = None, existing_choices : list|None = None) -> None:
        self._context: Optional[Context] = context
        self._user_level: UserIs = user_level
        self._prev_user_level: Optional[UserIs] = prev_user_level
        self._prev_choice_info: Optional[dict[str,Any]] = prev_choice_info
        self.input_validation: dict = {'item_name':Validator.is_valid_string}
        self._existing_choices: Optional[list[str]] = existing_choices

    def subtree_info(self) -> dict:
        # get next display info
        subtree:dict = dict()
        queried : Any = self._context.session.query(s.Categorization)
        if self.prev_choice_info is not None:
            queried = queried.filter(s.Categorization.category == self.prev_choice_info['category'])
        for _record in queried:
            _subrecords  = self._context.session.query(s.Project).filter(s.Project.proj_type == _record.proj_type)
            subtree[_record.proj_type] = sorted([_r.project for _r in _subrecords if _r.project is not None])
        return subtree

    def prompt_to_choose(self) -> list[PromptDict]:
        greeting:str = f'Please choose a {"project type"}, or enter a new {"project type"}:'
        extra_info:dict[str,list] = self.subtree_info()
        choices = [key for key in extra_info.keys()]
        return [{'field_name':'proj_type', 'greeting':greeting, 'extra_info':extra_info,
                 'choices':choices, 'validation_method':Validator.is_valid_string}]

    def commit_selection(self, chosen_item: dict, item_is_from_list:bool = False) -> CommitResponse:
        response: CommitResponse = {'selection_noted':False, 'new_commit': False, 'filtered_next_level': []}
        if not item_is_from_list:
            count: int = self._context.session.query(s.Categorization).filter(s.Categorization.proj_type == chosen_item['proj_type']).count()
            if count == 0:  # new item
                self._context.session.add(s.Categorization(category=self.prev_choice_info['category'], proj_type=chosen_item['proj_type']))
                self._context.session.commit()
                response['new_commit'] = True
        # get next display info
        if item_is_from_list:
            response['filtered_next_level'] = sorted(list(self.subtree_info().keys()))
        newState = ChooseProject(self._context, user_level = UserIs.CHOOSE_PROJ, prev_user_level = self._user_level, prev_choice_info = {'proj_type': chosen_item['proj_type']},
                                 existing_choices=response['filtered_next_level'])
        self._context.transition_to(newState)
        response['selection_noted'] = True
        return response


class ChooseProject(ChooseState):
    '''State for choosing a project'''
    def __init__(self, context:Optional[Context] = None, user_level : UserIs = UserIs.DONE, prev_user_level : Optional[UserIs] = None, prev_choice_info : Optional[dict[str,Any]] = None, existing_choices : list|None = None) -> None:
        self._context: Optional[Context] = context
        self._user_level: UserIs = user_level
        self._prev_user_level: Optional[UserIs] = prev_user_level
        self._prev_choice_info: Optional[dict[str,Any]] = prev_choice_info
        self.input_validation: dict = {'item_name':Validator.is_valid_string}
        self._existing_choices: Optional[list[str]] = existing_choices

    def subtree_info(self) -> dict:
        ''' get next display info for chosen_item = Project. Will need to list act_recs for the project, by querying the project_steps table
        and using a join using that table on both the project_steps and act_recs tables :
        ActvtyRec.a_done where ProjectPunchIn.project = project and ActvtyRec whose ActvtyRec.a_id = ProjectPunchIn.a_id '''
        #TODO : activities returned need to be made unique so don't get repeat ['Math', 'Math]
        subtree:dict = dict()
        queried : Any = self._context.session.query(s.Project)
        if self.prev_choice_info is not None:
            queried = queried.filter(s.Project.proj_type == self.prev_choice_info['proj_type'])
        for _record in queried:
            _subrecords = (
                self._context.session.query(s.ActvtyRec.a_done)
                .join(s.ProjectPunchin, s.ActvtyRec.a_id == s.ProjectPunchin.a_id)
                .filter(s.ProjectPunchin.project == _record.project)
            )
            if _subrecords.count() != 0:
                _subrecords = _subrecords.distinct().order_by(s.ActvtyRec.a_done.asc())
            subtree[_record.project] = [_r.a_done for _r in _subrecords]
        return subtree

    def prompt_to_choose(self) -> list[PromptDict]:
        greeting:str = f'Please choose a {"project"}, or enter a new {"project"}:'
        extra_info:dict[str,list] = self.subtree_info()
        choices = [key for key in extra_info.keys()]
        return [{'field_name':'project', 'greeting':greeting, 'extra_info':extra_info,
                 'choices':choices, 'validation_method':Validator.is_valid_string}]

    def commit_selection(self, chosen_item: dict, item_is_from_list:bool = False) -> CommitResponse:
        response: CommitResponse = {'selection_noted':False, 'new_commit': False, 'filtered_next_level': []}
        if not item_is_from_list:
            count: int = self._context.session.query(s.Project).filter(s.Project.project == chosen_item['project']).count()
            if count == 0:  # new item
                self._context.session.add(s.Project(proj_type=self.prev_choice_info['proj_type'], project=chosen_item['project']))
                self._context.session.commit()
                response['new_commit'] = True
            else: # project already exists
                response['filtered_next_level'] = sorted(list(self.subtree_info().get(chosen_item['project'], [])))
        if item_is_from_list:
            response['filtered_next_level'] = sorted(list(self.subtree_info().get(chosen_item['project'], [])))
        # update the state:
        newState = ChooseActivity(self._context, user_level = UserIs.CHOOSE_ACTY,
                                  prev_user_level = self._user_level,
                                  prev_choice_info = {'project':chosen_item['project']},
                                  existing_choices = response['filtered_next_level'])
        self._context.transition_to(newState)
        response['selection_noted'] = True
        # get next display info
        return response


class ChooseActivity(ChooseState):
        def __init__(self, context:Optional[Context] = None, user_level : UserIs = UserIs.DONE,
                        prev_user_level : Optional[UserIs] = None, prev_choice_info : Optional[dict[str,Any]] = None,
                        existing_choices : list|None = None) -> None:
            self._context: Optional[Context] = context
            self._user_level: UserIs = user_level
            self._prev_user_level: Optional[UserIs] = prev_user_level
            self._prev_choice_info: Optional[dict[str,Any]] = prev_choice_info
            self._existing_choices: Optional[list[str]] = existing_choices
            self.input_validation: dict = {'item_name':Validator.is_valid_string, 'start_date':Validator.is_valid_date, 'start_time':Validator.is_valid_time, 'end_time':Validator.is_valid_time}

        def subtree_info(self) -> dict:
            if self._existing_choices is not None:
                return {_post_choice: [] for _post_choice in self._existing_choices}
            else:
                return {}

        def prompt_to_choose(self) -> list[PromptDict]:
            prompts = list()
            # Start date
            greeting:str = f'Please choose an activity {"start date"}: [today]'
            prompts.append({'field_name':'sdate', 'greeting':greeting, 'extra_info':{}, 'choices':[], 'validation_method':Validator.is_valid_date})
            # Start time
            greeting:str = f'Please choose an activity {"start time"}: [now]'
            prompts.append({'field_name':'stime', 'greeting':greeting, 'extra_info':{}, 'choices':[], 'validation_method':Validator.is_valid_time})
            # End Time
            greeting:str = f'Please choose an activity {"end time"}: [now]'
            prompts.append({'field_name':'etime', 'greeting':greeting, 'extra_info':{}, 'choices':[], 'validation_method':Validator.is_valid_time})
            # Activity
            greeting:str = f'Please choose an {"activity"} name:'
            extra_info:dict[str,list] = self.subtree_info()
            choices = [key for key in extra_info.keys()]
            #TODO : add choices
            prompts.append({'field_name':'activity', 'greeting':greeting, 'extra_info':extra_info, 'choices':choices, 'validation_method':Validator.is_valid_string})
            #! greetings and prompts should be a list of dict for each item of response : eg start date, start time, end date, end time, comments
            greeting:str = 'Enter any comments for the activity:'
            prompts.append({'field_name':'comments', 'greeting':greeting, 'extra_info':{}, 'choices':[], 'validation_method':None})
            return prompts

        def commit_selection(self, chosen_item: dict, item_is_from_list:bool = False) -> CommitResponse:
            # commit activity
            response: CommitResponse = {'selection_noted':False, 'new_commit': False, 'filtered_next_level': []}
            #TODO : capture intergrity errors like Unique Erros
            #TODO default correctly to default when field is None (eg empty string )
            day = Parser.parse_date(chosen_item['sdate'])
            startt = Parser.parse_time(chosen_item['stime'])
            endt = Parser.parse_time(chosen_item['etime'])
            event_: s.ActvtyRec = s.ActvtyRec(day = day,startt = startt,endt = endt,a_done = chosen_item['activity'],comments = chosen_item['comments'])
            self._context.session.add(event_)
            self._context.session.commit()
            response['new_commit'] = True
            #TODO: get details of commmit including record id

            response['filtered_next_level'] = sorted(list(self.subtree_info().keys()))
            # update the state:
            newState = ConfirmPunchin(self._context, user_level = UserIs.CONFIRM_PUNCHIN, prev_user_level = self._user_level,
                                       prev_choice_info = {'a_id' : event_.a_id, 'activity' : chosen_item['activity'],
                                                           'project': self._prev_choice_info['project']},
                                                           existing_choices=response['filtered_next_level'])
            self._context.transition_to(newState)
            response['selection_noted'] = True
            return response

        def query_partial_string(self, partial_string:str) -> list[tuple[str, int]]:
            ''' query the db for the partial string and return the list of strings which match the partial string along with count'''

            # Old style ORM querying:
            # list_of_matches = list()  # effectively clears previous results
            # activity_records = self._context.session.query(s.ActvtyRec).filter(s.ActvtyRec.a_done.like('%' + partial_string + '%'))
            # results = activity_records.query(s.ActvtyRec.a_done, func.count(s.ActvtyRec.a_done).label("count")).group_by(s.ActvtyRec.a_done).all()
            # results = (
            #     self._context.session.query(s.ActvtyRec.a_done, func.count(s.ActvtyRec.a_done).label("count"))
            #     .filter(s.ActvtyRec.a_done.like(f'%{partial_string}%'))
            #     .group_by(s.ActvtyRec.a_done)
            #     .all()
            # )
            qry_stmt = select(s.ActvtyRec).where(s.ActvtyRec.a_done.like('%' + partial_string + '%'))
            activity_records = self._context.session.execute(qry_stmt)
            count_qry_stmt = (select(s.ActvtyRec.a_done, func.count(s.ActvtyRec.a_done).label("count"))
                                     .where(s.ActvtyRec.a_done.like('%' + partial_string + '%'))
                                     .group_by(s.ActvtyRec.a_done)
                                     .order_by(desc("count"), "a_done")
            )
            counted_activity_records = self._context.session.execute(count_qry_stmt)
            list_of_matches = [(activity_match, count) for activity_match, count in counted_activity_records]
            return list_of_matches
            # list_of_matches = [(result.a_done, result.count) for result in results]
            # return list_of_matches
            # counted_activity_records = self._context.session.query(s.ActvtyRec.a_done, func.count('*').label('act_name_count')) \
            #                                 .filter(s.ActvtyRec.a_done.like('%' + partial_string + '%'))
            # # get distinct results : eg `select a_done, count(a_done) from act_recs where a_done like '%handla%' group by a_done;`
            # # extended_query = activity_query.join(s.ProjectPunchin, s.ActvtyRec.a_id == s.ProjectPunchin.a_id)
            # # results = extended_query.join(s.ProjectPunchin, s.ActvtyRec.a_id == s.ProjectPunchin.a_id)
            # if activity_records.count() != 0:
            #     _subrecords = _subrecords.distinct().order_by(s.ActvtyRec.a_done.asc())
            # subtree[_record.project] = [_r.a_done for _r in _subrecords]

            # for _result in results.distinct():  # fill dict with count of each distinct result
            #     distinct_stats[_result[0]] = results.filter(column_obj == _result[0]).count()  # since distinct returns 1-item tuple : eg (queryresult, )
            # return []

class ConfirmPunchin(ChooseState):
        def __init__(self, context:Optional[Context] = None, user_level : UserIs = UserIs.DONE,
                        prev_user_level : Optional[UserIs] = None, prev_choice_info : dict[str,Any]|None = None,
                        existing_choices : list|None = None) -> None:
            self._context: Optional[Context] = context
            self._user_level: UserIs = user_level
            self._prev_user_level: Optional[UserIs] = prev_user_level
            self._prev_choice_info: dict[str,Any]|None = prev_choice_info
            self.input_validation: dict = {}
            self._existing_choices: Optional[list[str]] = existing_choices

        def subtree_info(self) -> dict:
            return dict()

        def prompt_to_choose(self) -> list[PromptDict]:
            greeting:str = f'Please confirm linking of activity {""} with project {""}: ([y]/n)'
            extra_info:dict[str,list] = {}
            choices = []
            return [{'field_name':'punchin', 'greeting':greeting, 'extra_info':extra_info,
                    'choices':choices, 'validation_method':Validator.is_yes_no}]
            #TODO : confirm to commit punchin

        def commit_selection(self, chosen_item: dict, item_is_from_list:bool = False) -> CommitResponse:
            response: CommitResponse = {'selection_noted':False, 'new_commit': False, 'filtered_next_level': []}
            # if Parser.parse_defaultyes_no(chosen_item['punchin']):
            # commit punchin
            record_: s.ProjectPunchin = s.ProjectPunchin(a_id = self._prev_choice_info['a_id'], project = self._prev_choice_info['project'])
            self._context.session.add(record_)
            self._context.session.commit()
            response['new_commit'] = True
            # TODO get details of commmit including record id
            response['filtered_next_level'] = []
            # update the state:
            newState = CleanSlate(self._context, user_level=UserIs.DONE, prev_user_level=None, prev_choice_info={})
            self._context.transition_to(newState)
            response['selection_noted'] = True
            return response

class CleanSlate(ChooseState):
        def __init__(self, context:Optional[Context] = None, user_level : UserIs = UserIs.DONE,
                        prev_user_level : Optional[UserIs] = None, prev_choice_info : dict[str,Any]|None = None,
                        existing_choices : list|None = None) -> None:
            self._context: Optional[Context] = context
            self._user_level: UserIs = user_level
            self._prev_user_level: Optional[UserIs] = prev_user_level
            self._prev_choice_info: dict[str,Any]|None = prev_choice_info
            self.input_validation: dict = {}
            self._existing_choices: Optional[list[str]] = existing_choices

        def subtree_info(self) -> dict:
            return dict()

        def prompt_to_choose(self) -> list[PromptDict]:
            greeting:str = '\nWould you like to punch in an activity (top-down)? ([y]/n)'
            extra_info:dict[str,list] = {}
            choices = []
            return [{'field_name':'proceed', 'greeting':greeting, 'extra_info':extra_info,
                    'choices':choices, 'validation_method':Validator.is_yes_no}]

        def commit_selection(self, chosen_item: dict, item_is_from_list:bool = False) -> CommitResponse:
            response: CommitResponse = {'selection_noted':False, 'new_commit': False, 'filtered_next_level': []}
            if Parser.parse_yes_defaultno(chosen_item['punchin']):
                newState = ChooseActivity(self._context, user_level=UserIs.CHOOSE_CATEGORY, prev_user_level=None, prev_choice_info={})
                self._context.transition_to(newState)
                response['selection_noted'] = True
            return response