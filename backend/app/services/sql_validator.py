import sqlglot
from sqlglot import exp
from typing import Set, Tuple, List, Dict, Any
from backend.app.core.logging import logger

class SQLValidator:
    def __init__(self):
        self.forbidden_functions = {
            "pg_sleep", "sleep", "pg_read_file", "pg_write_file", 
            "version", "current_setting", "inet_client_addr",
            "sh", "system", "cmd", "exec"
        }

    def validate_sql(self, sql: str, allowed_tables: Set[str]) -> Tuple[bool, str]:
        if not sql or sql.strip() == "":
            return False, "SQL query is empty."

        try:
            parsed_trees = sqlglot.parse(sql)
            if not parsed_trees:
                return False, "Failed to parse SQL."
                
            expression = parsed_trees[0]
            if not isinstance(expression, exp.Select):
                return False, f"Unauthorized command: Only SELECT allowed. Received: {type(expression).__name__}"
            
            tables_referenced = set()
            contains_write = False
            contains_forbidden_func = False
            forbidden_func_name = ""

            for node in expression.walk():
                if isinstance(node, (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Alter, exp.Create)):
                    contains_write = True
                    break
                
                if isinstance(node, exp.Table):
                    tables_referenced.add(node.name.lower())
                
                if isinstance(node, exp.Anonymous):
                    func_name = node.name.lower()
                    if func_name in self.forbidden_functions:
                        contains_forbidden_func = True
                        forbidden_func_name = func_name
                        break
                        
                if isinstance(node, exp.Func):
                    func_name = node.sql_name().lower()
                    if func_name in self.forbidden_functions:
                        contains_forbidden_func = True
                        forbidden_func_name = func_name
                        break

            if contains_write:
                return False, "Security violation: Write statement detected."

            if contains_forbidden_func:
                return False, f"Security violation: Forbidden function: '{forbidden_func_name}'."

            if allowed_tables:
                unauthorized_tables = tables_referenced - {t.lower() for t in allowed_tables}
                if unauthorized_tables:
                    for table in unauthorized_tables:
                        if table.startswith("pg_") or table == "information_schema" or table == "sqlite_master":
                            return False, f"Security violation: Unauthorized table: '{table}'."
                    logger.warning(f"Unretrieved tables used: {unauthorized_tables}")

            return True, "SQL is valid."
            
        except sqlglot.errors.ParseError as pe:
            return False, f"SQL parse error: {str(pe)}"
        except Exception as e:
            return False, f"SQL validation error: {str(e)}"

sql_validator = SQLValidator()
