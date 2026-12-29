"""Provision one PostgreSQL database and credential per Phase 4 service and environment."""

import json
import os


ENVIRONMENTS = ("develop", "homol", "prod")
POSTGRES_SERVICES = ("ms-os", "ms-billing", "ms-inventory", "ms-notification")


def database_name(environment, service):
    if environment not in ENVIRONMENTS or service not in POSTGRES_SERVICES:
        raise ValueError("Unknown Phase 4 environment or PostgreSQL service")
    return f"oficina_{environment}_{service.replace('-', '_')}"


def secret_name(environment, service):
    database_name(environment, service)
    return f"fiap/{environment}/postgres-{service}"


def credentials_for(secrets, environment, service, host):
    from botocore.exceptions import ClientError

    name = secret_name(environment, service)
    try:
        value = json.loads(secrets.get_secret_value(SecretId=name)["SecretString"])
        required = {"username", "password", "dbname", "host"}
        if not required.issubset(value) or value["dbname"] != database_name(environment, service):
            raise ValueError(f"Unexpected credentials in {name}")
        if value["host"] != host:
            value["host"] = host
            secrets.put_secret_value(SecretId=name, SecretString=json.dumps(value))
        return value
    except ClientError as error:
        if error.response["Error"]["Code"] != "ResourceNotFoundException":
            raise

    value = {
        "username": database_name(environment, service),
        "password": secrets.get_random_password(PasswordLength=40, ExcludePunctuation=True)["RandomPassword"],
        "dbname": database_name(environment, service),
        "host": host,
    }
    secrets.create_secret(Name=name, SecretString=json.dumps(value), Tags=[
        {"Key": "Project", "Value": "fiap-tech-challenge-fase-4"},
        {"Key": "Environment", "Value": environment},
        {"Key": "Service", "Value": service},
    ])
    return value


def ensure_database(cursor, credentials):
    from psycopg2 import sql

    username = credentials["username"]
    database = credentials["dbname"]
    cursor.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (username,))
    if cursor.fetchone():
        cursor.execute(sql.SQL("ALTER ROLE {} WITH LOGIN PASSWORD %s").format(sql.Identifier(username)),
                       (credentials["password"],))
    else:
        cursor.execute(sql.SQL("CREATE ROLE {} WITH LOGIN PASSWORD %s").format(sql.Identifier(username)),
                       (credentials["password"],))
    cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (database,))
    if not cursor.fetchone():
        cursor.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database)))
    cursor.execute(sql.SQL("REVOKE CONNECT ON DATABASE {} FROM PUBLIC").format(sql.Identifier(database)))
    cursor.execute(sql.SQL("GRANT CONNECT, CREATE, TEMPORARY ON DATABASE {} TO {}").format(
        sql.Identifier(database), sql.Identifier(username)))


def main():
    import boto3
    import psycopg2
    from psycopg2 import sql

    host = os.environ["DB_HOST"]
    secrets = boto3.client("secretsmanager", region_name="sa-east-1")
    master = json.loads(secrets.get_secret_value(SecretId=os.environ["MASTER_SECRET_ARN"])["SecretString"])
    connection = psycopg2.connect(host=host, port=5432, dbname="postgres", user=master["username"],
                                  password=master["password"], sslmode="require")
    connection.autocommit = True
    try:
        for environment in ENVIRONMENTS:
            for service in POSTGRES_SERVICES:
                credentials = credentials_for(secrets, environment, service, host)
                with connection.cursor() as cursor:
                    ensure_database(cursor, credentials)
                with psycopg2.connect(host=host, port=5432, dbname=credentials["dbname"],
                                      user=master["username"], password=master["password"],
                                      sslmode="require") as database_connection:
                    with database_connection.cursor() as cursor:
                        cursor.execute(sql.SQL("GRANT ALL ON SCHEMA public TO {}").format(
                            sql.Identifier(credentials["username"])))
                print(f"Phase 4 database ready: {environment}/{service}")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
