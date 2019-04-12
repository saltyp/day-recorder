
# ==================================================================================================


from sqlalchemy import create_engine, Column, Integer, String, Date, Time
from sqlalchemy import ForeignKey, PrimaryKeyConstraint, UniqueConstraint, CheckConstraint, ForeignKeyConstraint, Index
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker


import datetime as dt

# connect to database
engine = create_engine('sqlite:///day_record.db')
Base = declarative_base()


class ActRec(Base):  # activity record
    """ describes activity done, most basic.
    """
    __tablename__ = 'act_recs'
    a_id = Column(Integer, primary_key=True)
    day = Column(Date, index=True)
    startt = Column(Time, index=True)
    endt = Column(Time)
    a_done = Column(String(40), ForeignKey('act_cats.a_done'), index=True)  # many-to-one
    comments = Column(String(50), default='NFI')

    __tableargs__ = (UniqueConstraint(day, startt, name='uniq_startt'),
                     UniqueConstraint(day, endt, name='uniq_endt'),
                     )


class ActCat(Base):  # an activity category
    __tablename__ = 'act_cats'
    # r_id = Column(Integer, primary_key=True)  # a unique activity id
    a_cat = Column(String(40), primary_key=True)
    a_done = Column(String(40))  # , index=True)
