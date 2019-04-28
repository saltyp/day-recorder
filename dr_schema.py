
# ==================================================================================================


from sqlalchemy import create_engine, Column, Integer, String, Date  # Text, Time
from sqlalchemy import ForeignKey, PrimaryKeyConstraint, UniqueConstraint, CheckConstraint, ForeignKeyConstraint, Index
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

import datetime as dt

# for working around sqlite problem with Time
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.types import TIME


@compiles(TIME, "sqlite")
def compile_time_sqlite(type_, compiler, **kw):
    return "TEXT"


# ============ CONSTANTS ================================================================
# connect to database
# engine = create_engine('sqlite:///day_record.db')
Base = declarative_base()


def loadSession(db_url, FK_on=False):
    # create session:
    is_sqlite = 'sqlite' in db_url
    try:
        engine = create_engine(db_url, pool_pre_ping=True)  # , echo=True)  # define location of (eventual or already existing) table
        # goes into database & adds classes tb created as new db tables. Does not overwrite existing tables :) ! Since I put it globally, it gets executed regardless if running this script as __main__ or not.
        Base.metadata.create_all(engine, checkfirst=True)
    except Exception as exc_:
        print("Error: (caught) : Exception encountered in trying to connnect to db! ")
        print(exc_)
    else:
        Session = sessionmaker(bind=engine)  # create a session class that binds to the
        session = Session()
        if FK_on and is_sqlite:
            session.execute('pragma foreign_keys=on')
        return session, engine


class ActvtyRec(Base):  # activity record
    """ describes activity done, most basic.
    """
    __tablename__ = 'act_recs'
    a_id = Column(Integer, primary_key=True)
    day = Column(Date, index=True)
    startt = Column(TIME, index=True)  # Time not supported by sqlite3; therefore need to convert to string from time if setting, from string to time if getting
    endt = Column(TIME)
    a_done = Column(String(40), ForeignKey('act_cats.a_done'), index=True)  # many-to-one
    comments = Column(String(50), default='NFI')

    __tableargs__ = (UniqueConstraint(day, startt, name='uniq_startt'),
                     UniqueConstraint(day, endt, name='uniq_endt'),
                     )

    def __repr__(self):
        return "<Activity record ('%s','%s','%s','%s','%s')>" % (self.day, self.startt, self.endt, self.a_done, self.comments)


class ActvtyCat(Base):  # an activity category
    __tablename__ = 'act_cats'
    # r_id = Column(Integer, primary_key=True)  # a unique activity id
    a_cat = Column(String(40), primary_key=True)
    a_done = Column(String(40))  # , index=True)
