# for UI completion
import myutil as u

class TerminalView:
    def show(self, quote):
        print(f'{quote}')

    def error(self, msg):
        print(f'Error: {msg}')

    def select_choice(self, prompts:list[tuple], completing_choices: list[str]|None= None) -> dict:
        ''' Prompts user to make a choice based on the (field to be filled in, prompt) tuple in the list
        '''
        user_choices: dict = dict()
        for _prompt, _msg in prompts:
            #! TODO : add validation for each prompt
            if completing_choices is not None:
                u.readline.set_completer(u.MyCompleter(completing_choices).complete)
            user_choices[_prompt] = input(_msg)
        return user_choices
