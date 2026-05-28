# TODO: refactor as a singleton pattern given only one screen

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

    def __init__(self) -> None:
        ''''
        Attributes:
        __short_keys: dict[str,str] : defines possible extra actions eg {"?" : "help", "q" : "quit", "a" : "abort", "l" : "list"}
        '''
        self.__short_keys: dict[str,str] = {}

    @property
    def short_keys(self) -> dict[str,str]:
        return self.__short_keys

    @short_keys.setter
    def short_keys(self, short_keys: dict[str,str]) -> None:
        self.__short_keys = short_keys

    def shortkey_letters_string(self)-> str:
        sep: str = ","
        return '('+ sep.join([_k for _k in sorted(self.__short_keys.keys())]) +')'

    def show_shortkeys(self)-> str:
        sep:str = "\n"
        return sep.join([f'{_k} : {_exp}' for _k,_exp in self.__short_keys.items()])

    def show(self, quote):
        print(f'{quote}', end = '\n')

    def error(self, msg):
        print(f'Error: {msg}')

    def select_choice(self, prompt: str, completing_choices: list[str]|None= None, show_shortkeys= False) -> str:
        ''' Prompts user to make a choice based on the (field to be filled in, prompt) tuple in the list
        '''
        if completing_choices is not None:
            u.readline.set_completer(u.MyCompleter(completing_choices).complete)
            u.readline.set_completer_delims(' ')
        shortkey_options : str = self.shortkey_letters_string() if show_shortkeys else ''
        user_choice = input("\t..." + prompt + shortkey_options + ": >> ")
        # user_choice = input(prompt+': >> ')
        return user_choice
