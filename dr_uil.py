"""
User interface for the dayrecorder application

usage interface : application logic layer (ALL) [base] class creates instance of UIO; then this is called to inform or readin.
The ALL is agnostic about what happens in UIL. It just sends message back and forth to UIO instance.

2 options:
(1) UIO just is overwritten

(2) UIL has a bunch of classes. Then you have UIO which inherits everything from classes.


"""


class CLI:
    """ a user interface object that informs the user of the application (eg prints to screen),
        as well as readsin info from user

    command-line UI
    """

    def inform(self, message_):
        print(message_)

    def readin(self, prompt_):
        return input(prompt_)


class UIO(CLI):
    """ a user interface object that informs the user of the application (eg prints to screen),
        as well as readsin info from user
    
    this is what is used by the ALL
    """
    pass
