import os
import mysql.connector
from contextlib import contextmanager
from dotenv import load_dotenv
from sshtunnel import SSHTunnelForwarder

load_dotenv()

# Local port to bind the tunnel on (anything free on your machine)
LOCAL_BIND_PORT = 3307


def _ssh_enabled() -> bool:
    """Return True if SSH tunnel env vars are present."""
    return bool(os.getenv("SSH_HOST"))


@contextmanager
def tunnel_context():
    """
    Context manager that opens an SSH tunnel when SSH_HOST is set,
    or yields None (direct connection) when running locally.

    Usage:
        with tunnel_context() as tunnel:
            port = tunnel.local_bind_port if tunnel else int(os.getenv("DB_PORT", 3306))
    """
    if not _ssh_enabled():
        yield None
        return

    ssh_host = os.getenv("SSH_HOST")
    ssh_port = int(os.getenv("SSH_PORT", 22))
    ssh_user = os.getenv("SSH_USER")
    ssh_key   = os.getenv("SSH_KEY_PATH")          # e.g. ~/.ssh/id_rsa
    ssh_password = os.getenv("SSH_PASSWORD")        # alternative to key

    remote_db_host = os.getenv("DB_HOST", "127.0.0.1")
    remote_db_port = int(os.getenv("DB_PORT", 3306))

    tunnel_kwargs = dict(
        ssh_address_or_host=(ssh_host, ssh_port),
        ssh_username=ssh_user,
        remote_bind_address=(remote_db_host, remote_db_port),
        local_bind_address=("127.0.0.1", LOCAL_BIND_PORT),
    )

    if ssh_key:
        tunnel_kwargs["ssh_pkey"] = os.path.expanduser(ssh_key)
    elif ssh_password:
        tunnel_kwargs["ssh_password"] = ssh_password
    else:
        raise EnvironmentError(
            "SSH is enabled but neither SSH_KEY_PATH nor SSH_PASSWORD is set."
        )

    with SSHTunnelForwarder(**tunnel_kwargs) as tunnel:
        tunnel.start()
        yield tunnel


def get_connection(tunnel=None):
    """
    Return a MySQL connection.

    Pass the tunnel object from tunnel_context() so the correct
    local bind port is used when tunnelling.
    """
    if tunnel:
        host = "127.0.0.1"
        port = tunnel.local_bind_port
    else:
        host = os.getenv("DB_HOST", "127.0.0.1")
        port = int(os.getenv("DB_PORT", 3306))

    return mysql.connector.connect(
        host=host,
        port=port,
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
    )
