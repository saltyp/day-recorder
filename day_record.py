from dateutil.parser import parse
import datetime as dt

# ======== INTERACTION UTILS =======================================================================
import readline
import rlcompleter
if 'libedit' in readline.__doc__:
    readline.parse_and_bind("bind ^I rl_complete")
else:
    readline.parse_and_bind("tab: complete")


class MyCompleter(object):  # Custom completer
    """
    usage : readline.set_completer(MyCompleter(_obj_names).complete)
            _obj_name = input("Add a(nother) {} from {} : >>  ".format(orm_class, _obj_names))
    """
    def __init__(self, options):
        self.options = sorted(options)

    def complete(self, text, state):
        if state == 0:  # on first trigger, build possible matches
            if text:  # cache matches (entries that start with entered text)
                self.mymatches = [s for s in self.options
                                  if s and s.lower().startswith(text.lower())]
            else:  # no text entered, all matches possible
                self.mymatches = self.options[:]
        # return match indexed by state
        try:
            # print("state: ", state, "; text: ", text)
            return self.mymatches[state]
        except IndexError:
            return None


# ===================================================================================================

def record_activity(session):
    """
    
    Record activity : allows entering some activity, & then returns matching entries in that db
    Records time spent in activity, given start time and end Time
    """
    pass
    # create a readline object from X number of chars entered
    # query (select ... where .. like ...) this short string
    # from query, create a readline object



