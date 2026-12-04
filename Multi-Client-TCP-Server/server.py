import socket
import threading
import math
import os

SERVER_HOST = "127.0.0.1"
SERVER_PORT = 9469

users = {}
online_users = {}
users_lock = threading.Lock()
client_sockets = []
server_running = True


# Load usernames and passwords from logins.txt
def load_users():
    try:
        with open("logins.txt", "r") as file:
            for line in file:
                parts = line.strip().split()

                if len(parts) == 2:
                    username = parts[0]
                    password = parts[1]
                    users[username] = password

        print("Login information loaded.")

    except FileNotFoundError:
        print("Error: logins.txt was not found.")
        return False

    return True


def send_message(client_socket, message):
    try:
        client_socket.sendall((message + "\n").encode())
    except (ConnectionResetError, BrokenPipeError, OSError):
        pass


# Save a user's SOLVE result
def save_solution(username, result):
    filename = username + "_solutions.txt"

    try:
        with open(filename, "a") as file:
            file.write(result + "\n")
    except OSError:
        print("Error writing to " + filename)


def solve_command(username, parts):

    if len(parts) < 2:
        return "301 message format error"

    shape = parts[1]

    if shape == "-c":

        if len(parts) < 3:
            result = "Error: No radius found"
            save_solution(username, result)
            return result

        if len(parts) != 3:
            return "301 message format error"

        try:
            radius = float(parts[2])
        except ValueError:
            return "301 message format error"

        circumference = 2 * math.pi * radius
        area = math.pi * radius * radius

        result = (
            f"radius {parts[2]}: Circle's circumference is "
            f"{circumference:.2f} and area is {area:.2f}"
        )

        save_solution(username, result)

        return (
            f"Circle's circumference is {circumference:.2f} "
            f"and area is {area:.2f}"
        )

    elif shape == "-r":

        if len(parts) < 3:
            result = "Error: No sides found"
            save_solution(username, result)
            return result

        if len(parts) > 4:
            return "301 message format error"

        try:
            side1 = float(parts[2])

            # One side means the rectangle is a square
            if len(parts) == 3:
                side2 = side1
                side2_text = parts[2]
            else:
                side2 = float(parts[3])
                side2_text = parts[3]

        except ValueError:
            return "301 message format error"

        perimeter = 2 * (side1 + side2)
        area = side1 * side2

        result = (
            f"sides {parts[2]} {side2_text}: Rectangle's perimeter is "
            f"{perimeter:.2f} and area is {area:.2f}"
        )

        save_solution(username, result)

        return (
            f"Rectangle's perimeter is {perimeter:.2f} "
            f"and area is {area:.2f}"
        )

    else:
        return "301 message format error"


def list_user_solutions(username):
    filename = username + "_solutions.txt"

    if not os.path.exists(filename):
        return username + "\n No interactions yet"

    try:
        with open(filename, "r") as file:
            contents = file.read().strip()

        if contents == "":
            return username + "\n No interactions yet"

        return username + "\n " + contents.replace("\n", "\n ")

    except OSError:
        return "Error: could not read solution file"


def list_all_solutions():
    output = []

    for username in users:
        filename = username + "_solutions.txt"

        output.append(username)

        if not os.path.exists(filename):
            output.append(" No interactions yet")
            continue

        try:
            with open(filename, "r") as file:
                contents = file.read().strip()

            if contents == "":
                output.append(" No interactions yet")
            else:
                for line in contents.splitlines():
                    output.append(" " + line)

        except OSError:
            output.append(" Error reading solution file")

    return "\n".join(output)


# Send a message to another logged-in client
def process_message(username, parts):

    if len(parts) < 3:
        return "301 message format error"

    recipient = parts[1]
    message_text = " ".join(parts[2:])

    # Root can send a message to everyone
    if recipient == "-all":

        if username != "root":
            return "Error: you are not the root user"

        with users_lock:
            recipients = list(online_users.items())

        for other_username, other_socket in recipients:
            if other_username != username:
                send_message(
                    other_socket,
                    f"Message from {username}:\n{message_text}"
                )

        return "Message sent to all logged in users"

    if recipient not in users:
        return f"User {recipient} does not exist"

    with users_lock:
        recipient_socket = online_users.get(recipient)

    if recipient_socket is None:
        return f"User {recipient} is not logged in"

    send_message(
        recipient_socket,
        f"Message from {username}:\n{message_text}"
    )

    return f"Message sent to {recipient}"


# Handle commands from one connected client
def handle_client(client_socket, client_address):
    global server_running

    username = None
    logged_in = False

    print(f"Client connected: {client_address}")

    try:
        client_file = client_socket.makefile("r")

        while server_running:

            line = client_file.readline()

            if line == "":
                break

            command_line = line.strip()

            if command_line == "":
                continue


            parts = command_line.split()
            command = parts[0].upper()

            print(f"Received from {client_address}: {command}")

            if command == "LOGIN":

                if logged_in:
                    send_message(client_socket, "Error: Already logged in")
                    continue

                if len(parts) != 3:
                    send_message(client_socket, "301 message format error")
                    continue

                login_username = parts[1]
                password = parts[2]

                if (
                    login_username in users
                    and users[login_username] == password
                ):

                    with users_lock:

                        if login_username in online_users:
                            send_message(
                                client_socket,
                                "FAILURE: User is already logged in."
                            )
                            continue

                        online_users[login_username] = client_socket

                    username = login_username
                    logged_in = True

                    print(f"{username} logged in.")
                    send_message(client_socket, "SUCCESS")

                else:
                    send_message(
                        client_socket,
                        "FAILURE: Please provide correct username "
                        "and password. Try again."
                    )

                continue

            # Other commands require a successful login
            if not logged_in:
                send_message(client_socket, "Error: Please login first")
                continue

            if command == "SOLVE":
                result = solve_command(username, parts)
                send_message(client_socket, result)

            elif command == "LIST":

                if len(parts) == 1:
                    result = list_user_solutions(username)
                    send_message(client_socket, result)

                elif len(parts) == 2 and parts[1] == "-all":

                    if username != "root":
                        send_message(
                            client_socket,
                            "Error: you are not the root user"
                        )
                    else:
                        result = list_all_solutions()
                        send_message(client_socket, result)

                else:
                    send_message(client_socket, "301 message format error")

            elif command == "MESSAGE":
                result = process_message(username, parts)
                send_message(client_socket, result)

            elif command == "LOGOUT":

                if len(parts) != 1:
                    send_message(client_socket, "301 message format error")
                    continue

                send_message(client_socket, "200 OK")
                print(f"{username} logged out.")
                break

            elif command == "SHUTDOWN":

                if username != "root":
                    send_message(client_socket, "Error: you are not the root user")
                    continue

                if len(parts) != 1:
                    send_message(client_socket, "301 message format error")
                    continue

                send_message(client_socket, "200 OK")
                print("Server shutdown requested.")

                server_running = False

                # Close all connected clients
                with users_lock:
                    sockets = list(client_sockets)
                for sock in sockets:
                    try:
                        sock.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass

                    try:
                        sock.close()
                    except OSError:
                        pass

                break

            else:
                send_message(client_socket, "300 invalid command")

    except (ConnectionResetError, BrokenPipeError, OSError):
        print(f"Client disconnected: {client_address}")

    finally:

        # Remove the user from the online list
        if username is not None:
            with users_lock:
                if online_users.get(username) is client_socket:
                    del online_users[username]

        with users_lock:
            if client_socket in client_sockets:
                client_sockets.remove(client_socket)

        try:
            client_file.close()
        except (OSError, UnboundLocalError):
            pass

        try:
            client_socket.close()
        except OSError:
            pass

        print(f"Connection closed: {client_address}")


def main():
    global server_running

    if not load_users():
        return

    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    server_socket.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    try:
        server_socket.bind((SERVER_HOST, SERVER_PORT))
        server_socket.listen()
        server_socket.settimeout(1.0)

        print(f"Server listening on port {SERVER_PORT}...")

        while server_running:

            try:
                client_socket, client_address = server_socket.accept()

            except socket.timeout:
                continue

            except OSError:
                break

            with users_lock:
                if not server_running:
                    client_socket.close()
                    break
                client_sockets.append(client_socket)

            # Each client gets its own thread
            client_thread = threading.Thread(
                target=handle_client,
                args=(client_socket, client_address)
            )

            client_thread.start()

    except OSError as error:
        print(f"Server error: {error}")

    finally:
        server_running = False

        try:
            server_socket.close()
        except OSError:
            pass

        print("Server stopped.")


if __name__ == "__main__":
    main()


