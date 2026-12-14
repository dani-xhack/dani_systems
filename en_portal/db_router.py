import threading

_local = threading.local()

def set_active_db(db_alias):
    _local.db = db_alias

def get_active_db():
    return getattr(_local, 'db', 'default')

class HostDatabaseRouter:
    def db_for_read(self, model, **hints):
        return get_active_db()

    def db_for_write(self, model, **hints):
        return get_active_db()

    def allow_relation(self, obj1, obj2, **hints):
        return True

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        return True
