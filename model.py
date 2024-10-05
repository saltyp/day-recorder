from enum import Enum
from  typing import Protocol, Any, Optional
import schema as s

# for type-hints
from sqlalchemy.orm import Session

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

    #! TODO : implement getters/setters for the above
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

    def make_selection(self, chosen_item: dict, item_is_from_list:bool=False) -> dict:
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

    def subtree_info(self, chosen_item: Optional[dict]) -> dict:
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
            #! TODO: get rid of chosen_item parg as this is handled by prev_choice_made
            '''
        raise NotImplementedError


class ChooseHandler(Protocol):
    _next_handler: Any  # the next ChooseHandler object

    def setNext(self, next_handler: Any) -> None:
        raise NotImplementedError

    def handle(self, choice: str) -> None:
        raise NotImplementedError


class Context:
    '''class which acts as Model in the MVC architecture'''
    def __init__(self, session: Any, state: ChooseState) -> None:
        self._user_state : ChooseState = state
        self.session: Session = session
        self._user_state.context = self  # backreference the context for the state

    def transition_to(self, newState: ChooseState) -> None:
        self._user_state = newState

    def prompt_info(self) -> dict:
        pass
        # return self._user_state.info()

    def make_selection(self, choice: dict, item_is_from_list:bool = False) -> dict:
        '''
        '''
        # while True:
        choice_commited:dict = self._user_state.make_selection(choice, item_is_from_list = item_is_from_list)
            # if not choice_commited:
            #     #! TODO : to be added with error handling & reprompting
            #     break
            # # controller in MVC should now query for next UserIs
            # break
        return choice_commited

    def subtree_info(self, chosen_item: Optional[dict]) -> dict:
        return self._user_state.subtree_info(chosen_item)


class TerminalView:

    def show(self, quote):
        print(f'{quote}')

    def error(self, msg):
        print(f'Error: {msg}')

    def select_choice(self, prompt1:str, info:str):
        return input('Which quote number would you like to see? ')


class TerminalController:

    def __init__(self) -> None:
        self.dal = s.DataAccessLayer()
        self.session = self.setup_db()
        self.model: Context = Context(self.session,
                                      ChooseCategory())  #! TODO : this shold be ChooseStart
        self.view:TerminalView = TerminalView()

    def setup_db(self, db_url: str = 'sqlite:///:memory:') -> None:
        dal = s.DataAccessLayer(db_url)
        dal.connect()
        dal.create_session()
        self.session =  dal.session

    def run(self):
        valid_input:bool = False
        # while not valid_input:
        # prompt to choose what activity to do : enter record or collapse records
        # if entering records:;
        #? assume that user is starting entering from top-level category
        # create context and state
        self.model._user_state = ChooseCategory()
        # ...
        chosen_category = 'Hushallsskotsel'  #! MOCK
        response_1 = self.model.make_selection(chosen_category, item_is_from_list=False)

        # show info of what categories imply by calling context.info()
        # prompt to choose one or enter new one
        # after validation & recording, repeat by
        # showing info of next category, prompt to choose one or enter new one
        pass


class ChooseCategory(ChooseState):
    '''State for choosing a category'''
    def __init__(self, context:Optional[Context] = None, user_level : UserIs = UserIs.CHOOSE_CATEGORY, prev_user_level : Optional[UserIs] = None, prev_choice_made : Optional[str] = None) -> None:
        self._context: Optional[Context] = context
        self._user_level: UserIs = user_level
        self._prev_user_level: Optional[UserIs] = prev_user_level
        self._prev_choice_made: Optional[str] = prev_choice_made

    def subtree_info(self, chosen_item: Optional[dict]) -> dict:
        subtree:dict = dict()
        queried : Any = self._context.session.query(s.Category)
        if chosen_item is not None:
            queried = queried.filter(s.Category.category == chosen_item['item_name'])
        for _record in queried:
            _subrecords  = self._context.session.query(s.Categorization).filter(s.Categorization.category == _record.category)
            subtree[_record.category] = [_r.proj_type for _r in _subrecords]
        return subtree

    def make_selection(self, chosen_item: dict, item_is_from_list:bool = False) -> dict:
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
            next_level_subtree: dict = self.subtree_info(chosen_item['item_name'])
        else:
            next_level_subtree = dict()
        return {'chosen':True,
                'filtered_next_level': next_level_subtree
        }


class ChooseProjType(ChooseState):
    '''State for choosing a project type'''
    def __init__(self, context:Optional[Context] = None, user_level : UserIs = UserIs.DONE, prev_user_level : Optional[UserIs] = None, prev_choice_made : Optional[str] = None) -> None:
        self._context: Optional[Context] = context
        self._user_level: UserIs = user_level
        self._prev_user_level: Optional[UserIs] = prev_user_level
        self._prev_choice_made: Optional[str] = prev_choice_made

    def subtree_info(self, chosen_item: Optional[dict]) -> dict:
        # get next display info
        subtree:dict = dict()
        queried : Any = self._context.session.query(s.Categorization)
        if self.prev_choice_made is not None:
            queried = queried.filter(s.Categorization.category == self.prev_choice_made)
        for _record in queried:
            _subrecords  = self._context.session.query(s.Project).filter(s.Project.proj_type == _record.proj_type)
            subtree[_record.proj_type] = [_r.project for _r in _subrecords]
        return subtree

    def make_selection(self, chosen_item: dict, item_is_from_list:bool = False) -> dict:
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
            next_level_subtree: dict = self.subtree_info(chosen_item['item_name'])
        else:
            next_level_subtree = dict()
        return {'chosen':True,
                'filtered_next_level': next_level_subtree
        }


class ChooseProject(ChooseState):
    '''State for choosing a project'''
    def __init__(self, context:Optional[Context] = None, user_level : UserIs = UserIs.DONE, prev_user_level : Optional[UserIs] = None, prev_choice_made : Optional[str] = None) -> None:
        self._context: Optional[Context] = context
        self._user_level: UserIs = user_level
        self._prev_user_level: Optional[UserIs] = prev_user_level
        self._prev_choice_made: Optional[str] = prev_choice_made

    def subtree_info(self, chosen_item: Optional[dict]) -> dict:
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

    def make_selection(self, chosen_item: dict, item_is_from_list:bool = False) -> dict:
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
            next_level_subtree: dict = self.subtree_info(chosen_item['item_name'])
        else:
            next_level_subtree = dict()
        return {'chosen':True,
                'filtered_next_level': next_level_subtree
        }


class ChooseActivity(ChooseState):
        def __init__(self, context:Optional[Context] = None, user_level : UserIs = UserIs.DONE, prev_user_level : Optional[UserIs] = None, prev_choice_made : Optional[str] = None) -> None:
            self._context: Optional[Context] = context
            self._user_level: UserIs = user_level
            self._prev_user_level: Optional[UserIs] = prev_user_level
            self._prev_choice_made: Optional[str] = prev_choice_made

        def subtree_info(self, chosen_item: Optional[dict]) -> dict:
            raise NotImplementedError

        def make_selection(self, chosen_item: dict, item_is_from_list:bool = False) -> dict:
            raise NotImplementedError
