import os
from dotenv import load_dotenv
load_dotenv()

_pool = None



#Cloud SQL connector
def _init_cloud_pool():
    
    from google.cloud.sql.connector import Connector

    connector = Connector()

    def getconn():
        conn = connector.connect(
            os.environ["INSTANCE_CONNECTION_NAME"],
            "pg8000",
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            db=os.environ["DB_NAME"],
        )
        return conn

    return getconn



def get_db():
    global _pool
    if _pool is None:
        _pool = _init_cloud_pool()
    return _pool(), False 
    


# close connection
def release_db(conn, is_pool=True):
    conn.close()
