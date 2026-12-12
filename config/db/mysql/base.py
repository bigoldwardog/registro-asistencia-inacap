import pymysql

pymysql.install_as_MySQLdb()
from django.db.backends.mysql.base import DatabaseWrapper as BaseWrapper
from django.db.backends.mysql.schema import DatabaseSchemaEditor as BaseEditor
from config.db.nombres import NombresNormativos


class DatabaseSchemaEditor(NombresNormativos, BaseEditor):
    pass


class DatabaseWrapper(BaseWrapper):
    SchemaEditorClass = DatabaseSchemaEditor
