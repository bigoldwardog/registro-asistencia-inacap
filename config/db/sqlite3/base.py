from django.db.backends.sqlite3.base import DatabaseWrapper as BaseWrapper
from django.db.backends.sqlite3.schema import DatabaseSchemaEditor as BaseEditor
from config.db.nombres import NombresNormativos


class DatabaseSchemaEditor(NombresNormativos, BaseEditor):
    pass


class DatabaseWrapper(BaseWrapper):
    SchemaEditorClass = DatabaseSchemaEditor
