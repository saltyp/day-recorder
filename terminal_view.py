#TODO: refactor as a singleton pattern given only one screen

# for UI completion
import myutil as u

class TerminalView:
    def show(self, quote):
        print(f'{quote}')

    def error(self, msg):
        print(f'Error: {msg}')

    def select_choice(self, prompt: str, completing_choices: list[str]|None= None) -> str:
        ''' Prompts user to make a choice based on the (field to be filled in, prompt) tuple in the list
        '''
        if completing_choices is not None:
            u.readline.set_completer(u.MyCompleter(completing_choices).complete)
            u.readline.set_completer_delims(' ')
        user_choice = input(prompt+': >> ')
        return user_choice
