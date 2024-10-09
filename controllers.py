from terminal_view import TerminalView
from model import Context, ChooseCategory, UserIs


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
                user_choice: dict = self.view.select_choice(['Please enter your choice:  '], choices = _prompt['choices'])
                commmit_response = self.model.commit_selection(user_choice, item_is_from_list=False)
                if commmit_response['chosen']:
                    self.view.show('Choice committed!')
                    if self.model._user_state.user_level == UserIs.DONE:
                        break
                else:
                    self.view.error('Choice not committed! Please retry')


if __name__ == '__main__':
    app = TerminalController(db_url = 'sqlite:///day_record.db')
    app.run()
