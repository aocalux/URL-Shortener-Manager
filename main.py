import threading
import warnings
from getpass import GetPassWarning, getpass
from pathlib import Path

import loops
import ui
import webserver
from MAGIC_NUMBERS import WEB_SERVER_PORT


def prompt_secret():
    with warnings.catch_warnings():
        warnings.simplefilter("error", GetPassWarning)
        while True:
            secret = getpass("Set web login secret: ")
            if not secret.strip():
                print("The secret cannot be empty.")
            elif secret == getpass("Confirm web login secret: "):
                return secret
            else:
                print("Secrets do not match. Try again.")


def run_server_noblock(folder_path, secret):
    server = webserver.make_server(WEB_SERVER_PORT, folder_path, secret)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"Link manager at http://127.0.0.1:{server.server_port}/")
    print(f"LAN access: http://<private IPv4 address>:{server.server_port}/ (unencrypted HTTP)")
    return server


def main():
    ui.startup()
    folder_path = Path(ui.getFolderPath()).expanduser().resolve()
    try:
        server = run_server_noblock(folder_path, prompt_secret())
    except (KeyboardInterrupt, EOFError):
        return
    except GetPassWarning:
        raise SystemExit("Use an interactive terminal for hidden secret input.")
    except OSError as error:
        raise SystemExit(f"Cannot start link manager: {error}") from error
    with server:
        try:
            while True:
                try:
                    loops.loop(folder_path)
                except ValueError:
                    print("Invalid input")
        except (KeyboardInterrupt, EOFError):
            pass
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
