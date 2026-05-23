import psycopg2
from psycopg2 import sql as pg_sql


def activate_client(host: str, port: str, user: str, password: str,
                    dbname: str, table: str, client_name: str) -> dict:
    try:
        conn = psycopg2.connect(
            host=host, port=int(port), user=user,
            password=password, dbname=dbname, connect_timeout=10
        )
        cur = conn.cursor()

        cur.execute(
            pg_sql.SQL("SELECT id, client_name, status FROM {} WHERE client_name = %s").format(
                pg_sql.Identifier(table)
            ),
            [client_name]
        )
        rows = cur.fetchall()

        if not rows:
            conn.close()
            return {"success": False, "message": f"No client named '{client_name}' found in table '{table}'"}

        cur.execute(
            pg_sql.SQL("UPDATE {} SET status = 'active' WHERE client_name = %s").format(
                pg_sql.Identifier(table)
            ),
            [client_name]
        )
        conn.commit()
        rows_updated = cur.rowcount
        conn.close()

        return {
            "success": True,
            "message": f"Client '{client_name}' activated successfully",
            "rows_updated": rows_updated
        }
    except psycopg2.OperationalError as e:
        return {"success": False, "message": f"DB connection failed: {str(e)}"}
    except Exception as e:
        return {"success": False, "message": f"Error: {str(e)}"}
