"""
User interface for the dayrecorder application
"""


class UIO:
    """ a user interface object that informs the user of the application (eg prints to screen),
        as well as readsin info from user
    """

    """ command-line UI
    """

    def inform(self, message_):
        print(message_)

    def readin(self, prompt_):
        return input(prompt_)
