from terminal_view import TerminalView
from model import Context, ChooseCategory, UserIs, PromptDict
# for type-hints
from sqlalchemy.orm import Session
from typing import TypedDict

### CONSTANTS ##########
NO_IN_LIST_TO_SHOW = 5
FIRST_ITEM_W = 15
########################

class TerminalControllerRecord:
    def __init__(self, db_url: str = 'sqlite:///:memory:', session: Session|None = None) -> None:
        ''' Controller in the MVC architecture
        Intitializes the DataAccessLayer, the Context and the View
        The starting state is ChooseCategory
        Attributes:
            model: Context : the model in the MVC architecture
            view: TerminalView : the view in the MVC architecture
        '''
        assert db_url is not None or session is not None, 'Either db_url or session must be passed in'
        if session is not None:
            self.model: Context = Context(ChooseCategory(), session=session)  #? should this be another state like None or ChooseStart
        else:
            self.model: Context = Context(ChooseCategory(), db_url=db_url)  #? should this be another state like None or ChooseStart
        self.view:TerminalView = TerminalView()
        self.view.short_keys = {"?" : "help", "q" : "quit"} # defines possible standard extra actions

    def update_short_keys(self, addl_options: dict[str,str]) -> None:
        current_options = self.view.short_keys
        current_options.update(addl_options)
        self.view.short_keys = current_options

    def reset_short_keys(self) -> None:
        self.view.short_keys = {"?" : "help", "q" : "quit"}

    def pretty_format_dict(self, dict_to_be_formatted:dict[str,list[str]])->str:
        ''' prints the dict in a column aligned way'''
        keys_ = sorted(dict_to_be_formatted.keys())
        return_string: str = ''
        for _key in keys_:
            return_string += _key +':' + (' '*(FIRST_ITEM_W-len(_key)))
            for i,_value in enumerate(dict_to_be_formatted[_key]):
                if i > NO_IN_LIST_TO_SHOW:
                    break
                return_string += _value + ', '
            return_string += '\n'
        return return_string

    def run(self):
        valid_input:bool = False
        # ? assume that user is starting entering from top-level category
        _user_response:str = ''
        while True:
            welcome_str = "Would you like to punch in an activity (top-down)? (y/[Enter to exit])"
            _chosen_task= self.view.select_choice(f'{welcome_str}')
            if _chosen_task == '':
                break
            else:
                #! make the below consistent with the ivar :  preferable to use ivar instead of hardcoding in state here
                user_state = ChooseCategory(self.model, user_level = UserIs.CHOOSE_CATEGORY, prev_user_level = None, prev_choice_info = None)
                self.model.transition_to(user_state)
                while True:
                    prompt_info: list[PromptDict] = self.model.prompt_to_choose()
                    user_choice: dict[str,str] = {}  # dict to hold all the fields to be commited
                    item_is_from_choices:bool = False
                    for _prompt in prompt_info:
                        while True:  # for relooping
                            self.view.show(_prompt['greeting'])
                            if _prompt['choices']:
                                self.update_short_keys({ 'l' : 'list'})
                            _user_response = self.view.select_choice(
                                "",
                                completing_choices=_prompt["choices"],
                                show_shortkeys = True if self.view.short_keys else False,
                            )
                            if _user_response in _prompt:
                                item_is_from_choices = True
                            # TODO: refactor this to make this an object, instead of loads of if/else statements
                            if _user_response in self.view.short_keys.keys():
                                if _user_response == 'q':  # break
                                    break
                                if _user_response == 'l':  # show and reloop
                                    if _prompt['extra_info'] is not None:
                                        self.view.show(self.pretty_format_dict(_prompt['extra_info']))
                                    else:
                                        self.view.show('No extra info to show')
                                    continue
                                if _user_response == '?':  # show and reloop
                                    self.view.show(self.view.show_shortkeys)
                                    continue
                            if _prompt['validation_method'] is not None:
                                while not _prompt['validation_method'](_user_response):
                                    _user_response= self.view.select_choice('Invalid response (format/value). Please re-enter:', completing_choices = _prompt['choices'])
                            user_choice[_prompt['field_name']] = _user_response
                            self.reset_short_keys()
                            break  # if come this far, then no need to reloop : break out of the while True loop
                        if _user_response == 'q':
                            break
                    if _user_response == 'q':  # break out of for loop as relooping, otherwise commit response
                        break
                    commmit_response = self.model.commit_selection(user_choice, item_is_from_list=item_is_from_choices)
                    if commmit_response['new_commit']:
                        self.view.show('New record committed...')
                    else:
                        if commmit_response['selection_noted']:
                            self.view.show('Selection noted, no new commit as already exists..')
                        else:
                            self.view.error('Choice not committed! Please retry')
                    # self.view.show('\n')  # show a blank line
                    # allows breaking out
                    if self.model._user_state.user_level == UserIs.DONE:
                        break

class TerminalControllerCleanup:
    pass

class MainController:
        ''' Provides main entry into the application.
        '''
        std_prompt = "Please choose the integer corresponding to task to perform (or Enter to exit): >> "
        std_farewell = "Bye-bye!"

        def __init__(self, db_url: str = 'sqlite:///:memory:', session:Session|None = None) -> None:
            ''' Controller in the MVC architecture
            Intitializes the DataAccessLayer, the Context and the View
            The starting state is ChooseCategory
            '''
            assert db_url is not None or session is not None, 'Either db_url or session must be passed in'

            self.model: Context|None = None
            self.view:TerminalView = TerminalView()
            self.controller_for_chosen_task = None
            self.db_url = db_url
            self.session = session

        def run(self):
            """prompt user to choose which task to do,  """
            task_choices = ["Record activity", "Collapse activity"]
            controller_choices = [TerminalControllerRecord, TerminalControllerCleanup]

            while True:
                welcome_str = "What would you like to do? (Enter to exit)"
                for i, t in enumerate(task_choices):
                    self.view.show("{}. {}".format(i + 1, t))
                chosen_task = self.view.select_choice(welcome_str)
                if chosen_task == '':
                    break
                else:
                    choice_int = int(chosen_task)
                    #TODO : figure out best place in code to connect to db with self.db_url or self.session
                    if self.session is not None:
                        self.controller_for_chosen_task = controller_choices[choice_int-1](session = self.session)
                    else:
                        self.controller_for_chosen_task = controller_choices[choice_int-1](db_url = self.db_url)
                    self.controller_for_chosen_task.run()
                self.view.show("")
            self.view.show(self.std_farewell)


if __name__ == '__main__':
    app = MainController(db_url = 'sqlite:///day_record.db')
    app.run()
