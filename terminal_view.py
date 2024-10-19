#TODO: refactor as a singleton pattern given only one screen

# for UI completion
import myutil as u

class SingletonMeta(type):
    """
    The Singleton class can be implemented in different ways in Python. Some
    possible methods include: base class, decorator, metaclass. We will use the
    metaclass because it is best suited for this purpose.
    """

    _instances = dict()

    def __call__(cls, *args, **kwargs):
        """
        Possible changes to the value of the `__init__` argument do not affect
        the returned instance.
        """
        if cls not in cls._instances:
            instance = super().__call__(*args, **kwargs)
            cls._instances[cls] = instance
        return cls._instances[cls]


class TerminalView(metaclass=SingletonMeta):

    SHORT_KEYS = {"?" : "help", "q" : "quit", "a" : "abort", "l" : "list"}

    @classmethod
    def show_shortkey_letters(cls):
        for k in cls.SHORT_KEYS.keys():
            print(f'{k}', end=' ')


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
