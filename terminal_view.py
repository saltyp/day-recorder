# for UI completion
import myutil as u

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
