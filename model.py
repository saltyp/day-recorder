from enum import Enum
from  typing import Protocol, Any, Optional
import schema as s

class UserIs(Enum):
    ''' state can be which table you are looking to populate as well as in what part of the CRUD cycle you are in '''
    CHOOSE_CATEGORY = 1
    CHOOSE_PROJTYPE = 2
    CHOOSE_PROJ = 3
    CHOOSE_ACTY = 4
    CHOOSE_START = 5
    CHOOSE_END = 6
    DEFINE_COMMENTS = 7
    CONFIRM = 8
    DONE = 9



class UserState(Protocol):
    '''Protocol for the State class
    where State describes where the user of the app "is" :
    - looking to do
    - has done
    - Context is the Model in the MVC architecture which si looking to do something, such as add a record to the db
    '''

    _context: Context
    _user_level: UserIs
    _prev_user_level: UserIs
    _prev_choice_made: Optional[str]  #

    #! TODO : implement getters/setters for the above

    def choose(self, chosen_item: str) -> None:
        raise NotImplementedError


class ChooseHandler(Protocol):
    _next_state: ChooseHandler

    def setNext(self, next_handler: ChooseHandler) -> None:
        raise NotImplementedError

    def handle(self, choice: str) -> None:
        raise NotImplementedError


class Context:
    '''class which acts as Model in the MVC architecture'''
    def __init__(self, session: Any, state: UserState) -> None:
        self._user_state : UserState = state
        self.session = session

    def choose(self, choice: str, item_is_from_list:bool = False) -> None:
        self._user_state.choose(choice, item_is_from_list = item_is_from_list)


class ChooseCategory(UserState):
    '''State for choosing a category'''
    def __init__(self, context: Context, user_level : UserIs = UserIs.DONE, prev_user_level : UserIs = UserIs.DONE, prev_choice_made : Optional[str] = None) -> None:
        self._context: Context = context
        self._user_level: UserIs = user_level
        self._prev_user_level:UserIs = prev_user_level
        self._prev_choice_made:Optional[str] = prev_choice_made

    def choose(self, chosen_item: str, item_is_from_list:bool = False) -> None:
        if self._user_level is UserIs.CHOOSE_CATEGORY:
            #! TODO : replace with own handler
            if not item_is_from_list:
                count = self._context.session.query(s.Category).filter(s.Category.category == chosen_item).count()
                if count == 0:  # new item
                    self._context.session.add(s.Category(category=chosen_item))
                    self._context.session.commit()
                    # update the state:
                    self._context._user_level = UserIs.CHOOSE_PROJ
                    return (True, )

        elif self._user_level is UserIs.CHOOSE_PROJTYPE:
            raise NotImplementedError
            # handler = ChooseTwoTupleRow(chosen_item, prev_attr_chosen=self._prev_choice_made)
        elif self._user_level is UserIs.CHOOSE_PROJ:
            raise NotImplementedError
        else:
            raise NotImplementedError
            #! TODO : assoc record handler

class HandlerChooseCategory(ChooseHandler):
    pass

class ChooseTwoTupleRow(ChooseHandler):
    pass

class CreateAssocRecord(ChooseHandler):
    pass


