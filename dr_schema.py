
# ==================================================================================================

from sqlalchemy import create_engine
from sqlalchemy import Column, Integer, String, Date  # Text, Time
from sqlalchemy import ForeignKey, UniqueConstraint, ForeignKeyConstraint  # ,PrimaryKeyConstraint, CheckConstraint, ForeignKeyConstraint, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship #, declarative_base  # , backref
from sqlalchemy.ext.associationproxy import association_proxy  # to more easily work with 2y relationships (many-many)
from sqlalchemy.sql import text

import datetime as dt

# for working around sqlite problem with Time
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.types import TIME

# for trying to solve contextmanager
from sqlalchemy import event
# from sqlalchemy.engine import Engine
# from sqlite3 import Connection as SQLite3Connection
# from contextlib import contextmanager
from sqlalchemy.orm import validates


@compiles(TIME, "sqlite")
def compile_time_sqlite(type_, compiler, **kw):
    return "TEXT"

# import sqlalchemy.types as types
# from dateutil.parser import parse


# ============ CONSTANTS ================================================================
FK_ON = True  # turns on Foreign Key constraint if sqlite db
# connect to database
Base = declarative_base()
# FKLOOKUP = {'project_steps': ('project',('Project','project'))} #hack giving {table_with_fk : (col with fk constraint, (FKClass, FKcolumn))}
# ========================================================================================


class DataAccessLayer:
    """
    instead of using loadSession stand-alone function that returns session, engine; use this
    (advs: attributes can be easily added, and thereby much more easily accessed than returning arrays)
    Usage:
        dal = DataAccessLayer(db_url)
        dal.connect()
        dal.create_session()
        a_session = dal.session
    """

    def __init__(self, db_url='some conn string', FK_on=FK_ON):
        self.engine = None
        self.Session = None
        self.session = None
        self.db_url = db_url
        self.is_sqlite = 'sqlite' in db_url
        self.FK_on = FK_on

    def connect(self):
        """ creates a session which can then be accessed as the attribute of the instance
        """
        def _fk_pragma_on_connect(dbapi_con, con_record):  # added for sqlite FK dropping
            dbapi_con.execute('pragma foreign_keys=ON')

        try:
            self.engine = create_engine(self.db_url, pool_pre_ping=True)
            event.listen(self.engine, 'connect', _fk_pragma_on_connect)  # added for sqlite FK dropping
            Base.metadata.create_all(self.engine, checkfirst=True)
        except Exception as exc_:
            print("Error: (caught) : Exception encountered in trying to connnect to db! ")
            print(exc_)
        else:
            self.Session = sessionmaker(bind=self.engine)

    # @contextmanager
    def create_session(self):
        self.session = self.Session()
        if self.FK_on and self.is_sqlite:
            self.session.execute(text('PRAGMA foreign_keys=ON;'))

    # method to try to fix dropping of SQLite FK after first addn
    # @event.listens_for(Engine, "connect")
    # def _set_sqlite_pragma(self,dbapi_connection, connection_record):
    #     if isinstance(dbapi_connection, SQLite3Connection):
    #         cursor = dbapi_connection.cursor()
    #         cursor.execute("PRAGMA foreign_keys=ON;")
    #         cursor.close()


# === SCHEMA =======================================================================================

class ActvtyRec(Base):  # activity record
    """ describes activity done, most basic.
    """
    __tablename__ = 'act_recs'
    a_id = Column(Integer, primary_key=True)
    day = Column(Date, index=True)
    startt = Column(TIME, index=True)  # Time not supported by sqlite3; therefore need to convert to string from time if setting, from string to time if getting
    endt = Column(TIME)
    a_done = Column(String(40), index=True)  # many-to-one #ForeignKey('act_cats.a_done'),
    comments = Column(String(50), default='NFI')

    # many to many : each a_done (eg screw in a nail) can be related; returns [] if empty
    punchins = relationship('Project', secondary='project_steps', backref='project_punchins')

    __tableargs__ = (UniqueConstraint(day, startt, name='uniq_startt'),
                     UniqueConstraint(day, endt, name='uniq_endt'),
                     )

    project_names = association_proxy('punchins', 'project')  # works, since 2y table has a_id & 'project'

    def __init__(self, day=dt.datetime.now().date(), startt=dt.datetime.now().time(),
                 endt=dt.datetime.now().time(), a_done=None, comments=None):
        self.day = day
        self.startt = startt.replace(second=0, microsecond=0)
        self.endt = endt.replace(second=0, microsecond=0)
        self.a_done = a_done
        self.comments = comments

    @property
    def time_spent(self):
        """ Returns: a timedelta object representing duration of event
        """
        st = dt.datetime.combine(self.day, self.startt)
        en = dt.datetime.combine(self.day, self.endt)
        td = en - st
        if td.days < 0:  # time goes to next day
            td = dt.timedelta(days=0, seconds=td.seconds, microseconds=td.microseconds)
        return td

    def __repr__(self):
        return "<activity record ('%s','%s','%s','%s','%s')>" % (self.day, self.startt, self.endt, self.a_done, self.comments)


class ProjectPunchin(Base):
    """ many-to-many relationship btw activity done (eg code decorators) & project (eg learn js, or code dayrecorder)
    """
    __tablename__ = 'project_steps'
    r_id = Column(Integer, primary_key=True)
    a_id = Column(String(40), ForeignKey('act_recs.a_id'))
    project = Column(String(40), ForeignKey('projects.project'))

    def __repr__(self):
        return "<punchin ('%s','%s','%s')>" % (self.r_id, self.a_id, self.project)

    # @validates('project')
    # def validate_projectpunchin(self, key, projectname):
    #     if Project.query.filter(Project.project == projectname).first() is None:
    #         raise AssertionError(f'Punchin fk validation error: Project {projectname} not found in projects table')
    #     return projectname


class Project(Base):  # a project category
    __tablename__ = 'projects'
    project = Column(String(40), primary_key=True)
    proj_type = Column(String(40))

    __table_args__ = (ForeignKeyConstraint(['proj_type'], ['categorizations.proj_type'],
                                           name='fk_projects_categorizations',
                                           onupdate='CASCADE', ondelete='CASCADE'),)

    project_units = association_proxy('project_punchins', 'a_done')  # unsure that this will work as the 2y table has the primary kdy a_id, not a_done!

    def __init__(self, project=None, proj_type=None):
        self.project = project
        self.proj_type = proj_type

    def __repr__(self):
        return "<Project ('%s','%s')>" % (self.project, self.proj_type)


class Categorization(Base):  # a project category
    __tablename__ = 'categorizations'

    proj_type = Column(String(40), primary_key=True)
    category = Column(String(40))  # time category : kids, eating,

    __table_args__ = (ForeignKeyConstraint(['category'], ['categories.category'],
                                           name='fk_categorizations_categories',
                                           onupdate='CASCADE', ondelete='CASCADE'),)

    def __init__(self, proj_type=None, category=None):
        self.proj_type = proj_type
        self.category = category

    def __repr__(self):
        return "<Categorization ('%s','%s')>" % (self.proj_type, self.category)


class Category(Base):
    """ Category to naturally impose restricted top-level categories """
    __tablename__ = 'categories'
    category = Column(String(40), primary_key=True)

    def __init__(self, category=None):
        self.category = category

    def __repr__(self):
        return "<Category ('%s')>" % (self.category)


class QuickDiary(Base):
    """ Quick and dirty entries (eg when you cant be bothered to analy fill in an entry in the above tables"""
    __tablename__ = 'quickd'
    qid = Column(Integer, primary_key=True)
    day = Column(Date, index=True)
    comments = Column(String(200))


# ======== STARTERS ================================================================================


dal = DataAccessLayer()  # ? starting instance can be used by others (needs to have attributes modified)

if __name__ == '__main__':
    # mostly for test purposes, start a session :
    dal = DataAccessLayer('sqlite:///day_record.db')
    dal.connect()
    dal.create_session()
    session = dal.session
