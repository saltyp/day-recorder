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
def choose_date(return_none=False, greeting='Enter date: ([today]) >>>'):
    """
    Prompts user to enter dates , with prompt greeting found in dgreetings
    """
    def parse_date(date_str, return_none=False):
        if date_str != '':
            return parse(date_str).date()
        else:
            if return_none:
                return None
            else:
                return dt.datetime.now().date()
    d1 = input(greeting)
    return parse_date(d1, return_none=False)


def choose_time(return_none=False, greeting='Enter time: [now] >>>'):
    """
    Prompts user to enter time , with prompt greeting found in dgreetings
    """
    def parse_time(time_str, return_none=False):
        if time_str != '':
            return parse(time_str).time()
        else:
            if return_none:
                return None
            else:
                return dt.datetime.now().time()
    t1 = input(greeting)
    return parse_time(t1, return_none=False)


def choose_activity(session, greeting='Enter activity >>> '):
    pass
    # create a readline object from X number of chars entered
    # query (select ... where .. like ...) this short string
    # from query, create a readline object


def record_activity(session):
    """
    Record activity : allows entering some activity, & then returns matching entries in that db
    Records time spent in activity, given start time and end Time
    """
    pass
    d = choose_date()
    st = choose_time(greeting='Enter start time [now] (eg 22:39) >>> ')
    et = choose_time(greeting='Enter end time [now] (eg 22:39) >>> ')
    acty = choose_activity(session, greeting='Enter activity >>> ')

    print("debug: ",d,st,et,acty)


if __name__ == '__main__':
    record_activity(0)
