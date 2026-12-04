# Multi-Client TCP Server

A Python networking project I originally built for a computer networks course. It uses TCP sockets and multithreading to let multiple clients connect to a central server, authenticate, exchange messages, and perform calculations. This portfolio edition retains the original architecture with a few safety and reliability improvements.

## Features
- Concurrent client sessions using a thread per connection and locks around shared connection state.
- Username/password authentication and administrator-only commands.
- Private messaging and administrator broadcasts.
- Server-side circle and rectangle calculations with per-user history stored in text files.
- Command validation, error handling, logout and server shutdown.

## Architecture

```text
Client A ---\
Client B ----> TCP server (127.0.0.1:9469) --> user solution files
Client C ---/   |-- one handler thread per connection
                |-- shared user/session state protected by a lock
```

## Run locally

Requires Python 3; no third-party libraries. From the repository directory, create a local credentials file from the fictional example:

Windows PowerShell:
```powershell
Copy-Item logins.example.txt logins.txt
python server.py
```

macOS/Linux:
```bash
cp logins.example.txt logins.txt
python3 server.py
```

Open two or more additional terminals in the same directory and run `python client.py` (or `python3 client.py`). Example demo sessions:

```text
LOGIN john demoJohn42
SOLVE -c 4
SOLVE -r 2 6
LIST
```

In a second client, use `LOGIN sally demoSally42`, then send `MESSAGE john Hello!`. In a third client use `LOGIN root demoRoot42` for administrator commands.

| Command | Purpose |
| --- | --- |
| `LOGIN username password` | Authenticate |
| `SOLVE -c radius` | Circle circumference and area |
| `SOLVE -r side1 [side2]` | Rectangle or square perimeter and area |
| `LIST` | Own calculation history |
| `LIST -all` | All histories (root only) |
| `MESSAGE username text` | Private message |
| `MESSAGE -all text` | Broadcast (root only) |
| `LOGOUT` | End session |
| `SHUTDOWN` | Stop server (root only) |

After an accepted shutdown, press Enter if a client is still waiting for terminal input.

## Portfolio changes and limitations

This edition binds to localhost, logs command names instead of command arguments, rejects repeated login on the same connection, restricts shutdown to root, and protects changes to the shared socket list. Original credentials are excluded; the example accounts are fictional. Local credentials and generated histories are ignored by Git.

This is an educational application, not a production authentication or messaging service. Credentials are still stored in plaintext locally and sent over unencrypted TCP. It does not implement password hashing, TLS, rate limiting, or robust application-level message framing beyond newline-delimited text. Do not use real passwords or expose the server to a network.

## Tests

Run `python -m unittest discover -s tests -v` (or `python3 ...`). Tests use a temporary directory and local TCP sockets; stop any existing server on port 9469 first.

## Screenshots

The screenshots in `screenshots/` are historical evidence from the original course version, with sensitive lines redacted. They do not represent fresh execution of the modified version.

![Calculations and history](screenshots/06-calculations-and-history.png)

![Client messaging](screenshots/03-client-messaging-and-access-control.png)
