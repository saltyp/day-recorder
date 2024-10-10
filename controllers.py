from terminal_view import TerminalView
from model import Context, ChooseCategory, UserIs


class TerminalControllerRecord:
    def __init__(self, db_url: str = 'sqlite:///:memory:') -> None:
        ''' Controller in the MVC architecture
        Intitializes the DataAccessLayer, the Context and the View
        The starting state is ChooseCategory
        '''
        self.model: Context = Context(ChooseCategory(), db_url)  #? should this be another state like None or ChooseStart
        self.view:TerminalView = TerminalView()

    def run(self):
        valid_input:bool = False
        # while not valid_input:
        # prompt to choose what activity to do : enter record or collapse records
        # if entering records:;
        # ? assume that user is starting entering from top-level category
        # create context and state
        user_state = ChooseCategory(self.model, user_level = UserIs.CHOOSE_CATEGORY, prev_user_level = None, prev_choice_made = None)
        self.model.transition_to(user_state)
        while True:
            prompt_info = self.model.prompt_to_choose()
            for _prompt in prompt_info:
                self.view.show(_prompt['greeting'])
                for _key, _value in _prompt['extra_info'].items():
                    self.view.show(f'{_key} : {_value}')
                user_choice: dict = self.view.select_choice([('item_name', 'Please enter your choice:  ')], completing_choices = _prompt['choices'])
                commmit_response = self.model.commit_selection(user_choice, item_is_from_list=False)
                if commmit_response['chosen']:
                    self.view.show('Choice committed!')
                    if self.model._user_state.user_level == UserIs.DONE:
                        break
                else:
                    self.view.error('Choice not committed! Please retry')

class TerminalControllerCleanup:
    pass

class MainController:
        ''' Provides main entry into the application.
        '''
        std_prompt = "\nPlease choose the integer corresponding to task to perform (or Enter to exit): >> "
        std_farewell = "Bye-bye!"

        def __init__(self, db_url: str = 'sqlite:///:memory:') -> None:
            ''' Controller in the MVC architecture
            Intitializes the DataAccessLayer, the Context and the View
            The starting state is ChooseCategory
            '''
            self.model: Context|None = None
            self.view:TerminalView = TerminalView()
            self.db_url = db_url

        def run(self):
            """prompt user to choose which task to do,  """
            task_choices = ["Record activity", "Collapse activity"]
            controller_choices = [TerminalControllerRecord, TerminalControllerCleanup]

            while True:
                welcome_str = "\nWhat would you like to do? (Enter to exit)"
                for i, t in enumerate(task_choices):
                    print("{}. {}".format(i + 1, t))
                choice = self.view.select_choice([('task',welcome_str)])
                if choice['task'] == '':
                    break
                else:
                    choice_int = int(choice['task'])
                    chosen_controller = controller_choices[choice_int-1](self.db_url)
                    chosen_controller.run()
                self.view.show("\n")
            self.view.show(self.std_farewell)


if __name__ == '__main__':
    app = MainController(db_url = 'sqlite:///day_record.db')
    app.run()
