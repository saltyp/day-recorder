from enum import Enum
from  typing import Protocol, Any, Optional
import schema as s
from dateutil.parser import parse
import datetime as dt
# for type-hints
from sqlalchemy.orm import Session
# for UI completion
import myutil as u
class UserIs(Enum):
    ''' state can be which table you are looking to populate as well as in what part of the CRUD cycle you are in '''
    START = 0
    CHOOSE_CATEGORY = 1
    CHOOSE_PROJTYPE = 2
    CHOOSE_PROJ = 3
    CHOOSE_ACTY = 4
    CHOOSE_START = 5
    CHOOSE_END = 6
    DEFINE_COMMENTS = 7
    CONFIRM = 8
    DONE = 9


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
    _prev_choice_made: Optional[str]  #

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
    def prev_choice_made(self) -> Optional[str]:
        return self._prev_choice_made

    @prev_choice_made.setter
    def prev_choice_made(self, prev_choice_made: Optional[str]) -> None:
        self._prev_choice_made = prev_choice_made

    def commit_selection(self, chosen_item: dict, item_is_from_list:bool=False) -> dict:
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

    def prompt_to_choose(self) -> list[dict]:
        """method which will
        - return the prompt to the user to choose from the next level of choices available to the user
        Args:
        Returns: a list of dict, where each item in the list is a dict with the {'greeting',
                    'extra_info' to display to user, 'validation_method' method to validate info,
                    possible 'choices' to choose from (if any) }

        Raises:
        """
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

    def prompt_to_choose(self) -> list[dict]:
        return self._user_state.prompt_to_choose()

    def validate_user_choice(self, user_choices: list) -> bool:
        # return self._user_state.validate
        pass

    def commit_selection(self, choice: dict, item_is_from_list:bool = False) -> dict:
        '''
        '''
        # while True:
        choice_commited:dict = self._user_state.commit_selection(choice, item_is_from_list = item_is_from_list)
            # if not choice_commited:
            #     #! TODO : to be added with error handling & reprompting
            #     break
            # # controller in MVC should now query for next UserIs
            # break
        return choice_commited

    def subtree_info(self) -> dict[str,list]:
        return self._user_state.subtree_info()


class TerminalView:
    def show(self, quote):
        print(f'{quote}')

    def error(self, msg):
        print(f'Error: {msg}')

    def select_choice(self, prompts:list[str], choices: list[str]) -> dict:
        user_choices: dict = dict()
        for _prompt in prompts:
            #! TODO : add validation for each prompt
            u.readline.set_completer(u.MyCompleter(choices).complete)
            user_choices[_prompt] = input(_prompt)
        return user_choices


class Validation:
    @staticmethod
    def is_valid_string(input_string:str) -> bool:
        ''' check if input is a string and not empty '''
        return isinstance(input_string, str) and len(input_string) > 0

    @staticmethod
    def is_valid_date(input_date:str) -> bool:
        ''' if input is a valid date, which can then be passed to parse it, returns True
         If not valid as ValueError raised, then False is returned '''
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
            return False
class Parser:
    @staticmethod
    def parse_date(date_str, return_none=False):
        if date_str != '':
            return parse(date_str).date()
        else:
            if return_none:
                return None
            else:
                return dt.datetime.now().date()

    @staticmethod
    def parse_time(time_str: str):
        if time_str != '':
            return parse(time_str).time()
        else:
            return dt.datetime.now().time()

class TerminalController:
    def __init__(self, db_url: str = 'sqlite:///:memory:') -> None:
        ''' Controller in the MVC architecture
        Intitializes the DataAccessLayer, the Context and the View
        The starting state is ChooseCategory
        '''
        self.model: Context = Context(ChooseCategory(), db_url)  #! TODO : ? should this be another state like None or ChooseStart
        self.view:TerminalView = TerminalView()

    def run(self):
        valid_input:bool = False
        # while not valid_input:
        # prompt to choose what activity to do : enter record or collapse records
        # if entering records:;
        #? assume that user is starting entering from top-level category
        # create context and state
        user_state = ChooseCategory(self.model, user_level = UserIs.CHOOSE_CATEGORY, prev_user_level = None, prev_choice_made = None)
        self.model.transition_to(user_state)
        while True:
            prompt_info = self.model.prompt_to_choose()
            for _prompt in prompt_info:
                self.view.show(_prompt['greeting'])
                for _key, _value in _prompt['extra_info'].items():
                    self.view.show(f'{_key} : {_value}')
                user_choice: dict = self.view.select_choice(['Please enter your choice:  '], choices = _prompt['choices'])
                commmit_response = self.model.commit_selection(user_choice, item_is_from_list=False)
                if commmit_response['chosen']:
                    self.view.show('Choice committed!')
                    if self.model._user_state.user_level == UserIs.DONE:
                        break
                else:
                    self.view.error('Choice not committed! Please retry')

class ChooseCategory(ChooseState):
    '''State for choosing a category'''
    def __init__(self, context: Optional[Context] = None,
                    user_level: UserIs = UserIs.CHOOSE_CATEGORY, prev_user_level: Optional[UserIs] = None,
                    prev_choice_made: Optional[str] = None) -> None:
        self._context: Optional[Context] = context
        self._user_level: UserIs = user_level
        self._prev_user_level: Optional[UserIs] = prev_user_level
        self._prev_choice_made: Optional[str] = prev_choice_made

    def subtree_info(self) -> dict[str,list]:
        subtree:dict = dict()
        queried : Any = self._context.session.query(s.Category)
        for _record in queried:
            _subrecords  = self._context.session.query(s.Categorization).filter(s.Categorization.category == _record.category)
            subtree[_record.category] = [_r.proj_type for _r in _subrecords]
        return subtree

    def commit_selection(self, chosen_item: dict, item_is_from_list:bool = False) -> dict:
        # replace with own handler
        if not item_is_from_list:
            count: int = (
                self._context.session.query(s.Category)
                .filter(s.Category.category == chosen_item["item_name"])
                .count()
            )
            if count == 0:  # new item
                self._context.session.add(s.Category(category=chosen_item['item_name']))
                self._context.session.commit()
        # update the state:
        newState = ChooseProjType(context = self._context, user_level = UserIs.CHOOSE_PROJTYPE, prev_user_level = self._user_level, prev_choice_made = chosen_item['item_name'])
        self._context.transition_to(newState)
        # get next display info

        if item_is_from_list:
            next_level_subtree: dict = self.subtree_info()
        else:
            next_level_subtree = dict()
        return {'committed':True,
                'filtered_next_level': next_level_subtree
        }

    def prompt_to_choose(self) -> list[dict]:
        greeting:str = f'Please choose a {"category"} from the list below, or enter a new category:'
        extra_info:dict[str,list] = self.subtree_info()
        choices = [key for key in extra_info.keys()]
        return [{'greeting':greeting, 'extra_info':extra_info, 'choices':choices, 'validation_method':Validation.is_valid_string}]


class ChooseProjType(ChooseState):
    '''State for choosing a project type'''
    def __init__(self, context:Optional[Context] = None, user_level : UserIs = UserIs.DONE, prev_user_level : Optional[UserIs] = None, prev_choice_made : Optional[str] = None) -> None:
        self._context: Optional[Context] = context
        self._user_level: UserIs = user_level
        self._prev_user_level: Optional[UserIs] = prev_user_level
        self._prev_choice_made: Optional[str] = prev_choice_made

    def subtree_info(self) -> dict:
        # get next display info
        subtree:dict = dict()
        queried : Any = self._context.session.query(s.Categorization)
        if self.prev_choice_made is not None:
            queried = queried.filter(s.Categorization.category == self.prev_choice_made)
        for _record in queried:
            _subrecords  = self._context.session.query(s.Project).filter(s.Project.proj_type == _record.proj_type)
            subtree[_record.proj_type] = [_r.project for _r in _subrecords]
        return subtree

    def commit_selection(self, chosen_item: dict, item_is_from_list:bool = False) -> dict:
        # replace with own handler
        if not item_is_from_list:
            count: int = self._context.session.query(s.Categorization).filter(s.Categorization.proj_type == chosen_item['item_name']).count()
            if count == 0:  # new item
                self._context.session.add(s.Categorization(category=self.prev_choice_made, proj_type=chosen_item['item_name']))
                self._context.session.commit()
        newState = ChooseProject(self._context, user_level = UserIs.CHOOSE_PROJ, prev_user_level = self._user_level, prev_choice_made = chosen_item['item_name'])
        self._context.transition_to(newState)
        # get next display info
        if item_is_from_list:
            next_level_subtree: dict = self.subtree_info()
        else:
            next_level_subtree = dict()
        return {'committed':True,
                'filtered_next_level': next_level_subtree
        }

    def prompt_to_choose(self) -> list[dict]:
        greeting:str = f'Please choose a {"proj_type"} from the list below, or enter a new category:'
        extra_info:dict[str,list] = self.subtree_info()
        return [{'greeting':greeting, 'extra_info':extra_info, 'validation_method':Validation.is_valid_string}]


class ChooseProject(ChooseState):
    '''State for choosing a project'''
    def __init__(self, context:Optional[Context] = None, user_level : UserIs = UserIs.DONE, prev_user_level : Optional[UserIs] = None, prev_choice_made : Optional[str] = None) -> None:
        self._context: Optional[Context] = context
        self._user_level: UserIs = user_level
        self._prev_user_level: Optional[UserIs] = prev_user_level
        self._prev_choice_made: Optional[str] = prev_choice_made

    def subtree_info(self) -> dict:
        ''' get next display info for chosen_item = Project. Will need to list act_recs for the project, by querying the project_steps table
        and using a join using that table on both the project_steps and act_recs tables :
        ActvtyRec.a_done where ProjectPunchIn.project = project and ActvtyRec whose ActvtyRec.a_id = ProjectPunchIn.a_id '''
        subtree:dict = dict()
        queried : Any = self._context.session.query(s.Project)
        if self.prev_choice_made is not None:
            queried = queried.filter(s.Project.proj_type == self.prev_choice_made)
        for _record in queried:
            _subrecords = (
                self._context.session.query(s.ActvtyRec)
                .join(s.ProjectPunchin, s.ActvtyRec.a_id == s.ProjectPunchin.a_id)
                .filter(s.ProjectPunchin.project == _record.project)
            )
            if _subrecords.count() != 0:
                _subrecords = _subrecords.order_by(s.ActvtyRec.a_done.asc())
            subtree[_record.project] = [_r.a_done for _r in _subrecords]
        return subtree

    def commit_selection(self, chosen_item: dict, item_is_from_list:bool = False) -> dict:
        # replace with own handler
        if not item_is_from_list:
            count: int = self._context.session.query(s.Project).filter(s.Project.project == chosen_item['item_name']).count()
            if count == 0:  # new item
                self._context.session.add(s.Project(proj_type=self.prev_choice_made, project=chosen_item['item_name']))
                self._context.session.commit()
        # update the state:
        newState = ChooseActivity(self._context, user_level = UserIs.CHOOSE_ACTY, prev_user_level = self._user_level, prev_choice_made = chosen_item['item_name'])
        self._context.transition_to(newState)
        # get next display info
        if item_is_from_list:
            next_level_subtree: dict = self.subtree_info()
        else:
            next_level_subtree = dict()
        return {'committed':True,
                'filtered_next_level': next_level_subtree
        }

    def prompt_to_choose(self) -> list[dict]:
        greeting:str = f'Please choose a {"project"} from the list below, or enter a new category:'
        extra_info:dict[str,list] = self.subtree_info()
        return [{'greeting':greeting, 'extra_info':extra_info, 'validation_method':Validation.is_valid_string}]


class ChooseActivity(ChooseState):
        def __init__(self, context:Optional[Context] = None, user_level : UserIs = UserIs.DONE, prev_user_level : Optional[UserIs] = None, prev_choice_made : Optional[str] = None) -> None:
            self._context: Optional[Context] = context
            self._user_level: UserIs = user_level
            self._prev_user_level: Optional[UserIs] = prev_user_level
            self._prev_choice_made: Optional[str] = prev_choice_made

        def subtree_info(self) -> dict:
            raise NotImplementedError

        def commit_selection(self, chosen_item: dict, item_is_from_list:bool = False) -> dict:
            raise NotImplementedError

        def prompt_to_choose(self) -> list[dict]:
            greeting:str = f'Please choose a {"project type"} from the list below, or enter a new category:'
            #! greetings and prompts should be a list of dict for each item of response : eg start date, start time, end date, end time, comments
            return [{'greeting':greeting, 'validation_method':Validation.is_valid_string}]


if __name__ == '__main__':
    app = TerminalController(db_url = 'sqlite:///day_record.db')
    app.run()
